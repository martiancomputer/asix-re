import os, sys, time, signal, json, fcntl, ctypes as C, statistics as st
from pathlib import Path
root=Path(__file__).resolve().parents[2]
dest=root/'outputs/rx-timing'
lib=C.CDLL(str(Path(__file__).with_name('fast.so')))
class Sample(C.Structure):
    _fields_=[('start',C.c_int64),('end',C.c_int64),('value',C.c_uint32),('rc',C.c_int)]
lib.read_reg.argtypes=[C.c_int]*3+[C.POINTER(C.c_uint32)]
lib.gate.argtypes=[C.c_int,C.c_uint32]
lib.capture.argtypes=[C.c_int,C.POINTER(Sample),C.c_int,C.c_int]
dev=Path('/sys/bus/usb/devices/1-1')
peer=(Path('/sys/bus/usb/devices/usb1/1-0:1.0/usb1-port1')/'peer').resolve(strict=True)
def attr(p):return p.read_text().strip()
num=int(attr(dev/'devnum'))
def check(ok,msg):
    if not ok:raise RuntimeError(msg)
def ready():
    check((attr(dev/'idVendor'),attr(dev/'idProduct'),int(attr(dev/'devnum')),attr(dev/'speed'),attr(dev/'bConfigurationValue'))==('0b95','1790',num,'480','2'),'identity/config/speed changed')
    check(peer.name=='usb2-port1' and attr(peer/'disable')=='0' and attr(peer/'state')=='not attached','companion changed')
    check([attr(p) for p in dev.glob('*/net/*/carrier')]==['0'],'Ethernet in use')
def rd(reg,bank=0):
    v=C.c_uint32()
    rc=lib.read_reg(fd,bank,reg,C.byref(v))
    check(rc==0,f'read {reg:x} errno {-rc}')
    return v.value
cal={0x304:0xc44400,0x910:0x8d3f0e20,0x914:0x8f3f0e20,0xb00:0x44009f00,0xb1c:0x7245e100,0x9dc:0x80}
def snapshot():
    return {f'{k:04x}':f'{rd(k,1):08x}' for k in cal}|{f'{k:04x}':f'{rd(k):08x}' for k in (0x1800,0x241c,0x2534,0x3e10,0x3e14)}
def baseline():
    ready();s=snapshot()
    check(all(s[f'{k:04x}']==f'{v:08x}' for k,v in cal.items()),'unexpected calibration')
    check(s['241c']=='00000001' and s['2534']=='3fff0101' and s['1800']=='02000003','unexpected start')
    return s
stop=False
def cancel(*_):
    global stop
    stop=True
def trial(number,active):
    buf=(Sample*16384)()
    s=baseline()
    low=None
    n=0
    held=False
    p=dest/f"{'run' if active else 'control'}-{time.time_ns()}.json"
    try:
        if active:
            held=True
            check(lib.gate(fd,0)==0,'clear failed')
            low=time.monotonic_ns()
            check(rd(0x241c)==0 and rd(0x2534)&63==1,'low state mismatch')
            time.sleep(max(0,(low+50000000-time.monotonic_ns())/1e9))
        n=lib.capture(fd,buf,len(buf),int(active))
        if n>0:held=False
        check(n>1,'capture error')
    finally:
        if held and rd(0x241c)==0:check(lib.gate(fd,1)==0,'gate restore failed')
    data=[[x.start,x.end,x.value,x.rc] for x in buf[1:n]]
    log=dict(window_ns=buf[0].end,number=number,baseline=s,low_ns=buf[0].end-low if low else None,write_ns=buf[0].end-buf[0].start if active else None,samples=data)
    try:
        check(not data[-1][3],'read error during capture')
        check(rd(0x241c)==1,'gate not restored')
        log['post100']=snapshot()
        time.sleep(.4)
        log['final']=baseline()
    finally:
        p.write_text(json.dumps(log)+'\n')
    changes=[];last=None
    for a,b,v,rc in data:
        if last!=(v&63):changes.append((round(b/1e6,3),v&63));last=v&63
    print(p.name,len(data),'median us',round(st.median([(b-a)/1000 for a,b,v,rc in data]),1),'5s',sum(x==5 for _,x in changes),changes[:20],flush=True)
    if any(v&63 not in (1,5,6) for _,_,v,_ in data):raise SystemExit('additional state observed')
if __name__=='__main__':
    os.umask(0o077)
    for sig in (signal.SIGTERM,signal.SIGINT,signal.SIGHUP):signal.signal(sig,cancel)
    trials=int(sys.argv[1]);check(0<=trials<=16,'limit')
    with (root/'outputs/efuse-review/.trial.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        ready()
        fd=os.open(f'/dev/bus/usb/001/{num:03d}',os.O_RDWR)
        try:
            check(os.pread(fd,18,0)[8:14]==bytes.fromhex('950b90170002'),'device changed')
            trial(0,False)
            for i in range(trials):
                if stop:break
                trial(i+1,True)
                time.sleep(.25)
            print('verified',baseline())
        finally:os.close(fd)
