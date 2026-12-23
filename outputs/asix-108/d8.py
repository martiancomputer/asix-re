from pathlib import Path
import binascii, hashlib, struct
root=Path(__file__).resolve().parent
base=(root/"diag108-d7.bin").read_bytes()
stock=(root.parents[1]/"work/compare/v7.bin").read_bytes()
assert hashlib.sha256(base).hexdigest()=="4cf45d300631d66217cdf1bd25810c2db988e7b340588448802cdc2040b66a8a"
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

for a,b in [(0x7481,0x74a4),(0x8dad,0x8dc5),(0x10940,0x10950)]:
    patch(a,b,stock[a:b])
patch(0x3f71,0x3f84,H("90 00 07 72 e0")+slot(14)+H("f0"))
patch(0x10938,0x10940,H("01 42 7f"))
patch(0x427f,0x4295,slot(13)+H("74 01 f0")+stock[0x10938:0x10940])
# First three raw low bytes, FF reserved as empty.
for site in (0x33af,0x108f8):
    patch(site,site+3,H("11 40 79"))
patch(0x4079,0x4095,slot(10)+H("e0 04 60 0c a3 a3 e0 04 60 06 a3 a3 e0 04 70 02 ef f0 21 09 29"))
# Save both 32-bit hardware reads before masking.
patch(0x108ec,0x108ef,H("11 41 4f"))
patch(0x414f,0x4166,capture(2)+H("21 09 30"))
patch(0x8d99,0x8d9f,H("11 3e ca"))
patch(0x3eca,0x3ee2,capture(6)+H("ef 54 10 01 35 4f"))
patch(0xc333,0xc336,H("01 40 eb"))
patch(0x40eb,0x4102,slot(15)+H("e5 25 f0 e4 01 2c 9c"))
for salt in range(256):
    patch(0x141,0x163,("D8"+chr(511)*11+chr(256)*2+chr(511)+chr(256+salt)).encode("utf-16le"))
    crc=binascii.crc_hqx(img[512:512+78955],0)
    struct.pack_into(">H",img,12,crc)
    total=sum(struct.unpack_from(">9H",img))
    if total<65536:break
struct.pack_into(">H",img,18,65535-total)
assert len(img)==len(base) and sum(struct.unpack_from(">10H",img))==65535
assert all(i in allowed for i,(a,b) in enumerate(zip(base,img)) if a!=b)
(root/"diag108-d8.bin").write_bytes(img)
print(hashlib.sha256(img).hexdigest(),hex(crc))
