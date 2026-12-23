from pathlib import Path
import binascii, hashlib, struct
root=Path(__file__).resolve().parent
base=(root/"diag108-d8.bin").read_bytes()
stock=(root.parents[1]/"work/compare/v7.bin").read_bytes()
assert hashlib.sha256(base).hexdigest()=="ff78be4e690766e962f930564ed14db01d49d3eab77664ad196e51efe34c4866"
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

# Retire D8 SS latch and redirect optional log paths around trace routines.
patch(0x10938,0x10940,stock[0x10938:0x10940])
for a,b in [(0x7481,0x749b),(0x33f9,0x340c),(0x3438,0x344b)]:
    patch(a,a+2,bytes([0x80,b-a-2]))
# 3404 byte at bits 15:8, prior to masking, then staged byte at direct 27.
patch(0x8af8,0x8afb,call(0x7483))
patch(0x7483,0x749b,reg(4,6)+H("ee 54 98 22"))
patch(0x8b27,0x8b2a,call(0x427f))
patch(0x427f,0x4295,slot(5)+H("e5 27 f0 01 2d e4"))
# Gate low byte, bit 2. Preserve R7 and replay test.
patch(0x8d27,0x8d2a,call(0x343a))
patch(0x343a,0x344b,reg(8,7)+H("ef 54 04 22"))
patch(0x3eca,0x3ee2,reg(6,6)+reg(7,7)+H("ef 54 10 01 35 4f"))
patch(0x8dad,0x8dc5,count(9)+first(2))
# 1800 high and low bytes before clearing R4, preserving original PUSH.
patch(0xc30b,0xc30f,jump(0x33fb))
patch(0x33fb,0x340c,slot(11)+H("ec f0 a3 a3 ef f0 e4 fc c0 04")+jump(0xc30f))
patch(0x40eb,0x4102,slot(13)+H("e5 25 f0 e4 01 2c 9c"))
# Both 1800 selection paths, and independent 3E08 validity marker.
patch(0x4079,0x4095,reg(15,7)+first(1)+H("21 09 29"))
patch(0x414f,0x4166,reg(2,7)+slot(3)+H("74 01 f0 21 09 30"))
for salt in range(256):
    patch(0x141,0x163,("D9"+chr(511)+chr(256)+chr(511)*5+chr(256)*2+chr(511)*5+chr(256+salt)).encode("utf-16le"))
    crc=binascii.crc_hqx(img[512:512+78955],0)
    struct.pack_into(">H",img,12,crc)
    total=sum(struct.unpack_from(">9H",img))
    if total<65536:break
struct.pack_into(">H",img,18,65535-total)
assert len(img)==len(base) and sum(struct.unpack_from(">10H",img))==65535
assert all(i in allowed for i,(a,b) in enumerate(zip(base,img)) if a!=b)
(root/"diag108-d9.bin").write_bytes(img)
print(hashlib.sha256(img).hexdigest(),hex(crc))
