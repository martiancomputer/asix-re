from pathlib import Path
import binascii, hashlib, struct
root=Path(__file__).resolve().parent
base=(root/"diag108-d12.bin").read_bytes()
stock=(root.parents[1]/"work/compare/v7.bin").read_bytes()
assert hashlib.sha256(base).hexdigest()=="dfeeb11b87e87a408ff7816b8f7d849bebacf7e5786489fa83e1dfbc59b2727e"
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
for site in (0x3253,0x2da5):
    patch(site,site+3,stock[site:site+3])
def hook(site,target):
    assert base[512+site:515+site]==stock[site:site+3]
    patch(site,site+3,call(target))
hook(0x4897,0x343a)
patch(0x343a,0x344b,count(11)+H("ef 54 02 22"))
# Count branch fallthroughs to both reads and the equality path.
for i,site,target in [(11,0x48a3,0x8daf),(12,0x48af,0x8db9)]:
    hook(site,target)
    patch(target,target+10,slot(i)[:3]+bytes([0xa0+2*i])+H("e0 04 f0")+jump(0x31aa))
hook(0x48a6,0x414f)
patch(0x414f,0x4166,capture(3)+H("21 09 30"))
hook(0x48b2,0x427f)
patch(0x427f,0x4295,capture(7)+H("ef 54 3f 22"))
hook(0x48c1,0x33fb)
patch(0x33fb,0x340c,count(12)+H("21 09 50"))
# Skip occupied slots up to exclusive DPL bound, no extra stack.
def history(start,end,tail):
    return H("90 00 14")+bytes([start])+H("e0 04 60 0a a3 a3 e5 82 64")+bytes([end])+H("70 f4 80 02 ef f0")+tail
patch(0x31e8,0x31eb,call(0x40eb))
patch(0x40eb,0x4102,history(0xb9,0xc1,H("21 32 38")))
for n,site in enumerate((0x33af,0x92ae,0x108f8),1):
    target=0x4079+5*(n-1)
    patch(site,site+3,call(target))
    patch(target,target+5,bytes([0x74,n<<3])+jump(0x4088))
patch(0x4088,0x4095,H("fe ef 54 07 4e ff")+jump(0x7483))
ss=H("ef 54 06 64 04 70 07")+slot(0)+H("74 53 f0")
patch(0x7483,0x749b,ss+jump(0x3eca))
patch(0x7494,0x749b,H("ef 54 07 22"))
patch(0x3f73,0x3f84,ss+jump(0x7494))
patch(0x3eca,0x3ee2,history(0xa6,0xb6,H("21 09 29")))
for salt in range(1,128):
    patch(0x141,0x163,("D13"+chr(0xffff)*8+chr(256)*2+chr(511)*4).encode("utf-16le"))
    img[0x342+2*13]=salt
    crc=binascii.crc_hqx(img[512:512+78955],0)
    struct.pack_into(">H",img,12,crc)
    total=sum(struct.unpack_from(">9H",img))
    if total<65536:break
struct.pack_into(">H",img,18,65535-total)
assert len(img)==len(base) and sum(struct.unpack_from(">10H",img))==65535
assert all(i in allowed for i,(a,b) in enumerate(zip(base,img)) if a!=b)
(root/"diag108-d13.bin").write_bytes(img)
print(hashlib.sha256(img).hexdigest(),hex(crc))
