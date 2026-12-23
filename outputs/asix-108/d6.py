from pathlib import Path
import binascii, hashlib, struct

root = Path(__file__).resolve().parent
base = (root/"diag108-d5.bin").read_bytes()
assert hashlib.sha256(base).hexdigest()=="8f9455edd5735514aa944285a19585c73b1b4a1537241f22f71daefad6f614c2"
img = bytearray(base)
allowed = {12,13,18,19}
H = bytes.fromhex
def patch(start,end,data):
    assert len(data)<=end-start
    img[512+start:512+end]=data.ljust(end-start,b"\0")
    allowed.update(range(512+start,512+end))

def ptr(a):return b"\x90"+a.to_bytes(3,"big")
def slot(i):return ptr(0x149f+2*i)
def jump(a):return b"\x01"+a.to_bytes(2,"big")
def count(i):return slot(i)+H("e0 04 f0")

# Capture adjacent speed-state byte on each pass.
patch(0x3f71,0x3f84,ptr(0x772)+H("e0")+slot(11)+H("f0")+jump(0x414f))
patch(0x4163,0x4166,jump(0x3eca))
# 132BD returns XRAM[771] XOR 3. Reconstruct the same sample, then
# restore the comparison result, preserving carry. Both exits reload DPTR/A.
assert base[512+0x132bd:512+0x132c5]==H("90 00 07 71 e0 64 03 22")
patch(0x3fa0,0x3fa5,jump(0x4079))
patch(0x4079,0x4095,H("64 03")+slot(4)+H("f0 64 03 60 0a")+count(6)+jump(0x416b)+jump(0x427f))
patch(0x427f,0x4295,count(5)+slot(7)+H("74 01 f0 e4")+jump(0x3fa5))
for salt in range(256):
    patch(0x141,0x163,("D6."+chr(256)*13+chr(256+salt)).encode("utf-16le"))
    crc=binascii.crc_hqx(img[512:512+78955],0)
    struct.pack_into(">H",img,12,crc)
    total=sum(struct.unpack_from(">9H",img))
    if total<=65535:break
struct.pack_into(">H",img,18,65535-total)
assert len(img)==len(base) and sum(struct.unpack_from(">10H",img))==65535
assert all(i in allowed for i,(a,b) in enumerate(zip(base,img)) if a!=b)
(root/"diag108-d6.bin").write_bytes(img)
print(hashlib.sha256(img).hexdigest(),hex(crc))
