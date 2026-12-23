from pathlib import Path
import runpy,json,time,os,tempfile,errno,fcntl
from unittest.mock import patch
g=runpy.run_path('original_loop.py')['Replay'].step.__globals__
files=Path('../../outputs/rx-termination')
records=sorted([json.loads(p.read_text()) for group in ('capture-yzhi8ah4','capture-l2iryxbw') for p in (files/group).glob('*.json')],key=lambda r:r['origin_ns'])
assert [(r['group'],r['origin_ns']-records[0]['origin_ns']) for r in records]==g['schedule']
print('PASS historical timeline')
class Host:
    ss=0x2a0;hs=0xe03;link=lost=False
    def arm(self):pass
    def guard(self):g['check'](not self.link and not self.lost,'changed')
    def report(self,t):return {k:dict(full=True,states=[5],max_gap_us=10) for k in ['HS','SS']}
class Sim(g['Replay']):
    def idle(self):self.host.guard()
    def io(self,k,val=None):
        self.t+=400000
        if val is not None:
            self.writes.append((self.t,k,val));self.v[k]=val
            if not val and mode=='low':raise OSError(5,'low error')
            return val
        if len(self.writes)==2 and not self.hit:
            dt=self.t-self.writes[-1][0]
            if mode=='ss':self.host.link=True;self.hit=True
            if mode=='disconnect':self.host.lost=True;raise OSError(71,'disconnect')
            if mode in ('late','recover','lost') and dt>=(98000000 if mode=='late' else 89000000):
                self.hit=True;self.t+=500000000
                if mode=='lost':self.host.lost=True
                raise OSError(errno.ETIMEDOUT,'test')
        return self.v[k]
for mode in ('normal','recover','late','ss','lost','disconnect','low'):
    d=object.__new__(Sim);d.host=Host();d.t=100000000000;d.hit=False;d.writes=[]
    d.v=g['baseline']|{0x2414:256,0x2410:547,0x260c:8323199,0x2610:768,0x3e08:0,0x3e00:0x16411020,0x3e50:72,0x3404:1265,0x180c:0xf1090d,0x1030:65537,0x1034:65537,0x3414:1024,0x1c84:0x405100}
    events=[]
    def until(t):d.t=max(d.t,t)
    with patch.dict(g,clock=lambda:d.t,until=until,emit=lambda kind,**kw:events.append((kind,kw))):
        try:d.cycle(1)
        except (RuntimeError,OSError):assert mode not in ('normal','recover')
        else:
            assert mode in ('normal','recover')
            phases=[p for k,p in events if k=='phase']
            assert len(phases)==6 and phases[-1]['partial']==(mode=='recover')
            assert max(abs(p['error_ms']) for p in phases)<0.2
            assert [(k,v)for t,u,k,v in d.samples[:17]]==[(int(k[2:],16),v)for phase,t,u,k,v in records[-1]['reads']]
        assert [(k,v)for t,k,v in d.writes]==[(0x241c,0),(0x241c,1)]
    print('PASS',mode)
g['emit']=lambda *a,**k:None
with tempfile.TemporaryDirectory() as tmp:
    p=object.__new__(g['Ports']);p.link=p.lost=False;p.error=None;p.fast=0
    import threading
    p.done=threading.Event();p.ready=threading.Event();p.thread=threading.Thread(target=p.watch,daemon=True)
    p.files=[]
    for k,x in enumerate((0x2a0,0xe03)):
        f=os.open(tmp+'/'+str(k),os.O_CREAT|os.O_RDWR,0o600);os.write(f,f'0x{x:08x}'.encode());p.files.append(f)
    p.start();p.arm();time.sleep(.01);t=time.monotonic_ns();time.sleep(.01);os.pwrite(p.files[0],b'0x000002e0',0);time.sleep(.36);os.pwrite(p.files[0],b'0x000002a0',0);time.sleep(.15)
    s=p.report(t)
    assert s['SS']['full'] and s['SS']['states']==[5,7]
    os.pwrite(p.files[0],b'0x00001203',0);time.sleep(.03);p.done.set();p.thread.join();assert p.link
    print('PASS PORTSC polling and sticky connect')
