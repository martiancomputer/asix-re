import runpy,struct,ctypes,time
from unittest.mock import patch
g=runpy.run_path('experiment-f.py')['pulse'].__globals__
g['log']=lambda *a: None
for mode in ['normal','bad','low-error','disconnect','ss']:
    writes=[];alts=[]
    vals={0x2414:256,0x241c:1,0x1800:0x02000003,0x2410:0x223,0x260c:0x7f007f,0x2610:0x300,0x2534:0x3fff0101}
    if mode=='bad':vals[0x241c]=3
    def ioctl(fd,cmd,data,*args):
        assert fd==-1
        if cmd==0x80085504:
            alts.append(struct.unpack('=II',data));return 0
        assert cmd==0xc0185500
        bm,r,a,i,n,t,ptr=struct.unpack('@BBHHHIP',data)
        assert (r,i,n)==(129,0,4)
        b=ctypes.c_uint32.from_address(ptr)
        if bm==64:
            assert a==0x241c
            writes.append((b.value,time.monotonic()))
            if mode=='disconnect' and len(writes)==2:raise OSError(19,'gone')
            vals[a]=b.value
        else:
            assert bm==192
            if mode=='low-error' and len(writes)==1:raise OSError(5,'I/O')
            b.value=13 if mode=='ss' and len(writes)==2 and a==0x2534 else vals[a]
        return 4
    with patch('fcntl.ioctl',ioctl):
        for alt in g['steps']:g['transfer'](-1,alt)
        assert alts==[(1,1),(1,0)]
        try:g['pulse'](-1,lambda:None)
        except (RuntimeError,OSError):assert mode in ('bad','low-error','disconnect')
        else:assert mode in ('normal','ss')
        assert [w[0] for w in writes]==([] if mode=='bad' else [0,1])
        if mode=='normal':assert .049<=writes[1][1]-writes[0][1]<.08
        print('PASS',mode)
for addr,val in [(0x2414,0),(0x241c,2)]:
    try:g['reg'](-1,addr,val)
    except ValueError:pass
    else:raise AssertionError
print('PASS write limits')
