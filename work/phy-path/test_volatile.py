import runpy,ctypes,struct
from unittest.mock import patch
from types import SimpleNamespace
g=runpy.run_path('volatile.py')['stage'].__globals__
g['emit']=lambda *a,**kw:None
D=g['Device']
for mode in ('normal','linked','lost','bad','gate','readback','pending'):
    d=object.__new__(D);d.fd=77
    d.host=SimpleNamespace(linked=mode=='linked')
    def guard():
        if d.host.linked:raise RuntimeError('SS')
    d.guard=guard
    writes=[]
    vals={a:0 for a in g['keys']}|g['expected']|{0x2414:0x100}
    if mode=='bad':vals[0x3e30]=0x20a
    def ioctl(fd,cmd,req,mutable):
        bm,r,a,i,n,t,ptr=struct.unpack('@BBHHHIP',req)
        assert fd==77 and cmd==0xc0185500 and r==129 and i==0 and n==4
        b=ctypes.c_uint32.from_address(ptr)
        if bm==64:
            writes.append((a,b.value));vals[a]=b.value
            if mode=='lost' and len(writes)==2:raise OSError(19,'lost')
            if mode=='pending' and len(writes)==2:d.host.linked=True
            if mode=='gate' and len(writes)==1:vals[a]=1
            if mode=='readback' and len(writes)==2:vals[a]^=1
        else:b.value=vals[a]
        return 4
    with patch('fcntl.ioctl',ioctl):
        try:g['stage'](d)
        except (RuntimeError,OSError):assert mode!='normal'
        else:
            assert mode=='normal'
            assert writes==[(0x241c,0)]+[(k,g['allowed'][k]) for k,_,_ in g['prep']]+[(0x241c,1)]
        if mode in ('linked','bad'):assert not writes
        elif mode=='pending':assert len(writes)==2
        else:assert writes[-1]==(0x241c,1)
    print('PASS',mode)
for req in [(64,129,0x3e98,0,4,1),(64,129,0x1800,0,4,0),(64,129,0x241c,0,4,2),(64,129,0x3e00,0,4,1),(64,0x10,0x18e9,15,4,1),(64,129,0x3e08,1,4,0)]:
    try:d._ctrl(*req)
    except RuntimeError:pass
    else:raise AssertionError(req)
print('PASS address, bank and value restrictions')
