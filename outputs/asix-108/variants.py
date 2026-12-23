from pathlib import Path
import binascii,struct,hashlib
root=Path(__file__).resolve().parent
sha=lambda b:hashlib.sha256(b).hexdigest()
H=bytes.fromhex
base=(root/'diag108-d16.bin').read_bytes()
if not __debug__ or sha(base)!='a1d0d0d896f0ab86d8216fe3a6445775d0ed5eccf001c8107b4e463326f137ef':raise ValueError('D16 base')
masks={16:0x86,17:0x85,18:0x83,19:0x84,20:0x82,21:0x81,22:0x80,23:0x87,24:0x86}
def build(n):
 if n==16:return base
 b=bytearray(base[512:])
 def patch(pc,old,new):
    assert b[pc:pc+len(old)]==old and len(old)==len(new)
    b[pc:pc+len(old)]=new
 patch(0x455d,H('86'),bytes([masks[n]]))
 for pc,old,new in [(0x48a6,'114079','310930'),(0x48b2,'1133fb','ef543f'),(0x48c1,'11408a','310950'),(0x3586,'ef5402','1133fb')]:
    patch(pc,H(old),H(new))
 b[0x33fb:0x340c]=H('900014b9 ef f0 a3 e0 04 f0 ef5402 22').ljust(17,b'\0')
 for k,(pc,fn) in enumerate([(0x3563,0xe8),(0x3595,0xea),(0x35cb,0xe8)]):
    dst=0x4079+k*9
    orig=bytes([17,0x35,fn])
    patch(pc,orig,bytes([17,0x40,dst&255]))
    b[dst:dst+9]=orig+H('900014')+bytes([0xb5+2*k if k<2 else 0xbb])+H('f022')
 b[0x4094]=0
 for salt in range(1,128):
    b[0x141:0x163]=(f'D{n}'+chr(511)*6+chr(255)+chr(511)*3+chr(255)+chr(511)+chr(0)+chr(salt<<8)).encode('utf-16le')
    im=bytearray(base[:512])+b
    struct.pack_into('>H',im,12,binascii.crc_hqx(b[:78955],0))
    s=sum(struct.unpack_from('>9H',im))
    if s<=65535:break
 struct.pack_into('>H',im,18,65535-s)
 validate(n,im)
 return bytes(im)
def validate(n,im):
 b=im[512:]
 assert len(im)==len(base) and sum(struct.unpack_from('>10H',im))==65535
 assert binascii.crc_hqx(b[:78955],0)==int.from_bytes(im[12:14],'big')
 assert b[0x141:0x147:2]==f'D{n}'.encode() and b[0x455d]==masks[n]
 allow={12,13,18,19}
 for a,l in [(0x141,34),(0x455d,1),(0x33fb,17),(0x4079,28)]+[(a,3) for a in [0x3563,0x3595,0x35cb,0x3586,0x48a6,0x48b2,0x48c1]]:
    allow.update(range(a+512,a+512+l))
 assert all(i in allow for i,(x,y) in enumerate(zip(base,im)) if x!=y)
 for pc,out in [(0x3563,0xb5),(0x3595,0xb7),(0x35cb,0xbb)]:
    target=int.from_bytes(b[pc+1:pc+3],'big')
    assert b[pc]==17 and b[target:target+9]==base[512+pc:515+pc]+H('900014')+bytes([out])+H('f022')
 assert b[0x3586:0x358e]==H('1133fb11354f7023') and b[0x33fb:0x3409]==H('900014b9eff0a3e004f0ef540222')
 assert b[0x8d92:0x8dc5]==base[512+0x8d92:512+0x8dc5]
 for x in range(256):assert (x&~masks[n])==((x&0x78)|(x&(7^ (masks[n]&7))))
def save(n):
 im=build(n)
 p=root/f'diag108-d{n}.bin'
 if p.exists():assert p.read_bytes()==im
 else:p.write_bytes(im)
 return im
if __name__=='__main__':
 for n in masks:
    print(n,sha(save(n) if n==17 else build(n)))
