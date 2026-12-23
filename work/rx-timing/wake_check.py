"""Compare USB3 root-hub runtime conditions without changing host settings."""
from contextlib import nullcontext
import time,threading,os,json,signal,fcntl
from pathlib import Path
import wake_trial as t
hub=Path('/sys/bus/usb/devices/usb2')
pm=hub/'power/runtime_status'
out=t.dest/'wake-check'
def run(n,active):
    awake=False
    cond='active' if awake else 'suspended'
    ready=threading.Event();shutdown=threading.Event()
    rows=[]
    def monitor():
        while not shutdown.is_set():
            row=(time.monotonic_ns(),t.attr(pm),t.attr(t.peer/'state'))
            rows.append(row);ready.set()
            shutdown.wait(.001)
    with (open('/dev/bus/usb/002/001','rb',buffering=0) if awake else nullcontext()) as root:
        if root:t.check(root.read(12)[8:12]==bytes.fromhex('6b1d0300'),'wrong hub')
        for i in range(50):
            if t.attr(pm)==cond:break
            time.sleep(.1)
        t.check(t.attr(pm)==cond,'power state unavailable')
        time.sleep(.2)
        th=threading.Thread(target=monitor);th.start()
        before=set(out.glob('*.json'))
        try:
            t.check(ready.wait(1) and rows[-1][1:]==(cond,'not attached'),'peer changed')
            if t.stop:return
            t.trial(n,active)
        finally:
            shutdown.set();th.join()
            for f in set(out.glob('*.json'))-before:
                r=json.loads(f.read_text());r['peer_condition']=cond
                r['changes']=[(round((v[0]-r['window_ns'])/1e6,3),*v[1:]) for ii,v in enumerate(rows) if ii==0 or v[1:]!=rows[ii-1][1:]]
                print('active retry',active,r['changes'][:15]);r['observed']=sorted(set(row[1:] for row in rows));r['host_samples']=len(rows)
                f.write_text(json.dumps(r)+'\n')
                print(r['peer_condition'],r['observed'],len(rows),flush=True)
if __name__=='__main__':
    t.check(__import__('sys').argv[1:]==['--paired'],'needs --paired')
    os.umask(0o077)
    t.dest=out
    for sig in (signal.SIGTERM,signal.SIGINT,signal.SIGHUP):signal.signal(sig,t.cancel)
    with (t.root/'outputs/efuse-review/.trial.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        t.ready()
        t.fd=os.open(f'/dev/bus/usb/001/{t.num:03d}',os.O_RDWR)
        try:
            t.check(os.pread(t.fd,18,0)[8:14]==bytes.fromhex('950b90170002'),'device changed')
            print(t.baseline())
            for i in range(8):
                if t.stop:break
                run(i+1,i%2==1)
        finally:
            try:print(t.snapshot(),t.attr(pm))
            finally:os.close(t.fd)
