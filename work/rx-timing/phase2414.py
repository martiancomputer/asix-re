"""Vary only the wait before a fixed 50ms rearm, keeping the original HS descriptor open."""
import os,signal,sys,time,tempfile,json,fcntl
from pathlib import Path
from termination import has_ss,ss
from retry2414 import trial

def run():
    if sys.argv[1:]!=['--until-ss']:raise SystemExit('explicit --until-ss required')
    if has_ss():
        print('Already connected at SuperSpeed. No USB transactions.')
        return
    import wake_trial as t
    os.umask(0o077)
    for sig in (signal.SIGTERM,signal.SIGINT,signal.SIGHUP):signal.signal(sig,t.cancel)
    with (t.root/'outputs/efuse-review/.trial.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        t.ready()
        t.fd=os.open(f'/dev/bus/usb/001/{t.num:03d}',os.O_RDWR)
        folder=Path(tempfile.mkdtemp(dir=t.root/'outputs/rx-termination',prefix='phase2414-'))
        print(folder.name,flush=True)
        n=0
        pm=Path('/sys/bus/usb/devices/usb2/power/runtime_status')
        log=folder/'phase.jsonl'
        def note(**fields):
            fields.update(n=n,ns=time.monotonic_ns())
            with log.open('a') as f:print(json.dumps(fields),file=f)
        def still_hs():
            return not t.stop and not ss.exists() and t.dev.exists()
        try:
            t.check(os.pread(t.fd,18,0)[8:14]==bytes.fromhex('950b90170002'),'device changed')
            initial=t.baseline()
            while still_hs():
                t.ready()
                delay=((n*37)%121) / 1000
                n+=1
                note(before_open=t.attr(pm),wait_ms=round(delay*1000))
                try:
                    with open('/dev/bus/usb/002/001','rb',buffering=0) as h:
                        t.check(h.read(12)[8:12]==bytes.fromhex('6b1d0300'),'wrong hub')
                        time.sleep(delay)
                        if not still_hs():break
                        t.check(t.attr(pm)=='active','hub asleep')
                        t.check(t.baseline()==initial,'baseline drift')
                        note(hub=t.attr(pm))
                        trial(t,folder,n,replay=True)
                except (RuntimeError,OSError) as exc:
                    note(message=str(exc))
                    for _ in range(100):
                        if has_ss() or t.stop:break
                        time.sleep(.05)
                    if has_ss() or t.stop:break
                    if str(exc) not in ('read 2414 errno 110','read 2534 errno 110'):raise
                    for _ in range(3):
                        t.check(t.baseline()==initial and t.rd(0x2414)==0x100,'unstable after timeout')
                        time.sleep(.15)
                if not still_hs():break
                for _ in range(10):
                    if not still_hs():break
                    time.sleep(.04)
        finally:
            os.close(t.fd)
            for _ in range(60):
                if has_ss() or t.stop or still_hs():break
                time.sleep(.05)
            result={'trials':n,'superspeed':has_ss(),'end_ns':time.monotonic_ns(),'cancelled':t.stop}
            (folder/'stop.json').write_text(json.dumps(result))
            print(result,flush=True)
if __name__=='__main__':run()
