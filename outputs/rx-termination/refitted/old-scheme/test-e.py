from unittest.mock import patch
import runpy,struct,ctypes
from pathlib import Path
g=runpy.run_path('experiment-e.py')
seen=[]
def ioctl(fd,cmd,data,*args):
    if cmd==0x80085504:
        i,v=struct.unpack('=II',data)
        seen.append((1,11,v,i,0));return 0
    assert cmd==0xc0185500
    bm,r,v,i,n,t,ptr=struct.unpack('@BBHHHIP',data)
    seen.append((bm,r,v,i,n))
    if r==128:ctypes.memmove(ptr+4,struct.pack('<I',32768),4)
    if r==134:assert ctypes.string_at(ptr,n)==bytes.fromhex('00400000')
    if r==136:assert ctypes.string_at(ptr,n)==bytes.fromhex('ea05')
    return 26 if bm==128 else n
with patch('fcntl.ioctl',ioctl):
    for step in g['steps']:g['transfer'](-1,step)
expected=[tuple(int(x,16) for x in l.split()[4:9]) for l in Path('experiment-d-v2.log').read_text().splitlines() if l.startswith('1798044246.') and ' EP0 1:62 S ' in l]
assert len(expected)==10 and expected==seen,(expected,seen)
print('PASS ten setup packets, order, lengths and both size buffers')
