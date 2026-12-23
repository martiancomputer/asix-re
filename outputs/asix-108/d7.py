from pathlib import Path
import binascii, hashlib, struct
root=Path(__file__).resolve().parent
base=(root/"diag108-d6.bin").read_bytes()
stock=(root.parents[1]/"work/compare/v7.bin").read_bytes()
assert hashlib.sha256(base).hexdigest()=="11be672b303b7f278f1f4b5d860c1e81fbfb482d9b3b7e4e1b3655f8ed7b3070"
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

# Retire D6 redirections, retaining its bypass of optional print routines.
for a,b in [(0x3fa0,0x3fa5),(0x4122,0x412c)]:
    patch(a,b,stock[a:b])
patch(0x3f71,0x3f84,H("90 00 07 72 e0")+slot(11)+H("f0")+count(15))
# Capture R4..R7 immediately before masking R7. Tail-jump to the original helper.
for site,target,index,limit,regs in [
        (0x33af,0x3eca,4,0x3ee2,[4,5,6,7]),
        (0x108f8,0x40eb,8,0x4102,[6,7])]:
    assert stock[site:site+3]==H("31 09 29")
    patch(site,site+3,b"\x11"+target.to_bytes(2,"big"))
    stores=H("a3 a3").join(bytes([0xe8+r,0xf0]) for r in regs)
    patch(target,limit,slot(index)+stores+H("21 09 29"))
# Both the inline table and the ordinary calls use these same writer entries.
for i,(site,target,limit) in enumerate([(0x10938,0x4079,0x4095),
        (0x10940,0x427f,0x4295),(0x10948,0x414f,0x4166)]):
    body=stock[site:site+8]
    assert body==H("90 00 07 72 74")+bytes([i+1,0xf0,0x22])
    patch(site,site+8,jump(target))
    latch=slot(10)+H("74 01 f0") if i==0 else b""
    patch(target,limit,count(12+i)+latch+body)
# A still contains 2 or 3 after the alternate writer. Replace its optional log.
patch(0x8dad,0x8dc5,H("64 02 70 09")+count(13)+H("80 07")+count(14))
for salt in range(256):
    patch(0x141,0x163,("D7."+chr(256)*13+chr(256+salt)).encode("utf-16le"))
    crc=binascii.crc_hqx(img[512:512+78955],0)
    struct.pack_into(">H",img,12,crc)
    total=sum(struct.unpack_from(">9H",img))
    if total<65536:break
struct.pack_into(">H",img,18,65535-total)
assert len(img)==len(base) and sum(struct.unpack_from(">10H",img))==65535
assert all(i in allowed for i,(a,b) in enumerate(zip(base,img)) if a!=b)
(root/"diag108-d7.bin").write_bytes(img)
print(hashlib.sha256(img).hexdigest(),hex(crc))
