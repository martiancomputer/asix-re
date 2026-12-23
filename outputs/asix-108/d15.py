from pathlib import Path
import binascii, hashlib, struct
root=Path(__file__).resolve().parent
base=(root/"diag108-d14.bin").read_bytes()
stock=(root.parents[1]/"work/compare/v7.bin").read_bytes()
assert hashlib.sha256(base).hexdigest()=="671cf3282339b0dba9a6bd6d7ff1248edc465685d89f8b0404c5acae4fe64136"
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
for a in (0x48a6,0x48b2,0x3586,0x48c1,0x3213,0x4a6b,0x90e3):
    patch(a,a+3,stock[a:a+3])
patch(0x7491,0x7494,H('21 09 29'))
# Caller tags and shared operation wrappers. Low bytes of 0BF0 original and 0BEC mask.
for n,a in enumerate((0x4561,0x8ce8,0x8d87,0x8e80,0x8f75,0x10953),1):
    assert base[512+a:517+a]==H('7f 50 11 45 b0')
    patch(a,a+5,bytes([0x74,n])+call(0x427f))
tag=H('90 00 14 c0 f0')
patch(0x427f,0x4295,tag+H('7f 50 11 45 b0 7d 50 7c 3e 11 31 aa')+jump(0x40eb))
# OR / AND-NOT callers targeting 3404.
for n,a in enumerate((0x1f7e,0x48c9,0x916e,0x1095e,0x1f8d,0x46e6)):
    assert stock[a:a+3]==call(0x91b2 if n<4 else 0x4d62)
    t=0x4079+n*5 if n<5 else 0x33fb
    patch(a,a+3,call(t))
    patch(t,t+5,bytes([0x74,7+n])+jump(0x8daf if n<4 else 0x8dba))
patch(0x4092,0x4095,b'')
for t,d in [(0x8daf,0x91b2),(0x8dba,0x4d62)]:
    patch(t,t+11,tag+call(d)+jump(0x3400))
# 3404 retains outgoing low byte. R6 holds record base, DPTR points to count.
patch(0x3400,0x340c,H('af 28 7e b1 90 00 14 be')+jump(0x414f))
# sticky OR of 3E50 originals. R7 holds fresh hardware readback.
patch(0x40eb,0x4102,H('90 00 0b f3 e0 fa 90 00 14 bf e0 4a f0 7e a5 90 00 14 bd')+jump(0x414f))
# Saturate count at 4 (overflow); reject any out-of-range index before address calculation.
patch(0x414f,0x4166,H('e0 f8 54 fc 60 01 22 e8 04 f0 e8 64 03 70 01 22 e8 23 23 2e')+jump(0x343a))
patch(0x343a,0x344b,H('f8 90 00 0b f3 e0 fa 90 00 0b ef e0 fb')+jump(0x3eca))
# Direct R0 bank-independent MOV A,R0; write [original,tag,result,mask].
patch(0x3eca,0x3ee2,H('90 00 14 c0 e0 fe e8 f5 82 ea f0 a3 ee f0 a3 ef f0 a3 eb f0 a2 af 22'))
for salt in range(1,128):
    patch(0x141,0x163,("D15"+chr(511)*12+chr(0)+chr(salt<<8)).encode("utf-16le"))
    crc=binascii.crc_hqx(img[512:512+78955],0)
    struct.pack_into(">H",img,12,crc)
    total=sum(struct.unpack_from(">9H",img))
    if total<65536:break
struct.pack_into(">H",img,18,65535-total)
assert len(img)==len(base) and sum(struct.unpack_from(">10H",img))==65535
assert all(i in allowed for i,(a,b) in enumerate(zip(base,img)) if a!=b)
(root/"diag108-d15.bin").write_bytes(img)
print(hashlib.sha256(img).hexdigest(),hex(crc))
