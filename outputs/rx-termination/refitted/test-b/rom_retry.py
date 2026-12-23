"""Time-bounded warm-ROM recovery. Gate only. Exit on first disconnect or speed change."""
from boot_check import *
def run():
    d=device()
    idle(d)
    identity=rd(path(d)/'serial')
    check(identity and marker(d)=='R4 default' and version(d)==['errno 32']*4 and state(d)['config']=='2','not idle ROM')
    def reg(a):return int.from_bytes(read(d,129,a,0,4),'little')
    def gate(v):
        check(v in (0,1),'gate only')
        check(d.ctrl_transfer(64,129,0x241c,0,v.to_bytes(4,'little'),timeout=900)==4,'short write')
    def sweep():return [reg(a) for a in (0x2534,0x241c,0x2410,0x260c,0x2610)]
    baseline=[0x3fff0101,1,0x223,0x7f007f,0x300]
    emit('before',snapshot=snap(d))
    try:
        for j in range(12):
            idle(d)
            check(not (root/'2-1').exists() and rd(root/'usb2/power/runtime_status')=='active','host change')
            check(sweep()==baseline and reg(0x1800)&7==3,'state changed')
            reg(0x2534)
            try:
                gate(0);t=time.monotonic_ns()
                check(all(sweep()[1]==0 for _ in range(3)),'not cleared')
                time.sleep(max(0,.050-(time.monotonic_ns()-t)/1e9))
            finally:gate(1)
            t0=time.monotonic_ns()
            changes=[];last=None
            while (time.monotonic_ns()-t0)<115000000:
                x=reg(0x2534)&63
                if last!=x:changes.append([round((time.monotonic_ns()-t0)/1e6,3),x]);last=x
            time.sleep(.36+j*.011)
            emit('attempt',n=j+1,hold_ms=(t0-t)/1e6,changes=changes,counter=reg(0x2414),speed=state(d)['speed'])
    except (usb.core.USBError,RuntimeError,OSError) as e:emit('stopped',reason=str(e))
    finally:usb.util.dispose_resources(d)
    for _ in range(60):
        time.sleep(.1)
        n=device()
        if n and rd(path(n)/'bConfigurationValue') and rd(path(n)/'serial')==identity:
            time.sleep(.6);emit('final',state=state(n));break
    else:emit('no device')
if __name__=='__main__':
    check(sys.argv[2:]==['--rom-gate'],'explicit')
    with (work/'outputs/asix-108/.auto-d16.lock').open('a') as lock,open('/dev/bus/usb/002/001','rb',buffering=0) as hub,(base/f'gate-{time.monotonic_ns()}.jsonl').open('x') as f:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        check(hub.read(12)[8:12]==bytes.fromhex('6b1d0300'),'hub')
        def emit(event,**fields):
            print(json.dumps(dict(event=event,**fields)),file=f,flush=True)
            print(event,fields.get('n',''),fields.get('state',fields.get('reason',fields.get('counter',''))),flush=True)
        print(f.name,flush=True);time.sleep(.3);run()
