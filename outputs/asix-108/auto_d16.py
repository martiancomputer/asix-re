"""Run with uv run --with pyusb python auto_d16.py. No SPI writes."""
import os,time,json,hashlib,fcntl,sys,signal
from pathlib import Path
import usb.core,usb.util
from decode_d16 import decode
root=Path(__file__).resolve().parent
sysusb=Path('/sys/bus/usb/devices')
os.umask(0o077)
def check(ok,msg):
    if not ok: raise RuntimeError(msg)
def event(action,**kw):
    row=dict(t=round(time.monotonic()-start,3),action=action,**kw)
    print(json.dumps(row),flush=True)
    print(json.dumps(row),file=log,flush=True)
def device():
    ds=list(usb.core.find(find_all=True,idVendor=0xb95,idProduct=0x1790))
    if not ds:return None
    check(len(ds)==1,'ambiguous ASIX')
    d=ds[0]
    check(d.port_numbers==(1,) and d.bus in (1,2) and d.bcdDevice==512,'unexpected target')
    return d
def path(d):return sysusb/f'{d.bus}-1'
def key(d):return (d.bus,d.address)
def speed(d):return int((path(d)/'speed').read_text())
def cfg(d):return d.get_active_configuration().bConfigurationValue
def idle(d):
    check(speed(d)==480,'speed changed')
    check(int((path(d)/'devnum').read_text())==d.address,'address changed')
    for c in path(d).glob('*/net/*/carrier'):
        check(c.read_text().strip()=='0','Ethernet active')
def sample(d,stage):
    v=speed(d)
    event(stage,addr=key(d),speed=v,cfg=cfg(d))
    if v>=5000: event('SuperSpeed');return None
    b=bytes(d.ctrl_transfer(128,6,772,1033,255,timeout=1200))
    check(len(b)==36 and b[2:8:2] in (b'D16',b'S16'),'missing D16')
    check(b[9]==1 and b[11]==0x86,'unexpected mask/site')
    event('snapshot',trace=decode(b))
    if b[2]==83: event('speed code 4/5 observed');return None
    return b
def configure(d,n):
    if cfg(d)==n:return
    idle(d)
    if d.is_kernel_driver_active(0):d.detach_kernel_driver(0)
    d.set_configuration(n)
    time.sleep(2)
    check(cfg(d)==n,'configuration failed')
def reconnect(d,rom):
    idle(d)
    old=key(d)
    args=(159,0x5a5a,0xa5a5,b'') if rom else (16,0x18e8,15,b'\x01\0\0\0')
    event('enter ROM' if rom else 'restart firmware',addr=old)
    try:check(d.ctrl_transfer(64,*args,timeout=5000)==len(args[-1]),'short request')
    except usb.core.USBError as e:
        if e.errno not in (5,19,108):raise
    usb.util.dispose_resources(d)
    end=time.monotonic()+18
    last=old
    while time.monotonic()<end:
        time.sleep(.1)
        try:n=device()
        except usb.core.USBError:continue
        k=key(n) if n else None
        if k!=last:event('bus change',addr=k);last=k
        if k and k!=old:
            time.sleep(2)
            n=device()
            if n and key(n)==k:return n
    raise RuntimeError('re-enumeration timeout')
def run():
    im=(root/'diag108-d16.bin').read_bytes()
    check(hashlib.sha256(im).hexdigest()=='a1d0d0d896f0ab86d8216fe3a6445775d0ed5eccf001c8107b4e463326f137ef','image mismatch')
    d=device()
    check(d,'adapter absent')
    orig=cfg(d)
    check(orig in (1,2),'unexpected config')
    baseline=sample(d,'baseline')
    if not baseline:return
    idle(d)
    if '--bus-reset' in sys.argv:
        event('USB bus reset')
        d.reset()
        time.sleep(2)
        d=device()
        check(d,'lost adapter after USB reset')
        data=sample(d,'bus reset result')
        if not data:return
        event('bus reset comparison',changed=[i for i in range(36) if baseline[i]!=data[i]])
    seen={baseline}
    for f in root.glob('d16-*.log'):
        lines=f.read_text().splitlines()
        if not any(' detached' in x for x in lines):continue
        for line in reversed(lines):
            if 'descriptor=' in line and 'cfg=2 ' in line:
                raw=bytes.fromhex(line.split('descriptor=')[-1])
                if len(raw)==36 and raw[2:8:2]==b'D16':seen.add(raw)
                break
    for attempt in range(3):
        if stopping: event('cancelled');return
        try:
            configure(d,1)
            if stopping: event('cancelled');return
            idle(d)
            version=bytes(d.ctrl_transfer(192,42,i,1,1)[0] for i in (253,254,255,252))
            check(version.hex()=='01000884','unexpected runtime')
            # Defer ordinary cancellation until runtime is back and config restored.
            rom=reconnect(d,True)
            try:
                check(bytes(rom.ctrl_transfer(192,33,0,0,256))==im[:256],'SPI header mismatch')
            finally:
                d=reconnect(rom,False)
            if speed(d)>=5000:event('SuperSpeed',addr=key(d),speed=speed(d));return
            configure(d,orig)
            data=sample(d,'firmware reboot')
            if not data:return
            time.sleep(1)
            check(data==sample(d,'settled'),'trace changed during settling')
            event('comparison',changed=[i for i in range(36) if baseline[i]!=data[i]],repeat=data in seen)
            if data in seen:event('stop: duplicate trace');return
            seen.add(data)
        finally:
            n=device()
            if n and speed(n)==480 and cfg(n)!=orig:
                b=bytes(n.ctrl_transfer(128,6,772,1033,255))
                if b[2:8:2] in (b'D16',b'S16'):configure(n,orig)
    event('stop: trial limit')
stopping=False
def request_stop(signum,frame):
    global stopping
    stopping=True
if __name__=='__main__':
    check(sys.argv[1:] in ([],['--bus-reset']),'only --bus-reset is supported')
    for sig in (signal.SIGINT,signal.SIGTERM,signal.SIGHUP):signal.signal(sig,request_stop)
    start=time.monotonic()
    with (root/'.auto-d16.lock').open('a') as lock, (root/f'auto-d16-{time.time_ns()}.jsonl').open('x') as log:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        print(log.name,flush=True)
        try:run()
        except Exception as e:event('stop',error=str(e));raise
