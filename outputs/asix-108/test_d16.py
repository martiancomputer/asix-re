from pathlib import Path
import binascii,struct
p=Path(__file__).parent
im=(p/'diag108-d16.bin').read_bytes()
b=im[512:]
assert sum(struct.unpack('>10H',im[:20]))==65535 and binascii.crc_hqx(b[:78955],0)==int.from_bytes(im[12:14],'big')
assert 'Boundaries verified' in (p/'d16-listing.txt').read_text()
assert b[0x455d]==0x86 and (0x4f & ~b[0x455d])==0x49
assert b[0x8d92:0x8d99]==bytes.fromhex('7d047c341131aa')
d=b[0x13f:0x163]
assert len(d)==36 and d[2:8:2]==b'D16' and not any(d[x] for x in [21,29,30,32,34])
exec((p/'capture_d16.py').read_text().split('start=time.monotonic()')[0].replace('import usb.core',''))
print(decode(d))
for r in range(256):
 pc=0x8d99
 mem={0x14b2:0}
 for step in range(40):
    op=b[pc];pc+=1
    if op==0x90: ptr=int.from_bytes(b[pc:pc+3],'big');pc+=3
    elif op==0xef:a=r
    elif op==0xe0:a=mem[ptr]
    elif op==0xf0:mem[ptr]=a
    elif op==0xa3:ptr+=1
    elif op==4:a=(a+1)&255
    elif op==0x54:a&=b[pc];pc+=1
    elif op==0x74:a=b[pc];pc+=1
    elif op in (0x60,0x80):pc+=1+(b[pc] if op==0x80 or not a else 0)
    elif op==0x11:
        assert b[pc:pc+2]==bytes.fromhex('354f') and b[0x354f:0x3556]==bytes.fromhex('ffe4fefdfcef22')
        pc+=2
    else:raise ValueError(hex(pc))
    if pc==0x8dc5:break
 assert pc==0x8dc5 and ptr==0x772 and mem=={0x14b1:r,0x14b2:1,0x14b3:a,0x772:a} and a==(2 if r&16 else 3)
print('256/256 decision paths passed')
