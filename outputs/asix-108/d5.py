from pathlib import Path
import hashlib, struct, binascii

root=Path(__file__).resolve().parent
base=(root/"diag108-d4.bin").read_bytes()
assert hashlib.sha256(base).hexdigest()=="9f6e7a43ccee1be637830a833d22fab5a13e8a8e822605eecb1d3fbbe948de81"
img=bytearray(base)
allowed={12,13,18,19}
def patch(pc,end,data):
    assert len(data)<=end-pc
    img[512+pc:512+end]=data.ljust(end-pc,b"\0")
    allowed.update(range(512+pc,512+end))

H=bytes.fromhex
def ptr(a):return b"\x90"+a.to_bytes(3,"big")
def slot(i):return ptr(0x149f+2*i)
def jump(a):return b"\x01"+a.to_bytes(2,"big")
def count(i):return slot(i)+H("e0 04 f0")
def sample(i,a):return ptr(a)+H("e0")+slot(i)+H("f0")
def sticky(i,a):return ptr(a)+H("e0 60 05")+slot(i)+H("f0")

# Last nonzero value persists. Keep the original branches out of the logging areas.
patch(0x3ec8,0x3eca,H("80 18"))
patch(0x427d,0x427f,H("80 16"))
patch(0x3f71,0x3f84,sticky(10,0x76e)+jump(0x414f))
patch(0x414f,0x4166,sample(13,0x1675)+sample(14,0x14c2)+jump(0x4079))
# Stock leaf 45B5 loads 162C..162F to R4..R7.
patch(0x4079,0x4095,H("11 45 b5")+slot(4)+H("ec f0 a3 a3 ed f0 a3 a3 ee f0 a3 a3 ef f0")+jump(0x427f))
patch(0x427f,0x4295,sticky(11,0x1494)+jump(0x3eca))
patch(0x3eca,0x3ee2,sticky(12,0x14c1)+count(15)+jump(0x3f84))
# Count actual calls without forcing either short-circuited function.
patch(0x4122,0x412c,count(8)+jump(0x40eb))
patch(0x40eb,0x4100,H("31 28 db 60 10")+count(9)+H("31 2d 30 60 04")+jump(0x412c))
patch(0x4100,0x4102,H("80 7b"))
# Capture link at startup before replaying the original BE read.
patch(0x7485,0x74a4,H("7f 02 11 25 31")+slot(3)+H("ef f0")+slot(2)+H("74 53 f0")+H("7f be 11 25 31"))
for salt in range(256):
    patch(0x141,0x163,("D5."+chr(256)*13+chr(256+salt)).encode("utf-16le"))
    crc=binascii.crc_hqx(img[512:512+78955],0)
    struct.pack_into(">H",img,12,crc)
    total=sum(struct.unpack_from(">9H",img))
    if total<65536:break
struct.pack_into(">H",img,18,65535-total)
assert len(img)==len(base) and sum(struct.unpack_from(">10H",img))==65535
assert all(i in allowed for i,(a,b) in enumerate(zip(base,img)) if a!=b)
(root/"diag108-d5.bin").write_bytes(img)
print(hashlib.sha256(img).hexdigest(),hex(crc))
