"""Re-run original gate controls on one verified cold-ROM connection."""
import termination as m, wake_trial as t
import os,fcntl,time,signal,json,sys,tempfile,contextlib,threading
from pathlib import Path
m.t=t
def exists():
    return m.ss.exists() or not t.dev.exists() or t.attr(t.dev/'devnum')!=str(t.num)
def monitor():
    while not finish.wait(.002):
        if exists() or t.attr(t.peer/'state')!='not attached':
            t.stop=True;print('link transition',flush=True);return
def batch():
    t.ready()
    check=t.check
    target=t.root/'outputs/rx-termination'
    ref=json.loads((target/'capture-l2iryxbw/gate-retry-0.json').read_text())
    t.fd=os.open('/dev/bus/usb/001/%03d'%t.num,os.O_RDWR)
    dest=Path(tempfile.mkdtemp(prefix='cold-replay-',dir=target))
    print(dest.name,flush=True)
    try:
        check(os.pread(t.fd,18,0)[8:14]==bytes.fromhex('950b90170002'),'device')
        check(t.baseline()==ref['base'],'reference mismatch')
        with open('/dev/bus/usb/002/001','rb',buffering=0) as h,(dest/'run.log').open('x') as log:
            check(h.read(12)[8:12]==bytes.fromhex('6b1d0300'),'hub')
            time.sleep(.2)
            threading.Thread(target=monitor,daemon=True).start()
            for i in range(32):
                if t.stop or exists():break
                path=dest/str(i);path.mkdir()
                try:
                    with contextlib.redirect_stdout(log):
                        for name in (m.groups if i==0 else []):m.capture(name,False,False,path)
                        if i: m.capture('gate',False,False,path)
                        check(not exists() and not t.stop and t.attr(Path('/sys/bus/usb/devices/usb2/power/runtime_status'))=='active','stop')
                        m.capture('gate',True,False,path)
                    row=json.loads((path/'gate-retry-0.json').read_text())
                    check([(r[0],r[3],r[4]) for r in row['reads'][:17]]==[(r[0],r[3],r[4]) for r in ref['reads']],'sequence mismatch')
                    print(i+1,'hold_ms',row['hold_ns']/1e6,flush=True)
                except (OSError,RuntimeError) as err:
                    print('interruption',i+1,str(err),flush=True)
                    if 'errno 110' not in str(err):break
                    time.sleep(.8)
                    if t.stop or exists() or t.baseline()!=ref['base']:break
    finally:
        os.close(t.fd);finish.set()
if __name__=='__main__':
    finish=threading.Event()
    for sig in (signal.SIGINT,signal.SIGTERM,signal.SIGHUP):signal.signal(sig,t.cancel)
    with (t.root/'outputs/efuse-review/.trial.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        if not exists():batch()
    time.sleep(1);print('SuperSpeed',m.has_ss())
