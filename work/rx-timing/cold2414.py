"""Monitor the next physical attachment of the same unit. No USB OUT on this path."""
import json,time,subprocess,os,sys
from pathlib import Path
from termination import has_ss,ss
old=ss.parent/'1-1'
def attr(p,k):
    try:return (p/k).read_text().strip()
    except OSError:return ''
def main():
    os.umask(0o077)
    identity=attr(old,'serial')
    if has_ss():return
    if not identity:raise SystemExit('expected original unit')
    original=attr(old,'devnum')
    parent=Path(__file__).resolve().parents[2]/'outputs/rx-termination'
    out=parent/f'cold-{time.monotonic_ns()}.jsonl'
    def record(**data):
        data['time_ns']=time.monotonic_ns()
        with out.open('a') as f:print(json.dumps(data),file=f)
        print(data,flush=True)
    record(watching=True)
    disconnect=None
    while True:
        if has_ss():
            record(superspeed=True)
            return
        num=attr(old,'devnum')
        if not num and disconnect is None:
            disconnect=time.monotonic_ns()
            record(disconnected=True)
        if num and num!=original and attr(old,'bConfigurationValue')=='2':
            if attr(old,'serial')!=identity or attr(old,'idVendor')!='0b95' or attr(old,'idProduct')!='1790':raise SystemExit('other device')
            break
        time.sleep(.01)
    age=int(attr(old,'power/connected_duration'))
    start=time.monotonic_ns()-age*1000000
    record(speed=attr(old,'speed'),age_ms=age)
    if has_ss():return
    import wake_trial as t
    import fcntl
    with (t.root/'outputs/efuse-review/.trial.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        for _ in range(60):
            if has_ss():return
            try:
                t.ready()
                fd=os.open(f'/dev/bus/usb/001/{t.num:03d}',os.O_RDWR)
                break
            except (OSError,RuntimeError):
                time.sleep(.05)
        else:raise SystemExit('new attachment inaccessible')
        t.fd=fd
        try:
            t.check(os.pread(fd,18,0)[8:14]==bytes.fromhex('950b90170002'),'device changed')
            for delta in (0,.2,1,3):
                time.sleep(delta)
                if has_ss():return
                t.ready()
                record(values={f'{k:04x}':f'{t.rd(k):08x}' for k in (0x2414,0x2534,0x241c,0x1800,0x3e30,0x3e50)})
            u=int(subprocess.check_output(['udevadm','info','--query=property','--property=USEC_INITIALIZED','--value','--path='+str(old)]))
            record(estimated_allocation_to_udev_ms=round((u*1000-start)/1e6,3),verified=t.baseline()['241c'])
        finally:os.close(fd)
if __name__=='__main__':main()
