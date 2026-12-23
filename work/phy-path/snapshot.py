"""USB IN only. Require an already configured AX88179A. No claim or reset."""
from pathlib import Path
import os,ctypes,fcntl,struct,json
root=Path(__file__).resolve().parents[2]
dev=Path('/sys/bus/usb/devices')
def rd(d,k):return (d/k).read_text().strip()
matches=[p for p in (dev/'1-1',dev/'2-1') if p.exists() and [rd(p,k) for k in ('idVendor','idProduct','bcdDevice')]==['0b95','1790','0200']]
p,=matches
assert rd(p,'speed')=='480' and rd(p,'bConfigurationValue')=='2'
n=int(rd(p,'devnum'))
fd=os.open('/dev/bus/usb/%03d/%03d'%(int(rd(p,'busnum')),n),os.O_RDWR)
def read(k):
    assert int(rd(p,'devnum'))==n
    buf=ctypes.c_uint32()
    req=bytearray(struct.pack('@BBHHHIP',0xc0,0x81,k,0,4,900,ctypes.addressof(buf)))
    if fcntl.ioctl(fd,0xc0005500|(len(req)<<16),req,True)!=4:raise RuntimeError('short IN')
    return '%08x'%buf.value
keys=(0x3404,0x3444,0x260c,0x2610,0x2410,0x2414,0x241c,0x2534,0x1800,0x3e00,0x3e08,0x3e10,0x3e14,0x3e30,0x3e50)
try:rows=[{f'{k:04x}':read(k) for k in order} for order in (keys,keys[::-1],keys)]
finally:os.close(fd)
assert rows[0]==rows[1]==rows[2]
print(rows[0])
(root/'outputs/phy-path/live.json').write_text(json.dumps(rows,indent=2)+'\n')
