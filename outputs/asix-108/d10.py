from pathlib import Path
import binascii, hashlib, struct
root=Path(__file__).resolve().parent
base=(root/"diag108-d9.bin").read_bytes()
stock=(root.parents[1]/"work/compare/v7.bin").read_bytes()
assert hashlib.sha256(base).hexdigest()=="130e6bac6bd177370639c1e65a72d293d9f7742a13d1d2d74585d42007db440e"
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

# Retire displaced D9 hooks before reusing their space.
for a,b in [(0x8af8,0x8afb),(0x8b27,0x8b2a),(0x8d99,0x8d9f),(0x8dad,0x8dc5),
            (0xc30b,0xc30f),(0xc333,0xc336),(0x33af,0x33b2),(0x108f8,0x108fb),
            (0x108ec,0x108ef)]:
    patch(a,b,stock[a:b])
# 3418 returned in R4:R7, popped into R0:R3. 341C in R4:R7.
patch(0x3213,0x3216,call(0x33fb))
patch(0x33fb,0x340c,reg(7,3)+reg(8,7)+jump(0xae4))
# Capture R4:R7 immediately after 4A42; replay AND, latch clear.
patch(0x8d27,0x8d2a,call(0x3eca))
patch(0x3eca,0x3ee2,capture(3)+jump(0x343a))
patch(0x343a,0x344b,H("ef 54 04 70 08")+slot(9)+H("74 01 f0 e4 22"))
# Record first direct 1800 call site. R7 and A are cleared by 31AA.
for j,site in enumerate((0x33ac,0x92ab,0xc308,0x108f5,0x109df)):
    assert stock[site:site+3]==call(0x31aa)
    patch(site,site+3,call(0x4079+5*j))
patch(0x4079,0x4095,b"".join(bytes([0x7f,j])+jump(0x414f) for j in range(1,6)))
patch(0x414f,0x4166,slot(10)+H("e0 60 03")+jump(0x31aa)+H("ef f0")+jump(0x40eb))
def sample(a,i):return H("90 00 08")+bytes([a,0xe0])+slot(i)+H("f0")
patch(0x40eb,0x4102,sample(0x9c,11)+sample(0x98,12)+jump(0x427f))
patch(0x427f,0x4295,sample(0x88,13)+jump(0x31aa))
# Direct assignment latch.
patch(0x10938,0x10940,jump(0x7483))
patch(0x7483,0x749b,slot(15)+H("74 01 f0")+stock[0x10938:0x10940])
for salt in range(256):
    patch(0x141,0x163,("D10"+chr(511)*6+chr(256)*2+chr(511)*3+chr(256)*2+chr(256+salt)).encode("utf-16le"))
    crc=binascii.crc_hqx(img[512:512+78955],0)
    struct.pack_into(">H",img,12,crc)
    total=sum(struct.unpack_from(">9H",img))
    if total<65536:break
struct.pack_into(">H",img,18,65535-total)
assert len(img)==len(base) and sum(struct.unpack_from(">10H",img))==65535
assert all(i in allowed for i,(a,b) in enumerate(zip(base,img)) if a!=b)
(root/"diag108-d10.bin").write_bytes(img)
print(hashlib.sha256(img).hexdigest(),hex(crc))
