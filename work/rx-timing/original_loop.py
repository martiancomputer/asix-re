"""Repeat the archived control sequence on one open device. Only gate writes."""
from pathlib import Path
import os,sys,signal,fcntl,struct,ctypes,threading,time,json,errno
clock=time.monotonic_ns
base=Path('/sys/bus/usb/devices')
hs,ss=[base/f'{n}-1' for n in (1,2)]
groups={'gate':[0x241c,0x2410,0x260c,0x2610],
        'status':[0x3e10,0x3e14,0x3e08,0x3e00,0x3e50,0x3404],
        'trim':[0x304,0x910,0x914,0xb00,0xb1c,0x9dc],
        'speed':[0x1800,0x180c,0x1030,0x1034,0x3414,0x1c84]}
baseline=dict(zip(groups['trim']+[0x1800,0x241c,0x2534,0x3e10,0x3e14],
 [0xc44400,0x8d3f0e20,0x8f3f0e20,0x44009f00,0x7245e100,0x80,0x02000003,1,0x3fff0101,0x1013f0f,1]))
limits={*sum(groups.values(),[]),0x2534,0x2414}
schedule=[('gate',0),('status',578739157),('trim',1158878983),('speed',1739231896),('gate',6209862341),('gate',6789048204)]
stop=False
def cancel(*_):
    global stop
    stop=True
def check(ok,msg):
    if not ok:raise RuntimeError(msg)
def rd(p):
    try:return p.read_text().strip()
    except OSError:return ''
def target(p):
    return [rd(p/k) for k in ('idVendor','idProduct','bcdDevice')]==['0b95','1790','0200']
def emit(kind,**d):
    line=json.dumps(dict(event=kind,ns=clock(),**d),separators=(',',':'))
    print(line,flush=True)
    if kind in ('armed','result','halt','timeout','preserved','final') and not sys.stdout.isatty():
        print(line,file=sys.stderr,flush=True)
def until(t):
    while t>clock():
        time.sleep(max(0,min(.1,(t-clock())/1e9)))
        if stop:raise InterruptedError('cancelled')
class Ports:
    def __init__(self):
        self.link=False;self.lost=False;self.error=None;self.fast=0
        self.done=threading.Event();self.ready=threading.Event()
        self.thread=threading.Thread(target=self.watch,daemon=True)
        ctl=(base/'usb2').resolve().parent
        check(ctl==(base/'usb1').resolve().parent and rd(base/'usb1/maxchild')=='4' and
              (base/'usb1/1-0:1.0/usb1-port1/peer').resolve().name=='usb2-port1','unexpected companion')
        path=Path('/sys/kernel/debug/usb/xhci')/ctl.name/'ports'
        self.files=[os.open(path/f'port{n:02}/portsc',os.O_RDONLY) for n in (5,1)]
    def watch(self):
        try:
            prev=[None,None]
            while not self.done.is_set():
                fast=clock()<self.fast
                for j,fd in enumerate(self.files):
                    t=clock();raw=int(os.pread(fd,512,0).split()[0],16);u=clock()
                    check(raw not in (0,0xffffffff),'invalid PORTSC')
                    if not j:
                        self.ss=raw
                        if raw&1:self.link=True
                    else:
                        self.hs=raw
                        if not raw&1:self.lost=True
                    if raw!=prev[j]:
                        self.edges.append((j,t,u,raw));prev[j]=raw
                    if fast:self.rows.append((j,t,u,raw))
                self.ready.set()
                if not fast:time.sleep(.0007)
        except Exception as e:self.error=str(e);self.ready.set()
    def start(self):
        self.edges=[];self.rows=[]
        self.thread.start();check(self.ready.wait(2),'PORTSC startup timeout');self.guard()
    def guard(self):
        check(not self.error and self.thread.is_alive(),self.error or 'sampler stopped')
        check(not self.link and not self.lost,'attachment change')
    def arm(self):
        self.rows=[];self.fast=clock()+1200000000
    def report(self,edge):
        self.fast=0
        e=self.edges;self.edges=[]
        stats={}
        for j,n in enumerate(('SS','HS')):
            rows=[(t,u,x) for k,t,u,x in self.rows if k==j]
            if not rows or not edge:continue
            part=[r for r in rows if edge<=r[0]<=edge+500000000]
            if not part:continue
            gaps=[v-t for (t,_,_ ),(_,v,_) in zip(part,part[1:])]
            stats[n]=dict(count=len(part),states=sorted({(x>>5)&15 for _,_,x in part}),
                max_gap_us=max(gaps+[part[0][1]-edge,edge+500000000-part[-1][0]])/1e3,
                full=rows[0][0]<edge and rows[-1][1]>=edge+500000000)
        emit('ports',edge_ns=edge,stats=stats,changes=[['HS' if j else 'SS',t,hex(x),(x>>5)&15,x&1] for j,t,u,x in e])
        return stats
class Replay:
    def __init__(self,host):
        self.host=host;self.num=rd(hs/'devnum');self.serial=rd(hs/'serial')
        self.idle()
        self.fd=os.open('/dev/bus/usb/001/%03d'%int(self.num),os.O_RDWR)
        check(os.pread(self.fd,18,0)[8:14]==bytes.fromhex('950b90170002'),'wrong device')
        self.edge=None;self.samples=[]
    def idle(self):
        if self.host:self.host.guard()
        check(target(hs) and rd(hs/'devnum')==self.num and self.serial and rd(hs/'serial')==self.serial and
              rd(hs/'speed')=='480' and rd(hs/'bConfigurationValue')=='2' and not ss.exists(),'device changed')
        nets=list(hs.glob('*/net/*'))
        check(len(nets)==1 and rd(nets[0]/'carrier')=='0' and not list(nets[0].glob('upper_*')),'Ethernet in use')
        check(rd(base/'usb2/power/runtime_status')=='active','companion asleep')
    def io(self,k,val=None):
        check(k in limits and (val is None or (k==0x241c and val in (0,1))),'forbidden request')
        data=ctypes.c_uint32(val or 0)
        req=struct.pack('@BBHHHIP',192 if val is None else 64,129,k,int(k in groups['trim']),4,500,ctypes.addressof(data))
        check(fcntl.ioctl(self.fd,0xc0005500|(len(req)<<16),bytearray(req),True)==4,'short transfer')
        return data.value
    def verify(self):
        self.idle()
        check(all(self.io(k)==v for k,v in baseline.items()),'baseline mismatch')
    def recover(self):
        for _ in range(2):
            until(clock()+100000000);self.verify()
            check((self.host.ss>>5)&15==5 and self.host.hs&1 and (self.host.hs>>10)&15==3,'port not recovered')
            check([self.io(k) for k in (0x2414,0x2410,0x260c,0x2610)]==[0x100,0x223,0x7f007f,0x300],'recovery state mismatch')
    def step(self,name,active,target_ns):
        self.samples=[];self.edge=None
        keys=groups[name]
        def take(k):
            t=clock();v=self.io(k);u=clock()
            self.samples.append((t,u,k,v))
            if k==0x2534:check(v&63 in (1,5,6),'new device state')
            return v
        if target_ns:until(target_ns-71000000)
        self.verify()
        if active:self.host.arm()
        if target_ns:until(target_ns-57500000)
        for k in [0x2534,*keys,0x2534]:take(k)
        if active:
            self.idle()
            check(not stop and (self.host.ss>>5)&15==5 and (self.host.hs>>10)&15==3,'host not idle')
            check([v for _,_,_,v in self.samples]==[0x3fff0101,1,0x223,0x7f007f,0x300,0x3fff0101],'pre-pulse mismatch')
        if target_ns:
            until(target_ns-(50515517+410000 if active else 52200000))
        if active:
            self.host.guard()
            check((self.host.ss>>5)&15==5,'host no longer idle')
        check(not stop,'cancelled')
        try:
            if active:self.io(0x241c,0)
            low=clock()
            check(take(0x241c)==int(not active),'gate mismatch')
            for _ in range(2):
                check(take(0x2534)&63==1,'unexpected low state')
                for k in keys:take(k)
            until(low+50000000 if active or not target_ns else max(low+50000000,target_ns))
        finally:
            if active and not self.host.link and not self.host.lost:self.io(0x241c,1)
        self.edge=clock()
        i=0;partial=False
        while clock()-self.edge<110000000:
            if self.host:self.host.guard()
            check(not stop,'cancelled')
            for k in (0x2534,keys[i%len(keys)]):
                start=clock()
                try:take(k)
                except OSError as e:
                    delta=(start-self.edge)/1e6
                    if not (active and e.errno==errno.ETIMEDOUT and 85<=delta<=94):raise
                    emit('timeout',start_ms=delta,register=hex(k));self.recover()
                    partial=True;break
            if partial:break
            i+=1
        if not partial:
            if self.host:self.host.guard()
            take(0x2534);check(self.io(0x241c)==1,'gate not restored')
            for k in keys:take(k)
            until(clock()+400000000);self.verify()
        info=dict(name=name,active=active,edge_ns=self.edge,hold_ms=(self.edge-low)/1e6,
                  error_ms=(self.edge-target_ns)/1e6 if target_ns else 0,partial=partial)
        if active:
            until(self.edge+510000000)
            info['states']=[[(u-self.edge)//1000,v&63] for t,u,k,v in self.samples if k==0x2534 and t>=self.edge]
        emit('phase',**info)
        return self.edge
    def cycle(self,number,controls=False):
        anchor=None
        for i,(key,offset) in enumerate(schedule):
            if controls and i==5:return
            if stop:raise InterruptedError('cancelled')
            active=i==5
            try:edge=self.step(key,active,anchor+offset if anchor else None)
            finally:
                if active:emit('reads',attempt=number,rows=self.samples)
            if not i:anchor=edge
        stats=self.host.report(edge)
        check(all(stats.get(n,{}).get('full') for n in ('SS','HS')),'incomplete port trace')
        emit('result',attempt=number,polling=7 in stats['SS']['states'],max_gap_us=stats['SS']['max_gap_us'])
        self.edge=None
def main():
    controls=sys.argv[1:]==['--controls']
    check(controls or sys.argv[1:]==['--run'],'choose --controls or --run')
    if target(ss):emit('preserved',speed=rd(ss/'speed'));return
    for s in (signal.SIGINT,signal.SIGHUP,signal.SIGTERM):signal.signal(s,cancel)
    host=None if controls else Ports()
    if os.geteuid()==0 and os.getenv('SUDO_UID'):
        os.setgroups([]);os.setgid(int(os.environ['SUDO_GID']));os.setuid(int(os.environ['SUDO_UID']))
    root=Path(__file__).resolve().parents[2]
    lock=open(root/'outputs/efuse-review/.trial.lock','a')
    fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    with open('/dev/bus/usb/002/001','rb',buffering=0) as hub:
        check(hub.read(12)[8:12]==bytes.fromhex('6b1d0300'),'hub mismatch')
        if host:host.start()
        d=Replay(host)
        try:
            if controls:d.cycle(0,True);return
            emit('armed',initial_speed=480)
            n=0
            while not stop:
                n+=1;emit('start',attempt=n);d.cycle(n)
        except (RuntimeError,OSError) as e:
            emit('halt',reason=str(e))
        finally:
            os.close(d.fd)
            if host:
                end=clock()+10000000000
                while clock()<end:
                    if target(ss) and rd(ss/'speed')=='5000':break
                    if not host.link and not host.lost and target(hs) and rd(hs/'devnum')==d.num and clock()>end-9000000000:break
                    time.sleep(.05)
                host.done.set();host.thread.join(2)
                host.report(d.edge)
                emit('final',confirmed_5000=target(ss) and rd(ss/'speed')=='5000',hs=rd(hs/'speed'),ss=rd(ss/'speed'))
if __name__=='__main__':main()
