from pathlib import Path
import binascii, hashlib, struct
root=Path(__file__).resolve().parent
base=(root/"diag108-d10.bin").read_bytes()
stock=(root.parents[1]/"work/compare/v7.bin").read_bytes()
assert hashlib.sha256(base).hexdigest()=="0abc5b9e980cfedaf499d93f40217fca5264e8b075688982332632677402b400"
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
for site in (0x33ac,0x92ab,0xc308,0x108f5,0x109df,0x8d27):
    patch(site,site+3,stock[site:site+3])
patch(0x3213,0x3216,call(0x4079))
patch(0x4079,0x4095,accumulate(3,range(4,8))+jump(0x8daf))
# B clobber avoided by saving B on stack. Excluded bits = status & ~mask. Original AND overwrites A.
patch(0x8dad,0x8daf,H("80 16"))
patch(0x8daf,0x8dc5,reg(7,3)+jump(0x40eb))
patch(0x40eb,0x4102,H("c0 f0 eb f4 5f f5 f0")+slot(8)+H("e0 45 f0 f0 d0 f0")+jump(0xae4))
# OR of low bytes on the other branch.
patch(0x3253,0x3256,call(0x427f))
patch(0x427f,0x4295,accumulate(9,[3,7])+jump(0xae4))
# Top-level low byte and pre-first-decision event summary.
patch(0x31e8,0x31eb,call(0x33fb))
patch(0x33fb,0x340c,accumulate(11,[7])+H("21 32 38"))
# First and latest low byte at the three 1800 speed dispatch sites.
for site in (0x33af,0x92ae,0x108f8):
    assert stock[site:site+3]==H("31 09 29")
    patch(site,site+3,call(0x3eca))
patch(0x3eca,0x3ee2,slot(12)+H("e0 04 70 05 ef f0 01 41 4f")+reg(13,7)+H("21 09 29"))
patch(0x414f,0x4166,slot(11)+H("e0")+slot(16)+H("f0")+jump(0x3ed7))
# 343A holds a pre-mask initialization sample of 341C (low byte).
patch(0x2d6b,0x2d6e,call(0x343a))
patch(0x343a,0x344b,accumulate(6,[7])+jump(0x2e06))
for salt in range(1,128):
    patch(0x141,0x163,("D11"+chr(256)*9+chr(511)*2+chr(256)*3).encode("utf-16le"))
    img[0x342+2*16]=salt
    crc=binascii.crc_hqx(img[512:512+78955],0)
    struct.pack_into(">H",img,12,crc)
    total=sum(struct.unpack_from(">9H",img))
    if total<65536:break
struct.pack_into(">H",img,18,65535-total)
assert len(img)==len(base) and sum(struct.unpack_from(">10H",img))==65535
assert all(i in allowed for i,(a,b) in enumerate(zip(base,img)) if a!=b)
(root/"diag108-d11.bin").write_bytes(img)
print(hashlib.sha256(img).hexdigest(),hex(crc))
