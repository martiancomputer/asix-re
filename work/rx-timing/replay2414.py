"""Replay the read-only lead-in to the earlier handover, one pulse per cycle."""
import os,signal,sys,time,tempfile,json,fcntl
from pathlib import Path
import termination as old
from termination import has_ss,ss
from retry2414 import trial

def active(t):
    t.ready()
    t.check(not ss.exists() and not t.stop,'companion changed or stop requested')
    t.check(t.attr(Path('/sys/bus/usb/devices/usb2/power/runtime_status'))=='active','hub asleep')

def main():
    if sys.argv[1:]!=['--until-ss']:raise SystemExit('requires --until-ss')
    if has_ss():
        print('Already at SuperSpeed')
        return
    import wake_trial as t
    old.t=t
    os.umask(0o077)
    for sig in (signal.SIGTERM,signal.SIGINT,signal.SIGHUP):
        signal.signal(sig,t.cancel)
    with (t.root/'outputs/efuse-review/.trial.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        t.ready()
        folder=Path(tempfile.mkdtemp(dir=t.root/'outputs/rx-termination',prefix='replay2414-'))
        print(folder.name,flush=True)
        n=0
        while not t.stop and not ss.exists():
            n+=1
            run=folder/f'controls-{n:06d}'
            run.mkdir()
            try:
                for phase in ('lead','repeat'):
                    t.ready()
                    t.check(not ss.exists() and not t.stop,'stop')
                    t.fd=os.open(f'/dev/bus/usb/001/{t.num:03d}',os.O_RDWR)
                    try:
                        t.check(os.pread(t.fd,18,0)[8:14]==bytes.fromhex('950b90170002'),'device changed')
                        with open('/dev/bus/usb/002/001','rb',buffering=0) as hub:
                            t.check(hub.read(12)[8:12]==bytes.fromhex('6b1d0300'),'hub changed')
                            time.sleep(.2)
                            active(t)
                            if phase=='lead':
                                for name in old.groups:
                                    active(t)
                                    old.capture(name,False,False,run)
                                last=json.loads((run/'speed-control-0.json').read_text())['origin_ns']
                            else:
                                second=run/'second'
                                second.mkdir()
                                old.capture('gate',False,False,second)
                                active(t)
                                trial(t,folder,n,replay=True)
                    finally:os.close(t.fd)
                    if phase=='lead':
                        # Target the 4.47063 s gap between the two control origins.
                        deadline=last+4_470_630_445-261_000_000
                        while time.monotonic_ns()<deadline:
                            if t.stop or ss.exists():break
                            time.sleep(min(.04,max(0,(deadline-time.monotonic_ns())/1e9)))
            except (OSError,RuntimeError) as e:
                print('Pulses suspended',e,flush=True)
                for _ in range(100):
                    if t.stop or has_ss():break
                    time.sleep(.05)
                if has_ss() or t.stop:break
                if str(e) not in ('read 2414 errno 110','read 2534 errno 110'):raise
                # The next entire control sequence has to pass before any further pulse.
        for _ in range(60):
            if has_ss() or t.stop:break
            time.sleep(.05)
        result={'cycles':n,'superspeed':has_ss(),'end_ns':time.monotonic_ns(),'cancelled':t.stop}
        (folder/'stop.json').write_text(json.dumps(result))
        print(result,flush=True)
if __name__=='__main__':main()
