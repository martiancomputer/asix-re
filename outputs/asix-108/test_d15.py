from pathlib import Path
import struct,binascii
p=Path(__file__).parent
b=(p/'diag108-d15.bin').read_bytes()
assert sum(struct.unpack('>10H',b[:20]))==65535 and binascii.crc_hqx(b[512:79467],0)==int.from_bytes(b[12:14],'big')
assert 'Boundaries verified' in (p/'d15-listing.txt').read_text()
exec((p/'capture_d15.py').read_text().split('start=time.monotonic()')[0].replace('import usb.core',''))
d=bytearray(b[0x33f:0x363])
assert len(d)==36 and d[2:8:2]==b'D15' and d[32:35]==bytes(3)
for i in range(256):
 for base in (0xa5,0xb1):
    if (i&252) or i==3: continue
    assert base<=base+4*i<=base+8 and base+4*i+3<0xbd
for t in range(1,13):
 j=int(t>6)
 d[32+j]=3
 for k in range(3):
    i=8+12*j+4*k
    d[i:i+4]=bytes([0x49,t,0x48,1])
 assert 'invalid' not in decode(d) and decode(d).count('@')==3*(1+j)
print('D15 CRC, header, bounds and decoder checks passed')
