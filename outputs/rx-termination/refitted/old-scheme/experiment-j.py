"""J: one stationary attachment, paired randomized gaps, fixed 50 ms gate."""
from pathlib import Path
import os,time,signal,fcntl,sys
usb=Path('/sys/bus/usb')
dev=usb/'devices'
port=dev/'usb1/1-0:1.0/usb1-port1'
quirk=port/'quirks'
defaults=[dev/f'usb{i}/interface_authorized_default' for i in (1,2)]
def rd(p):
    try:return p.read_text().strip()
    except OSError:return ''
def put(p,v):
    p.write_text(str(v)+'\n')
    if rd(p)!=str(v):raise RuntimeError('readback failed on '+p.name)
def target(p):
    return [rd(p/k) for k in ('idVendor','idProduct','bcdDevice')]==['0b95','1790','0200']
def interfaces(p):
    return list(dev.glob(p.name+':*'))
def restore_device(p):
    if not target(p) or rd(p/'serial')!=serial:return
    for i in interfaces(p):
        if rd(i/'authorized')=='0':log('Authorize',i.name);put(i/'authorized',1)
    for i in sorted(interfaces(p)):
        if not (i/'driver').exists() and rd(i/'authorized')=='1':
            try:log('Probe',i.name);(usb/'drivers_probe').write_text(i.name+'\n')
            except OSError as e:print('Reprobe:',e)
def stop(*args):raise KeyboardInterrupt
import ctypes,struct,threading,subprocess,select
def log(*args):
    try:print(f'{time.time():.6f}',*args,flush=True)
    except BrokenPipeError:pass
def regs(p,phase):
    if not target(p) or rd(p/'serial')!=serial:return
    bus=int(rd(p/'busnum'));num=int(rd(p/'devnum'))
    fd=os.open(f'/dev/bus/usb/{bus:03}/{num:03}',os.O_RDWR)
    try:
        if rd(p/'devnum')!=str(num) or not target(p):return
        vals={}
        for a in (0x2414,0x1800,0x2534,0x241c):
            buf=ctypes.c_uint32()
            req=struct.pack('@BBHHHIP',0xc0,0x81,a,0,4,500,ctypes.addressof(buf))
            try:
                n=fcntl.ioctl(fd,0xc0005500|(len(req)<<16),bytearray(req),True)
                vals[f'{a:04x}']=f'{buf.value:08x}' if n==4 else 'short'
            except OSError as e:vals[f'{a:04x}']=f'errno{e.errno}'
        log(phase, 'bus',bus,'dev',num,'speed',rd(p/'speed'),vals)
    finally:os.close(fd)
def observe(p,phase):
    try:regs(p,phase)
    except (OSError,ValueError) as e:log(phase,'read failed',str(e))
seen=threading.Event()
baseline_left={0x2414,0x1800,0x2534,0x241c}
def header(fd):
    # MON_IOCX_GET consumes one whole event, copying only the 48-byte header.
    buf=ctypes.create_string_buffer(48)
    arg=struct.pack('@PPN',ctypes.addressof(buf),0,0)
    fcntl.ioctl(fd,0x40009206 | (len(arg)<<16),bytearray(arg),True)
    return buf.raw
def block(p):
    for i in interfaces(p):
        if rd(i/'authorized')=='1':put(i/'authorized',0)
    if any(rd(i/'authorized')!='0' or (i/'driver').exists() for i in interfaces(p)):
        raise RuntimeError('Initial interface exclusion failed')
def monitor(fds):
    pending={}
    while True:
        for fd in select.select(fds,[],[])[0]:
            try:b=header(fd)
            except BlockingIOError:continue
            tag,event,kind,ep,num,bus,flag,_,sec,usec,status,length,cap=struct.unpack_from('=QcBBBHBBqiiII',b)
            if kind!=2 or ep&15 or bus not in (1,2):continue
            key=(bus,tag)
            if event==b'S' and flag==0:
                bm,r,v,i,l=struct.unpack_from('<BBHHH',b,40)
                if num==1 and not (bm==0x23 and i==1 and r in (1,3)):continue
                if num not in (0,1) and (bus,num) in existing and (bus,num)!=initial:continue
                setup=f'{bm:02x} {r:02x} {v:04x} {i:04x} {l:04x}'
                if num==1 and r==3 and v in (4,28):setup+=' PORT_RESET' if v==4 else ' BH_PORT_RESET'
                pending[key]=(setup,bm,r,v)
            elif key in pending:
                setup,bm,r,v=pending.pop(key)
                if (bus,num)==initial and (bm,r)==(192,129) and event==b'C' and status==0 and length==4:
                    baseline_left.discard(v)
                    if not baseline_left:seen.set()
            else:continue
            print(f'{sec}.{usec:06d} EP0 {bus}:{num} {event.decode()} {setup} status={status} len={length}',flush=True)
def marker():
    while os.read(0,1024):log('LED observation (Enter)')
steps=(1,0)
def transfer(fd,alt):
    if alt not in steps:raise ValueError('alternate setting')
    fcntl.ioctl(fd,0x80085504,struct.pack('=II',1,alt))

def reg(fd,a,value=None):
    if value is not None and (a!=0x241c or value not in (0,1)):
        raise ValueError('Only 0x241c pulse permitted')
    data=ctypes.c_uint32(value or 0)
    req=struct.pack('@BBHHHIP',192 if value is None else 64,129,a,0,4,900,ctypes.addressof(data))
    if fcntl.ioctl(fd,0xc0005500|(len(req)<<16),bytearray(req),True)!=4:
        raise RuntimeError('Short register transfer')
    return data.value

clock=time.monotonic_ns
class Ports:
    def __init__(self,root):
        self.root=root
        self.ready=threading.Event()
        self.done=threading.Event()
        self.thread=threading.Thread(target=self.run,daemon=True)
        self.until=0
        self.linked=False
        self.ss=self.hs=None
        self.edge_start=0
        self.rows=[]
        self.edges=[]
        self.error=None
        self.hi=self.lo=None
    def run(self):
        try:
            with open(self.root/'port05/portsc','rb',buffering=0) as ss,open(self.root/'port01/portsc','rb',buffering=0) as hs:
                last=[None,None];i=0
                while not self.done.is_set():
                    fast=clock()<self.until
                    for k,f in enumerate((ss,hs)):
                        if k and fast and i%8:continue
                        t=clock()
                        data=os.pread(f.fileno(),512,0)
                        u=clock()
                        raw=int(data.split()[0],16)
                        if raw==0xffffffff or raw==0:raise RuntimeError('invalid PORTSC')
                        if k==0:
                            self.ss=raw
                            if raw&1:self.linked=True
                        else:self.hs=raw
                        if fast:self.rows.append((k,t,u,raw))
                        if raw!=last[k]:
                            self.edges.append((k,t,u,raw))
                            last[k]=raw
                    i+=1
                    if i==4:self.ready.set()
                    if not fast:time.sleep(.0005)
        except Exception as e:
            self.error=str(e);self.ready.set()
    def check(self):
        if self.error or not self.thread.is_alive():raise RuntimeError('PORTSC failed '+str(self.error))
    def start(self):
        self.thread.start()
        if not self.ready.wait(2):raise RuntimeError('PORTSC timeout')
        self.check()
        log('PORTSC initial SS/HS',*[hex(r[3]) for r in self.edges[:2]])
    def burst(self):
        self.rows=[];self.hi=self.lo=None
        self.until=clock()+1100000000
        time.sleep(.012)
        self.check()
        if len(self.rows)<3:raise RuntimeError('Insufficient PORTSC samples')
    def finish(self):
        self.done.set();self.thread.join(2)
        if self.error or self.thread.is_alive():log('PORTSC INCOMPLETE',self.error)
        self.report()
    def report(self):
        origin=self.hi or self.edges[0][1] if self.edges else 0
        end=len(self.edges)
        for k,t,u,x in self.edges[self.edge_start:end]:
            log('PORT_CHANGE','HS' if k else 'SS','relative_us',(t-origin)//1000,hex(x),'PLS',(x>>5)&15,'CCS',x&1,'read_ns',u-t)
        self.edge_start=end
        if self.hi is None:return True
        complete=True
        log('PORTSC clock anchor ns',self.lo,self.hi)
        for k,name in enumerate(('SS','HS')):
            rows=[(t,u,x) for j,t,u,x in self.rows if j==k]
            if not rows or rows[0][0]>self.lo or rows[-1][1]<self.hi+500000000:
                log(name,'INCOMPLETE pulse coverage');complete=False;continue
            for label,a,b in [('low',self.lo,self.hi),('retry',self.hi,self.hi+500000000)]:
                part=[(t,u,x) for t,u,x in rows if t<=b and u>=a]
                if not part:log(name,label,'NO SAMPLES');complete=False;continue
                gaps=[v-t for (t,_,_ ),(_,v,_) in zip(part,part[1:])]
                states=sorted({(x>>5)&15 for _,_,x in part})
                if name=='SS':
                    log('SS_CHECK',label,'RxDetect only' if states==[5] else 'Observed outside RxDetect', 'largest sample interval us',max([b-a for (a,_,_),(b,_,_) in zip(part,part[1:])] or [0])/1000)
                log('PORT_SUMMARY',name,label,'samples',len(part),'PLS',states,'max_gap_bound_us',max(gaps+[part[0][1]-a,b-part[-1][0]])/1000)
        self.hi=self.lo=None
        return complete
ports=None
import random
HOLDS=(50,)
def plan(seed):
    rng=random.Random(seed)
    yield 'initial',0
    order=[False,True]*6
    rng.shuffle(order)
    for rev in order:
        pair=[('short',rng.randint(2030,2110)),('long',rng.randint(3400,3950))]
        yield from (reversed(pair) if rev else pair)

def check_recovery(fd,guard,addr,elapsed,err):
    if err.errno!=110 or not 85000<=elapsed<=94000 or addr not in (0x2414,0x2534):
        raise err
    log('TIMEOUT_US',elapsed,hex(addr),'checking original handle')
    for _ in range(2):
        time.sleep(.1)
        guard()
        if ports.linked or ports.ss is None or (ports.ss>>5)&15!=5 or (dev/'2-1').exists():
            raise RuntimeError('SS activity after timeout')
        if (ports.hs is None or not ports.hs&1 or (ports.hs>>5)&15 or (ports.hs>>10)&15!=3):
            raise RuntimeError('High speed host port changed')
        words=[reg(fd,k) for k in (0x1800,0x2414,0x2534,0x241c,0x2410,0x260c,0x2610)]
        if words!=[0x02000003,0x100,0x3fff0101,1,0x223,0x7f007f,0x300]:
            raise RuntimeError('Register baseline lost after timeout')
    guard()
    log('RECOVERED original handle; ASIX window incomplete')

def pulse(fd,guard,hold=50,initial_trial=False):
    if hold not in HOLDS:raise ValueError('Unscheduled hold')
    def sweep():
        return [reg(fd,a) for a in (0x2534,0x241c,0x2410,0x260c,0x2610)]
    guard()
    baseline=sweep()
    speed=reg(fd,0x1800)
    counter=reg(fd,0x2414)
    log('pre-pulse',*[hex(x) for x in baseline],hex(speed),hex(counter))
    if counter not in ((0x100,0x200) if initial_trial else (0x100,)) or baseline!=[0x3fff0101,1,0x223,0x7f007f,0x300] or speed!=0x02000003 or reg(fd,0x2534)!=baseline[0]:
        raise RuntimeError('Unexpected baseline, no pulse')
    guard()
    samples=[]
    extra=(0x2410,0x2418,0x260c,0x2610,0x3e00,0x3e08,0x3e10,0x3e14,0x3e50,0x3e30)
    log('extra baseline',*[hex(reg(fd,a)) for a in extra])
    if ports:ports.burst()
    guard()
    falling=None
    mask=signal.pthread_sigmask(signal.SIG_BLOCK,{signal.SIGINT,signal.SIGTERM,signal.SIGHUP})
    try:
        try:
            if ports and (ports.linked or (ports.ss>>5)&15!=5):
                raise RuntimeError('Receiver state changed')
            falling=clock()
            reg(fd,0x241c,0)
            lo=clock()
            if ports:ports.lo=lo
            # Match the low-phase read workload for all six conditions.
            low=reg(fd,0x241c)
            samples.append(((clock()-lo)//1000,'low',hex(low)))
            if low!=0:raise RuntimeError('Gate did not clear')
            for addr in (0x3e08,0x3e30,0x3e10,0x3e50):
                val=reg(fd,addr)
                samples.append(((clock()-lo)//1000,'low-extra',hex(addr),hex(val)))
            deadline=lo+hold*1000000-min(450000,lo-falling)
            remaining=deadline-clock()
            if remaining>0:time.sleep(remaining/1e9)
        finally:
            # Always restore on the original open handle, never on a replacement.
            if falling is not None:
                rising=clock()
                reg(fd,0x241c,1)
                hi=clock()
                if ports:ports.hi=hi
    finally:
        signal.pthread_sigmask(signal.SIG_SETMASK,mask)
    try:
        i=0
        while time.monotonic_ns()-hi<500000000:
            if ports and ports.linked:raise RuntimeError('SS connect observed, no further retries')
            a=(0x2414,0x2534,0x2534,0x2414,0x2534,0x2534,0x2414,0x2534,
               (0x1800,0x241c,*extra)[(i//9)%(2+len(extra))])[i%9]
            if clock()-hi>=115000000:
                later=(0x2534,0x2414,0x1800,0x241c,*extra)
                a=later[i%len(later)]
            start=clock()
            try:x=reg(fd,a)
            except OSError as err:
                elapsed=(start-hi)//1000
                check_recovery(fd,guard,a,elapsed,err)
                return 'partial'
            samples.append(((clock()-hi)//1000,hex(a),hex(x),'start_us',(start-hi)//1000))
            if (a==0x1800 and (x&7) in (4,5)) or (a==0x2534 and (x&63)==13):
                raise RuntimeError('Possible SS, ending register sampling')
            i+=1
        guard()
        endstate=[reg(fd,a) for a in (0x2414,0x1800,0x2534,0x241c,*extra)]
        log('post-pulse',*map(hex,endstate))
        if endstate[:4]!=[0x100,0x02000003,0x3fff0101,1]:raise RuntimeError('Changed final state')
    finally:
        if ports and clock()-hi>=500000000:ports.until=0
        log('GATE_NS',falling,lo,rising,hi)
        log('Pulse hold ms',(hi-lo)/1e6,'samples',len(samples))
        previous=None;times=[]
        for row in samples:
            log('TRACE_us',*row)
            if row[1]=='0x2414':
                times.append(row[0])
                if previous!=row[2]:log('COUNTER_us',row[0],row[2]);previous=row[2]
        if times:log('Counter samples',len(times),'max completion gap us',max([b-a for a,b in zip(times,times[1:])] or [0]))

def classify(rows,lo,hi):
    ss=[(t,x) for k,t,u,x in rows if k==0 and lo<=t<=hi+500000000]
    times=[t for t,x in ss if t>=hi and (x>>5)&15==7]
    low=any((x>>5)&15==7 for t,x in ss if t<hi)
    entry=round((times[0]-hi)/1e6,3) if times else None
    duration=round((times[-1]-times[0])/1e6,3) if times else None
    return low,entry,duration

def series(fd,guard):
    seed=int.from_bytes(os.urandom(8),'little')
    log('SEED',seed)
    last=None
    summary={h:[] for h in ('initial','short','long')}
    recovered=0
    try:
        for trial,(group,pause) in enumerate(plan(seed),1):
            hold=50
            guard()
            if last is not None:
                deadline=last+pause*1000000
                while clock()<deadline:
                    time.sleep(max(0,min(.1,(deadline-clock())/1e9)))
                    guard()
            guard()
            if ports.linked or ports.ss is None or (ports.ss>>5)&15!=5 or (dev/'2-1').exists():
                raise RuntimeError('SS port no longer idle')
            if rd(dev/'usb2/power/runtime_status')!='active':raise RuntimeError('SS hub suspended')
            log('TRIAL',trial,'of 25',group,'hold_ms',hold,'target_gap_ms',pause if last else None)
            partial=pulse(fd,guard,hold,trial==1)=='partial'
            lo,hi=ports.lo,ports.hi
            gap=round((lo-last)/1e6,3) if last else None
            last=hi
            low,entry,span=classify(ports.rows,lo,hi)
            if not ports.report():raise RuntimeError('Incomplete host coverage')
            valid=group=='initial' or (group=='short' and 2000<=gap<=2300) or (group=='long' and 3400<=gap<=4150)
            if valid:summary[group].append(entry is not None)
            if partial:recovered+=1
            log('RESULT',trial,group,'partial',partial,'valid_gap',valid,'target_ms',hold,'actual_ms',round((hi-lo)/1e6,3),
                'gap_ms',gap,'low_poll',low,'entry_ms',entry,'span_ms',span)
            if ports.linked:return
            if recovered>=3:raise RuntimeError('Three recovered timeouts, stopping')
    finally:
        for h,results in summary.items():
            log('POLLING',h,sum(results),'of',len(results),'valid host windows')

def replay(p,reader):
    if rd(p/'speed')!='480':
        log('Preserving link, skipping replay',rd(p/'speed'));return
    num=rd(p/'devnum')
    ii=sorted(interfaces(p))
    if [i.name for i in ii]!=['1-1:2.0','1-1:2.1']:raise RuntimeError('Unexpected interfaces')
    def guard():
        ports.check()
        if ports.linked or (dev/'2-1').exists():raise RuntimeError('SS port activity, preserve link')
        if not reader.is_alive() or not target(p) or rd(p/'devnum')!=num or rd(p/'serial')!=serial or rd(p/'speed')!='480' or rd(p/'bConfigurationValue')!='2':
            raise RuntimeError('Capture or device changed')
    def sample(label):
        start=time.monotonic()
        for offset in (.05,4.5):
            time.sleep(max(0,start+offset-time.monotonic()))
            guard()
            regs(p,label+' +'+str(offset))
        time.sleep(max(0,start+5-time.monotonic()))
        guard()
    guard()
    fd=os.open('/dev/bus/usb/001/%03d'%int(num),os.O_RDWR)
    try:
        log('STAGE blocked')
        regs(p,'blocked')
        log('STAGE authorize only')
        for i in reversed(ii):put(i/'authorized',1)
        if any((i/'driver').exists() for i in ii):raise RuntimeError('Unexpected early binding')

        log('STAGE claim via usbfs')
        for idx in (0,1):fcntl.ioctl(fd,0x8004550f,struct.pack('=I',idx))
        regs(p,'claimed')
        for k,step in enumerate(steps,1):
            guard()
            log('STEP',k,'SET_INTERFACE 1 alt',step)
            transfer(fd,step)
            sample('step-'+str(k))
        if any((i/'driver').resolve().name!='usbfs' for i in ii) or rd(ii[1]/'bAlternateSetting').strip() not in ('0','00'):
            raise RuntimeError('Unexpected interface state')
        with open('/dev/bus/usb/002/001','rb',buffering=0) as hub:
            if hub.read(12)[8:12]!=bytes.fromhex('6b1d0300'):raise RuntimeError('Unexpected SS hub')
            time.sleep(.3)
            if (dev/'2-1').exists() or rd(dev/'usb2/power/runtime_status')!='active':
                raise RuntimeError('SS peer occupied or suspended')
            series(fd,guard)
            time.sleep(.5)
            guard()
            regs(p,'settled')
    finally:
        os.close(fd)
        log('Released usbfs')

def main():
    global serial,existing,initial,ports
    p=dev/'1-1'
    serial=rd(p/'serial')
    if not (target(p) and serial and rd(p/'speed')=='480' and (port/'peer').resolve().name=='usb2-port1'):
        sys.exit('Expected idle ASIX on original port.')
    if len(interfaces(p))!=2 or any(rd(i/'authorized')!='1' or (i/'driver').resolve().name!='cdc_ncm' for i in interfaces(p)) or any(rd(n/'carrier')=='1' or list(n.glob('upper_*')) for n in p.glob('*/net/*')):
        sys.exit('Unexpected driver or active Ethernet.')
    if rd(quirk)!='00000000' or rd(Path('/sys/module/usbcore/parameters/old_scheme_first'))!='N' or not all(rd(f)=='1' for f in defaults):sys.exit('Unexpected USB policy.')

    controller=(dev/'usb2').resolve().parent
    if controller!=(dev/'usb1').resolve().parent or rd(dev/'usb1/maxchild')!='4' or rd(dev/'usb2/maxchild')!='4':
        sys.exit('Controller mapping changed')
    ports=Ports(Path('/sys/kernel/debug/usb/xhci')/controller.name/'ports')
    oldnum=rd(p/'devnum')
    initial=(1,int(oldnum))
    existing={(int(rd(i/'busnum')),int(rd(i/'devnum'))) for i in dev.iterdir() if rd(i/'devnum').isdigit() and rd(i/'busnum').isdigit()}
    if '--check' in sys.argv:
        regs(p,'preflight')
        with open('/dev/bus/usb/001/%03d'%int(oldnum),'r+b',buffering=0) as handle:
            fd=handle.fileno()
            words=[reg(fd,k) for k in (0x2414,0x1800,0x2534,0x241c,0x2410,0x260c,0x2610)]
            if words[0] not in (0x100,0x200) or words[1:]!=[0x02000003,0x3fff0101,1,0x223,0x7f007f,0x300]:sys.exit('Unexpected baseline')
            log('Preflight passed',*[hex(x) for x in words])
        return
    if os.geteuid()!=0:sys.exit('Requires sudo')
    lock=os.open('/run/asix-old-scheme.lock',os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW,0o600)
    fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    subprocess.run(['/usr/bin/modprobe','usbmon'],check=True)
    fds=[os.open(f'/dev/usbmon{i}',os.O_RDONLY|os.O_NONBLOCK) for i in (1,2)]
    reader=threading.Thread(target=monitor,args=(fds,),daemon=True)
    reader.start()
    regs(p,'baseline')
    if not seen.wait(2) or not reader.is_alive():sys.exit('Incomplete usbmon baseline. No policy changes.')
    log('usbmon verified four register completions')

    signals=(signal.SIGTERM,signal.SIGINT,signal.SIGHUP)
    for s in signals:signal.signal(s,stop)
    hubfd=open('/dev/bus/usb/002/001','rb',buffering=0)
    try:
        if hubfd.read(12)[8:12]!=bytes.fromhex('6b1d0300') or rd(dev/'usb2/power/runtime_status')!='active':
            raise RuntimeError('SS hub failed to wake')
        ports.start()
        ports.check()
        if not target(p) or rd(p/'devnum')!=oldnum or ports.linked or (dev/'2-1').exists():
            sys.exit('Attachment changed, no pulses.')
        block(p)
        log('ARMED J. Automatic run on current attachment. Leave adapter still.')
        try:replay(p,reader)
        except (OSError,RuntimeError) as e:log('Stopped',e)
        for _ in range(60):
            if target(dev/'2-1') and rd(dev/'2-1/speed'):break
            if target(p) and not ports.linked and rd(p/'devnum')==oldnum:break
            time.sleep(.1)
        log('Link outcome HS/SS',rd(p/'speed'),rd(dev/'2-1/speed'))
        if target(dev/'2-1') and rd(dev/'2-1/speed')=='5000':log('CONFIRMED ASIX 5000 Mbps')
    finally:
        for s in signals:signal.signal(s,signal.SIG_IGN)
        if ports.thread.ident is not None:
            try:
                if ports.hi:time.sleep(max(0,(ports.hi+520000000-clock())/1e9))
                ports.finish()
            except Exception as e:log('PORTSC report failed',e)
        hubfd.close()
        log('Restoring ASIX interfaces')
        for n in (dev/'1-1',dev/'2-1'):restore_device(n)
        log('Restored defaults',[rd(f) for f in defaults],'quirks',rd(quirk))
        for delay in (.25,2,5):
            time.sleep(delay)
            for n in (dev/'1-1',dev/'2-1'):
                if target(n) and rd(n/'speed')=='480':
                    log('Drivers',[(rd(i/'authorized'),(i/'driver').resolve().name) for i in interfaces(n)])
                    observe(n,'after bind')
        time.sleep(.2)
        log('Done. usbmon reader alive',reader.is_alive())
if __name__=='__main__':main()
