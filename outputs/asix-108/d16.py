from pathlib import Path
import binascii, hashlib, struct
root=Path(__file__).resolve().parent
base=(root/"diag108-d15.bin").read_bytes()
stock=(root.parents[1]/"work/compare/v7.bin").read_bytes()
assert hashlib.sha256(base).hexdigest()=="e0746966653ca8c247d6e6e8d0d5df4d1ab21afc945b269b9b387c284979ac07"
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
assert base[512+0x455b:512+0x4566]==H('e4 7f 87 11 45 37 74 01 11 42 7f')
patch(0x455d,0x455e,H('86'))
# Replace D15's 3404 write tags with the actual decision-site telemetry.
for a in (0x1f7e,0x48c9,0x916e,0x1095e,0x1f8d,0x46e6):
    patch(a,a+3,stock[a:a+3])
# Preserve R7 until stock mask helper. Keep external skip at 8DAD.
patch(0x8d99,0x8dad,H('90 00 14 b1 ef f0 a3 e0 04 f0 ef 54 10 11 35 4f 80 04'))
patch(0x8daf,0x8dc5,H('90 00 07 72 60 04 74 02 80 02 74 03 f0 90 00 14 b3 f0 90 00 07 72'))
# First and latest gate inputs, followed by original mask helper.
patch(0x48a6,0x48a9,call(0x4079))
patch(0x4079,0x408a,H('90 00 14 b5 e0 04 70 02 ef f0 a3 a3 ef f0 21 09 30'))
patch(0x48c1,0x48c4,call(0x408a))
patch(0x408a,0x4095,count(14)+H('21 09 50'))
patch(0x48b2,0x48b5,call(0x33fb))
patch(0x33fb,0x340c,H('90 00 14 b9 ef f0 a3 e0 04 f0 ef 54 3f 22'))
for salt in range(1,128):
    patch(0x141,0x163,("D16"+chr(511)*6+chr(255)+chr(511)*3+chr(255)+chr(256)+chr(0)+chr(salt<<8)).encode("utf-16le"))
    crc=binascii.crc_hqx(img[512:512+78955],0)
    struct.pack_into(">H",img,12,crc)
    total=sum(struct.unpack_from(">9H",img))
    if total<65536:break
struct.pack_into(">H",img,18,65535-total)
assert len(img)==len(base) and sum(struct.unpack_from(">10H",img))==65535
assert all(i in allowed for i,(a,b) in enumerate(zip(base,img)) if a!=b)
(root/"diag108-d16.bin").write_bytes(img)
print(hashlib.sha256(img).hexdigest(),hex(crc))
