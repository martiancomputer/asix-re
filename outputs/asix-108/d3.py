from pathlib import Path
import hashlib, struct, binascii

root = Path(__file__).resolve().parent
base = (root / "diag108-d2.bin").read_bytes()
assert hashlib.sha256(base).hexdigest() == "c6ea80b4962cf22c2b5769a1b20d5a7660caf9effe3e5471e8933d2cfcbb11f8"
img = bytearray(base)
def patch(start, end, code):
    assert len(code) <= end-start
    img[512+start:512+end] = code.ljust(end-start,b"\0")

def ptr(a):
    return b"\x90" + a.to_bytes(3,"big")

def sample(i, source):
    return ptr(source)+b"\xe0"+ptr(0x149f+2*i)+b"\xf0"

def jump(a):
    return b"\x01"+a.to_bytes(2,"big")

# Startup falls through after 1790. Return to 3F84 where DPTR and A reload.
patch(0x3f71,0x3f7e,sample(10,0x76e)+jump(0x414f))
patch(0x414d,0x414f,bytes.fromhex("80 17"))
patch(0x414f,0x4166,sample(11,0x1675)+sample(12,0x14c2)+jump(0x4079))
patch(0x4074,0x4076,bytes.fromhex("70 1f"))
patch(0x4079,0x4095,sample(13,0x1494)+sample(14,0x14c1)+b"\x74\x54"+jump(0x3f7e))
patch(0x3f7e,0x3f84,ptr(0x14ab)+b"\xf0")
img[0x361]=ord("3")
for tag in b".-+~ABCDEFGHIJKLMNOPQRSTUVWXYZ":
    img[0x34f]=tag
    crc=binascii.crc_hqx(img[512:512+78955],0)
    struct.pack_into(">H",img,12,crc)
    total=sum(struct.unpack_from(">9H",img))
    if total<65536:
        break
struct.pack_into(">H",img,18,65535-total)
assert sum(struct.unpack_from(">10H",img))==65535
assert len(img)==len(base)
assert all(i in {12,13,18,19,0x34f,0x361} or any(a<=i-512<b for a,b in
           [(0x3f71,0x3f84),(0x414d,0x4166),(0x4074,0x4076),(0x4079,0x4095)])
           for i,(x,y) in enumerate(zip(base,img)) if x!=y)
(root/"diag108-d3.bin").write_bytes(img)
print(hashlib.sha256(img).hexdigest(),hex(crc),chr(tag))
