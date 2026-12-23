from pathlib import Path
import runpy,struct,ctypes,time
from unittest.mock import patch
g=runpy.run_path('experiment-j.py')['pulse'].__globals__
g['log']=lambda *a: None
for mode in ['normal','bad','low-error','disconnect','ss','fresh','later','invalid']:
    writes=[];alts=[]
    vals={0x3e30:0x208,0x2418:0,0x3e10:0,0x3e14:0,0x3e50:0,0x2414:256,0x241c:1,0x1800:0x02000003,0x2410:0x223,0x260c:0x7f007f,0x2610:0x300,0x3e00:0,0x3e08:0,0x2534:0x3fff0101}
    if mode in ('fresh','later'):vals[0x2414]=0x200
    if mode=='invalid':vals[0x2414]=0x300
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
            if b.value and mode=='fresh':vals[0x2414]=0x100
        else:
            assert bm==192
            if mode=='low-error' and len(writes)==1:raise OSError(5,'I/O')
            b.value=13 if mode=='ss' and len(writes)==2 and a==0x2534 else vals[a]
        return 4
    with patch('fcntl.ioctl',ioctl):
        for alt in g['steps']:g['transfer'](-1,alt)
        assert alts==[(1,1),(1,0)]
        try:g['pulse'](-1,lambda:None,50,mode in ('fresh','invalid'))
        except (RuntimeError,OSError):assert mode=="ss" or mode in ('bad','low-error','disconnect','invalid','later')
        else:assert mode in ('normal','fresh')
        assert [w[0] for w in writes]==([] if mode in ('bad','invalid','later') else [0,1])
        if mode=='normal':assert .049<=writes[1][1]-writes[0][1]<.08
        print('PASS',mode)
for addr,val in [(0x2414,0),(0x241c,2)]:
    try:g['reg'](-1,addr,val)
    except ValueError:pass
    else:raise AssertionError
print('PASS write limits')
import tempfile,os
events=[]
g['log']=lambda *args:events.append(args)
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp)
    for name,raw in [('port01','0x00000e03'),('port05','0x000002a0')]:
        (root/name).mkdir()
        (root/name/'portsc').write_text(raw)
    with open(root/'port05/portsc','r+b',buffering=0) as f:
        host=g['Ports'](root)
        host.start()
        host.burst()
        host.lo=time.monotonic_ns()
        time.sleep(.05)
        host.hi=time.monotonic_ns()
        time.sleep(.02)
        os.pwrite(f.fileno(),b'0x000002e0',0)
        time.sleep(.002)
        os.pwrite(f.fileno(),b'0x000002a0',0)
        time.sleep(.51)
        host.finish()
    assert any(ev[:3]==('SS_CHECK','low','RxDetect only') for ev in events)
    assert any(ev[:3]==('SS_CHECK','retry','Observed outside RxDetect') for ev in events)
    assert [ev[6] for ev in events if ev[:2]==('PORT_CHANGE','SS')]==[5,7,5]
    print('PASS simulated RxDetect -> Polling -> RxDetect, two-port coverage')
    events.clear()
    host.lo=host.rows[0][1];host.hi=host.lo+50000000
    host.rows=host.rows[:5]
    host.finish()
    assert any('INCOMPLETE pulse coverage' in ev for ev in events)
    print('PASS incomplete window detected')
from types import SimpleNamespace
for seed in range(100):
    plan=list(g['plan'](seed))
    assert len(plan)==25 and plan[0]==('initial',0)
    assert list(g['plan'](seed))==plan
    assert sum(group=='short' for group,d in plan[1::2])==6
    for a,b in zip(plan[1::2],plan[2::2]):
        assert {a[0],b[0]}=={'short','long'}
        for group,d in (a,b):
            assert (2030<=d<=2110 if group=='short' else 3400<=d<=3950)
print('PASS 100 paired schedules')
for low,retry in [(0,0),(0,1),(1,0),(1,1)]:
    states=[(0,t,t+1,0x2e0 if flag else 0x2a0) for t,flag in [(100,low),(300,retry),(600,retry)]]
    result=g['classify'](states,10,200)
    assert (result[0],result[1] is not None)==(low,retry)
print('PASS low and retry polling attribution')
for stop in ('limit','ss','lost','coverage','polling'):
    trials=[]
    host=SimpleNamespace(linked=False,ss=0x2a0,report=lambda:stop!='coverage',rows=[])
    def shot(fd,guard,hold,initial_trial):
        assert initial_trial==(len(trials)==0)
        assert hold==50
        trials.append(hold)
        host.lo=g['clock']()
        host.hi=host.lo+hold*1000000
        if stop=='ss':host.linked=True
        if stop=='lost':raise OSError(19,'gone')
        if stop=='polling':host.ss=0x2e0
    from itertools import count
    with patch.dict(g,ports=host,rd=lambda p:'active',pulse=shot,dev=Path('/nonexistent'),clock=count(1,5000000000).__next__),patch('time.sleep',lambda n:None):
        try:g['series'](-1,lambda:None)
        except (OSError,RuntimeError):assert stop in ('lost','coverage','polling')
        assert len(trials)==(25 if stop=='limit' else 1)
    print('PASS series',stop)
for case in ['recover','early','late','other','wrongreg','ss','hs','baseline','lost']:
    reads=[]
    host=SimpleNamespace(linked=case=='ss',ss=0x2a0,hs=0 if case=='hs' else 0xe03)
    def read(fd,a):
        assert fd==123
        reads.append(a)
        return 0 if case=='baseline' else vals[a]
    def guard():
        if case=='lost':raise RuntimeError('lost')
    vals[0x241c]=1;vals[0x2414]=0x100
    with patch.dict(g,ports=host,reg=read,dev=Path('/nonexistent')),patch('time.sleep',lambda n:None):
        try:g['check_recovery'](123,guard,0x3e30 if case=='wrongreg' else 0x2414,{'early':84000,'late':95000}.get(case,89000),OSError(71 if case=='other' else 110,'test'))
        except (RuntimeError,OSError):assert case!='recover'
        else:assert case=='recover' and len(reads)==14
print('PASS recovery and 8 rejection paths')
