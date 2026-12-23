from pathlib import Path
import binascii, hashlib, struct
root=Path(__file__).resolve().parent
base=(root/"diag108-d13.bin").read_bytes()
stock=(root.parents[1]/"work/compare/v7.bin").read_bytes()
assert hashlib.sha256(base).hexdigest()=="db48676c48765efba900d1eedf09d62c2c98864af626d5ed99ad26c5ccb223cb"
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
def history(start,end,tail):
    return H("90 00 14")+bytes([start])+H("e0 04 60 0a a3 a3 e5 82 64")+bytes([end])+H("70 f4 80 02 ef f0")+tail
for a in (0x4897,0x48a3,0x48af,0x31e8):
    patch(a,a+3,stock[a:a+3])
patch(0x414f,0x4166,history(0xa5,0xad,H("21 09 30")))
patch(0x427f,0x4289,slot(7)+H("ef f0 54 3f 22"))
patch(0x3586,0x3589,call(0x4289))
patch(0x4289,0x4295,slot(8)+H("ef f0 54 02 22"))
patch(0x48c9,0x48cc,call(0x343a))
patch(0x343a,0x344b,count(11)+jump(0x91b2))
# common write tails. R4:R5 address, direct 28 low byte of staged data.
for site,start,end,addr,i in [(0x4a6b,0x4079,0x4095,0x3e50,9),(0x90e3,0x8daf,0x8dc5,0x3404,10)]:
    assert stock[site:site+3]==jump(0x2c9c)
    save=slot(i)+H("e5 28 f0")
    if i==9: save+=H("90 00 14 b6 e0 04 f0")
    patch(site,site+3,jump(start))
    patch(start,end,bytes([0xed,0x64,addr&255,0x70,len(save)+5,0xec,0x64,addr>>8,0x70,len(save)])+save+jump(0x2c9c))
patch(0x3213,0x3216,call(0x40eb))
patch(0x40eb,0x4102,slot(13)+H("ea f0 a3 a3 eb f0 a3 a3 ee f0 a3 a3 ef f0")+jump(0xae4))
for a in (0x33af,0x92ae,0x108f8):patch(a,a+3,call(0x7483))
# ensure speed high bytes never become surrogate UTF16 values: store masked code
patch(0x7491,0x7494,jump(0x3444))
patch(0x3444,0x344b,H("ef 54 07 ff")+jump(0x3eca))
for salt in range(1,128):
    patch(0x141,0x163,("D14"+chr(0xffff)*8+chr(256)*2+chr(511)*4).encode("utf-16le"))
    img[0x342+2*13]=salt
    crc=binascii.crc_hqx(img[512:512+78955],0)
    struct.pack_into(">H",img,12,crc)
    total=sum(struct.unpack_from(">9H",img))
    if total<65536:break
struct.pack_into(">H",img,18,65535-total)
assert len(img)==len(base) and sum(struct.unpack_from(">10H",img))==65535
assert all(i in allowed for i,(a,b) in enumerate(zip(base,img)) if a!=b)
(root/"diag108-d14.bin").write_bytes(img)
print(hashlib.sha256(img).hexdigest(),hex(crc))
