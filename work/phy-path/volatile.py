"""One native ROM restart and one bounded PHY preparation on the same idle device.
No raw cold-controller replay on live hardware. No user-selectable register writes.
"""
import ctypes,fcntl,os,struct,time,signal,threading,sys,json,subprocess
from pathlib import Path
base=Path('/sys/bus/usb/devices')
hs,ss=[base/f'{i}-1' for i in (1,2)]
clock=time.monotonic_ns
origin=clock()
def emit(event,**data):
    print(json.dumps(dict(us=(clock()-origin)//1000,event=event,**data)),flush=True)
def rd(p):
    try:return p.read_text().strip()
    except OSError:return ''
def require(test,why):
    if not test:raise RuntimeError(why)
def target(p):return [rd(p/k) for k in ('idVendor','idProduct','bcdDevice')]==['0b95','1790','0200']
def active(p):
    return target(p) and rd(p/'speed')=='480' and rd(p/'bConfigurationValue')=='2'
def idle():
    require(active(hs) and not ss.exists(),'preserve attachment')
    nets=list(hs.glob('*/net/*'))
    require(len(nets)==1 and rd(nets[0]/'carrier')=='0' and not list(nets[0].glob('upper_*')),'cable or bridge active')
    for group in [('addr','show'),('-4','route','show'),('-6','route','show')]:
        require(not subprocess.check_output(['/usr/bin/ip','-o',*group,'dev',nets[0].name]),'network in use')
class Host:
    def __init__(self):
        self.done=threading.Event();self.ready=threading.Event()
        self.linked=False;self.error=None;self.trace=[];self.anchor=0
        self.thread=threading.Thread(target=self.run,daemon=True)
    def run(self):
        paths=[base/f'usb{i}/{i}-0:1.0/usb{i}-port1/state' for i in (1,2)]
        ctl=(base/'usb2').resolve().parent.name
        regs=[Path('/sys/kernel/debug/usb/xhci')/ctl/f'ports/port{i:02}/portsc' for i in (1,5)]
        handles=[];last=None;previous=None;worst=0;count=0
        try:
            if os.geteuid()==0:
                for p in regs:handles.append(os.open(p,os.O_RDONLY))
            emit('host_mode',source='PORTSC' if handles else 'sysfs')
            while not self.done.is_set():
                now=clock()
                if previous:worst=max(worst,now-previous)
                previous=now;count+=1
                if handles:
                    x=tuple(int(os.pread(f,512,0).split()[0],16) for f in handles)
                    require(all(k not in (0,0xffffffff) for k in x),'PORTSC invalid')
                    if x[1]&1:self.linked=True
                    row=[hex(k) for k in x]
                else:
                    row=[rd(p) for p in paths]
                    require(all(row),'port state unavailable')
                    if row[1]!='not attached':self.linked=True
                if row!=last:
                    self.trace.append([(now-origin)//1000,*row]);last=row
                if count>=3:self.ready.set()
                if not handles or now>self.anchor:time.sleep(.00065)
        except Exception as e:self.error=str(e);self.ready.set()
        finally:
            for f in handles:os.close(f)
            self.stats=(count,worst//1000)
    def guard(self):
        require(not self.error and self.thread.is_alive(),self.error or 'host sampler stopped')
        require(not self.linked and not ss.exists(),'preserve SS path')
    def stop(self):
        self.done.set();self.thread.join(2)
        emit('host_trace',rows=self.trace,stats=self.stats,error=self.error)
prep=((0x3e00,1,0),(0x3e00,0,0x6000000),(0x3e08,1,0),(0x3e50,0x87,0),(0x3e30,7,0))
allowed={0x3e00:0x16411020,0x3e08:0,0x3e50:0x48,0x3e30:0x208}
expected={**allowed,0x3e98:0,0x241c:1,0x2534:0x3fff0101,0x1800:0x02000003,0x2410:0x223,0x3e10:0x01013f0f,0x3e14:1}
keys=(*expected,0x2414,0x260c,0x2610,0x3404,0x3444,0x1030,0x1034,0x180c,0x1c84)
class Device:
    def __init__(self,identity,host):
        self.host=host;self.identity=identity;self.num=rd(hs/'devnum')
        self.guard()
        self.fd=os.open('/dev/bus/usb/001/%03d'%int(self.num),os.O_RDWR)
    def guard(self):
        self.host.guard()
        require(active(hs) and rd(hs/'serial')==self.identity and rd(hs/'devnum')==self.num,'original attachment lost')
    def close(self):os.close(self.fd)
    def _ctrl(self,bm,r,v,i,n,value=0):
        if bm==0x40:
            if r==0x10:require((v,i,n,value)==(0x18e8,15,4,1),'reset outside policy')
            else:require(r==0x81 and i==0 and n==4 and ((v==0x241c and value in (0,1)) or (v in allowed and value==allowed[v])),'write outside policy')
        else:require(bm==0xc0 and r==0x81 and v in keys and i==0 and n==4,'read outside policy')
        buf=ctypes.c_uint32(value)
        req=struct.pack('@BBHHHIP',bm,r,v,i,n,900,ctypes.addressof(buf))
        require(fcntl.ioctl(self.fd,0xc0185500,bytearray(req),True)==4,'short control transfer')
        return buf.value
    def read(self,k):return self._ctrl(0xc0,0x81,k,0,4)
    def write(self,k,x):self._ctrl(0x40,0x81,k,0,4,x)
    def reset(self):
        self.guard();self._ctrl(0x40,0x10,0x18e8,15,4,1)
def snap(d):
    d.guard()
    return {a:d.read(a) for a in keys}
def record(phase,state):
    emit(phase,words={f'{k:04x}':f'{v:08x}' for k,v in state.items()})
def validate(s):
    require(all(s.get(a)==v for a,v in expected.items()) and s.get(0x2414) in (0x100,0x200),'baseline changed')
def ready(d):
    for a,bit in [(0x3e10,10),(0x3e14,0),(0x3e10,16),(0x3e10,2),(0x3e10,3)]:
        d.guard()
        require(d.read(a)&(1<<bit),'readiness mismatch')
def stage(d):
    state=snap(d);record('preparation_baseline',state);validate(state)
    ready(d)
    rows=[];start=clock();d.host.anchor=start+750000000
    oldmask=signal.pthread_sigmask(signal.SIG_BLOCK,{signal.SIGINT,signal.SIGTERM,signal.SIGHUP})
    try:
        d.guard()
        try:
            d.write(0x241c,0);lo=clock()
            require(d.read(0x241c)==0,'gate low failed')
            for a,mask,setbits in prep:
                d.guard()
                before=d.read(a);value=(before&~mask)|setbits
                require(before==value==allowed[a],'unexpected masked change')
                d.guard();d.write(a,value)
                after=d.read(a)
                rows.append([(clock()-origin)//1000,hex(a),hex(before),hex(after),hex(d.read(0x3e10)),hex(d.read(0x3e14))])
                require(after==value,'readback mismatch')
            ready(d)
            require(d.read(0x3e98)==0,'unexpected pulse state')
            time.sleep(max(0,(lo+50000000-clock())/1e9))
        finally:
            # Only restore the original USB handle. Never open a replacement for writes.
            if not d.host.linked and not ss.exists():
                d.write(0x241c,1)
                high=clock()
    finally:
        signal.pthread_sigmask(signal.SIG_SETMASK,oldmask)
        emit('preparation',rows=rows)
    d.guard()
    emit('rising',edge_us=(high-origin)//1000,hold_ms=(high-lo)/1e6)
    samples=[];i=0
    try:
        while clock()-high<500000000:
            if d.host.linked:break
            a=(0x2414,0x2534,0x2534,0x2414,0x2534,keys[(i//6)%len(keys)])[i%6] if clock()-high<115000000 else keys[i%len(keys)]
            x=d.read(a);samples.append([(clock()-high)//1000,hex(a),hex(x)])
            if (a==0x1800 and (x&7) in (4,5)) or (a==0x2534 and (x&63)==13):break
            i+=1
    finally:emit('samples',rows=samples)
def settle(host,old):
    end=clock()+15000000000
    while clock()<end:
        if target(ss) and rd(ss/'speed'):
            emit('SS',speed=rd(ss/'speed'));return False
        if not host.linked and active(hs) and rd(hs/'devnum')!=old:
            time.sleep(1.25);host.guard();return True
        time.sleep(.03)
    return False
def main():
    if target(ss):emit('preserved',speed=rd(ss/'speed'));return
    idle();ident=rd(hs/'serial');require(ident,'missing device identity')
    require((base/'usb1/1-0:1.0/usb1-port1/peer').resolve().name=='usb2-port1','port mapping')
    require((base/'usb1').resolve().parent==(base/'usb2').resolve().parent and rd(base/'usb1/maxchild')=='4','mapping changed')
    with open('/dev/bus/usb/002/001','rb',buffering=0) as hub:
        require(hub.read(12)[8:12]==bytes.fromhex('6b1d0300'),'unexpected hub')
        h=Host();h.thread.start()
        try:
            require(h.ready.wait(2),'host timeout')
            d=Device(ident,h)
            try:
                s=snap(d);record('before',s);validate(s)
                if sys.argv[1:]!=['--run']:return
                idle();h.guard()
                emit('native_reset');h.anchor=clock()+1500000000
                try:d.reset();emit('reset_ack')
                except OSError as e:emit('reset_transport',errno=e.errno)
            finally:d.close()
            if not settle(h,d.num):return
            idle()
            d=Device(ident,h)
            try:
                state=snap(d);record('after_native',state);validate(state)
                idle();stage(d)
            finally:d.close()
        finally:
            time.sleep(1.2);h.stop()
            emit('final',hs=rd(hs/'speed') if target(hs) else '',ss=rd(ss/'speed') if target(ss) else '')
if __name__=='__main__':main()
