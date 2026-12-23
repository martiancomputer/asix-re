"""Old enumeration preference, two alternate settings, one gated ROM retry."""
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

def pulse(fd,guard):
    def sweep():
        return [reg(fd,a) for a in (0x2534,0x241c,0x2410,0x260c,0x2610)]
    guard()
    baseline=sweep()
    speed=reg(fd,0x1800)
    counter=reg(fd,0x2414)
    log('pre-pulse',*[hex(x) for x in baseline],hex(speed),hex(counter))
    if baseline!=[0x3fff0101,1,0x223,0x7f007f,0x300] or speed!=0x02000003 or reg(fd,0x2534)!=baseline[0]:
        raise RuntimeError('Unexpected baseline, no pulse')
    guard()
    samples=[]
    mask=signal.pthread_sigmask(signal.SIG_BLOCK,{signal.SIGINT,signal.SIGTERM,signal.SIGHUP})
    try:
        try:
            reg(fd,0x241c,0)
            lo=time.monotonic_ns()
            for _ in range(3):
                state=sweep()
                samples.append(((time.monotonic_ns()-lo)//1000,'low',*map(hex,state)))
                if state[1]!=0:raise RuntimeError('Gate did not clear')
            time.sleep(max(0,(lo+50000000-time.monotonic_ns())/1e9))
        finally:
            # Always restore on the original open handle, never on a replacement.
            reg(fd,0x241c,1)
            hi=time.monotonic_ns()
    finally:
        signal.pthread_sigmask(signal.SIG_SETMASK,mask)
    try:
        i=0
        while time.monotonic_ns()-hi<115000000:
            a=0x2534 if i%8!=7 else (0x2414,0x1800,0x241c)[(i//8)%3]
            x=reg(fd,a)
            samples.append(((time.monotonic_ns()-hi)//1000,hex(a),hex(x)))
            if (a==0x1800 and (x&7) in (4,5)) or (a==0x2534 and (x&63)==13):
                log('Possible SS, ending register sampling')
                return
            i+=1
        guard()
        log('post-pulse',*[hex(reg(fd,a)) for a in (0x2414,0x1800,0x2534,0x241c)])
    finally:
        log('Pulse hold ms',(hi-lo)/1e6,'samples',len(samples))
        for row in samples:log('TRACE_us',*row)

def replay(p,reader):
    if rd(p/'speed')!='480':
        log('Preserving link, skipping replay',rd(p/'speed'));return
    num=rd(p/'devnum')
    ii=sorted(interfaces(p))
    if [i.name for i in ii]!=['1-1:2.0','1-1:2.1']:raise RuntimeError('Unexpected interfaces')
    def guard():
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
            log('One volatile pulse 0x241c 0 -> 1')
            pulse(fd,guard)
            time.sleep(.5)
            guard()
            regs(p,'settled')
    finally:
        os.close(fd)
        log('Released usbfs')

def main():
    global serial,existing,initial
    p=dev/'1-1'
    serial=rd(p/'serial')
    if not (target(p) and serial and rd(p/'speed')=='480' and (port/'peer').resolve().name=='usb2-port1'):
        sys.exit('Expected idle ASIX on original port.')
    if len(interfaces(p))!=2 or any(rd(i/'authorized')!='1' or (i/'driver').resolve().name!='cdc_ncm' for i in interfaces(p)) or any(rd(n/'carrier')=='1' or list(n.glob('upper_*')) for n in p.glob('*/net/*')):
        sys.exit('Unexpected driver or active Ethernet.')
    if rd(quirk)!='00000000' or rd(Path('/sys/module/usbcore/parameters/old_scheme_first'))!='N' or not all(rd(f)=='1' for f in defaults):sys.exit('Unexpected USB policy.')

    oldnum=rd(p/'devnum')
    initial=(1,int(oldnum))
    existing={(int(rd(i/'busnum')),int(rd(i/'devnum'))) for i in dev.iterdir() if rd(i/'devnum').isdigit() and rd(i/'busnum').isdigit()}
    if '--check' in sys.argv:
        regs(p,'preflight');return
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
    threading.Thread(target=marker,daemon=True).start()
    signals=(signal.SIGTERM,signal.SIGINT,signal.SIGHUP)
    for s in signals:signal.signal(s,stop)
    changed=[]
    try:
        changed.append(quirk);put(quirk,'00000001')
        for f in defaults:
            changed.append(f);put(f,0)
        if not target(p) or rd(p/'devnum')!=oldnum:raise RuntimeError('Device changed during setup')
        block(p)
        log('ARMED F. Unplug for 10 seconds, reconnect same orientation within 120 seconds. Press Enter when LEDs go out.')
        end=time.monotonic()+120
        while time.monotonic()<end:
            if not reader.is_alive():raise RuntimeError('usbmon reader stopped')
            for n in (dev/'1-1',dev/'2-1'):
                if n==p and rd(n/'devnum')==oldnum:continue
                if not target(n) or rd(n/'serial')!=serial:continue
                ii=interfaces(n)
                if len(ii)<2 or not rd(n/'bConfigurationValue'):continue
                if any((i/'driver').exists() or rd(i/'authorized')!='0' for i in ii):raise RuntimeError('Driver exclusion failed')
                for f in defaults:put(f,1);changed.remove(f)
                try:replay(n,reader)
                except (OSError,RuntimeError) as e:log('Stopped',e)
                for _ in range(60):
                    if target(dev/'2-1') or target(n):break
                    time.sleep(.1)
                log('Link outcome HS/SS',rd(p/'speed'),rd(dev/'2-1/speed'))
                return
            time.sleep(.01)
        log('Timeout')
    finally:
        for s in signals:signal.signal(s,signal.SIG_IGN)
        for f in changed:
            try:put(f,'00000000' if f==quirk else 1)
            except Exception as e:log('RESTORE ERROR',e)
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
