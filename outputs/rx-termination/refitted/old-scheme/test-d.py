import runpy,tempfile,ctypes,struct,threading,os,time
from pathlib import Path
from unittest.mock import patch
g=runpy.run_path('experiment-d.py')['monitor'].__globals__
with tempfile.TemporaryDirectory() as d:
    g['dev']=p=Path(d)
    for i in range(2):
        f=p/(p.name+':2.'+str(i))
        f.mkdir()
        (f/'authorized').write_text('1')
    g['block'](p)
    assert len(g['interfaces'](p))==2 and all(g['rd'](i/'authorized')=='0' for i in g['interfaces'](p))
g.update(initial=(1,61),existing={(1,61)})
a,b=os.pipe()
records=[]
def fake(fd,op,arg,mut):
    assert op==0x40189206
    ptr,data,size=struct.unpack('@PPN',arg)
    assert data==size==0
    os.read(fd,1)
    ctypes.memmove(ptr,records.pop(0),48)
for v in (0x2414,0x1800,0x2534,0x241c):
    for e in (b'S',b'C'):
        records.append(struct.pack('=QcBBBHBBqiiII8s',100,e,2,128,61,1,0,0,1000,123,0,4,4 if e==b'C' else 0,struct.pack('<BBHHH',192,129,v,0,4)))
with patch('fcntl.ioctl',fake):
    threading.Thread(target=g['monitor'],args=([a],),daemon=True).start()
    os.write(b,b'123456')
    assert not g['seen'].wait(.1)
    os.write(b,b'78')
    assert g['seen'].wait(1)
    time.sleep(.05)
print('PASS interface paths, header-only ioctl, four completion gate')
