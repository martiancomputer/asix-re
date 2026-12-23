from pathlib import Path
import binascii, hashlib, struct
root=Path(__file__).resolve().parent
base=(root/"diag108-d11.bin").read_bytes()
stock=(root.parents[1]/"work/compare/v7.bin").read_bytes()
assert hashlib.sha256(base).hexdigest()=="ccf6f2a2fc3c66e9d8f46197bebdbd2fe3fc94c9aa2a6b2a72e20c2ec7d28d52"
assert hashlib.sha256(stock).hexdigest()=="9738dff048958df09d61d3dfc6cb373ec3ce037e9ea39cf514547811e1abb176"
img=bytearray(base)
H=bytes.fromhex
allowed={12,13,18,19}
def patch(a,b,data):
    assert len(data)<=b-a
    img[512+a:512+b]=data.ljust(b-a,b"\0")
    allowed.update(range(512+a,512+b))
def slot(i):return H("90 00 14")+bytes([0x9f+2*i])
def count(i):return slot(i)+H("e0 04 f0")
def jump(a):return b"\x01"+a.to_bytes(2,"big")

def capture(i):
    return slot(i)+H("a3 a3").join(bytes([0xe8+r,0xf0]) for r in range(4,8))

def call(a):return b"\x11"+a.to_bytes(2,"big")
def reg(i,r):return slot(i)+bytes([0xe8+r,0xf0])
def first(value):return slot(10)+H("e0 70 03 74")+bytes([value,0xf0])

# Accumulate unmasked R4..R7 before 0AE4. R0..R3 contain the mask.
def accumulate(i,regs):
    return slot(i)+H("a3 a3").join(bytes([0xe0,0x48+r,0xf0]) for r in regs)
# Unmasked 2540 OR, latest full mask from R0..R3.
for site in (0x3213,0x2d6b,0x10938):
    n=8 if site==0x10938 else 3
    patch(site,site+n,stock[site:site+n])
def save_mask():
    return slot(7)+H("a3 a3").join(bytes([0xe8+r,0xf0]) for r in range(4))
patch(0x3253,0x3256,call(0x414f))
patch(0x414f,0x4166,save_mask()+jump(0x427f))
patch(0x427f,0x4295,accumulate(3,[4,5])+jump(0x8daf))
patch(0x8daf,0x8dc5,accumulate(5,[6,7])+jump(0xae4))
# Include the early initialization read before the 253C mask is installed.
patch(0x2da5,0x2da8,call(0x33fb))
patch(0x33fb,0x340c,accumulate(3,[4,5])+jump(0x343a))
patch(0x343a,0x344b,accumulate(5,[6,7])+jump(0x2e06))
# Reject FF as empty. The first three observed low bytes are kept.
patch(0x31e8,0x31eb,call(0x4079))
patch(0x4079,0x4095,slot(11)+H("e0 04 60 0c a3 a3 e0 04 60 06 a3 a3 e0 04 70 02 ef f0 21 32 38"))
# raw low 3 bits 4 or 5 iff (R7 & 6) == 4; sticky S12 marker.
ss=H("ef 54 06 64 04 70 07")+slot(0)+H("74 53 f0")
patch(0x3eca,0x3ee2,ss+jump(0x40eb))
# Use tail exit for the three masked callers, retaining their existing return address.
patch(0x40eb,0x4102,slot(14)+H("e0 04 70 05 ef f0 21 09 29")+jump(0x7483))
patch(0x7483,0x749b,slot(15)+H("e0 04 60 06 a3 a3 e0 04 70 02 ef f0 21 09 29"))
patch(0x3f71,0x3f84,H("80 11"))
patch(0x429e,0x42a1,jump(0x3f84))
# Check the other two direct reads, preserving their original operations.
patch(0x8cb6,0x8cb8,H("80 16"))
patch(0x8cb8,0x8cce,ss+H("e4 fc c0 04")+jump(0xc30f))
patch(0xc30b,0xc30f,jump(0x8cb8))
patch(0x109e2,0x109e5,call(0x3f73))
patch(0x3edb,0x3ee2,H("ef 54 07 22"))
patch(0x3f73,0x3f84,ss+jump(0x3edb))
for salt in range(1,128):
    patch(0x141,0x163,("D12"+chr(256)*8+chr(511)*6).encode("utf-16le"))
    img[0x342+2*16]=salt
    crc=binascii.crc_hqx(img[512:512+78955],0)
    struct.pack_into(">H",img,12,crc)
    total=sum(struct.unpack_from(">9H",img))
    if total<65536:break
struct.pack_into(">H",img,18,65535-total)
assert len(img)==len(base) and sum(struct.unpack_from(">10H",img))==65535
assert all(i in allowed for i,(a,b) in enumerate(zip(base,img)) if a!=b)
(root/"diag108-d12.bin").write_bytes(img)
print(hashlib.sha256(img).hexdigest(),hex(crc))
