"""Read-only sampling except for the established 50 ms clear/set of bank 0 0x241c."""
import fcntl, json, os, signal, sys, time
from pathlib import Path
ss = Path('/sys/bus/usb/devices/2-1')
def has_ss():
    try:
        return [(ss/name).read_text().strip() for name in ('idVendor','idProduct','bcdDevice','speed','bConfigurationValue')]==['0b95','1790','0200','5000','2']
    except FileNotFoundError:
        return False

now = time.monotonic_ns
state = (0, 0x2534)
gate = (0, 0x241c)
groups = {
    'gate': [(0,k) for k in (0x241c,0x2410,0x260c,0x2610)],
    'status': [(0,k) for k in (0x3e10,0x3e14,0x3e08,0x3e00,0x3e50,0x3404)],
    'trim': [(1,k) for k in (0x304,0x910,0x914,0xb00,0xb1c,0x9dc)],
    'speed': [(0,k) for k in (0x1800,0x180c,0x1030,0x1034,0x3414,0x1c84)],
}

def label(k):
    return '%d:%04x'%k

def read(k):
    return t.rd(k[1], k[0])

def capture(name,trigger,reverse,dest):
    keys = groups[name][::-1] if reverse else groups[name]
    s = t.baseline()
    row = dict(group=name,trigger=trigger,reverse=reverse,base=s,reads=[])
    def sample(k,phase):
        a=now()
        v=read(k)
        b=now()
        row['reads'].append([phase,a,b,label(k),v])
        if k == state:
            t.check(v&63 in (1,5,6),f'new state {v:08x}')
        return v
    for k in [state,*keys,state]:
        sample(k,'before')
    t.check(not t.stop, 'cancelled')
    held=False
    try:
        if trigger:
            held=True
            t.check(t.lib.gate(t.fd,0)==0, 'clear failed')
        low=now()
        t.check(sample(gate,'low')==int(not trigger),'gate mismatch')
        for _ in range(2):
            t.check(sample(state,'low')&63==1,'unexpected state during hold')
            for k in keys:
                sample(k,'low')
        time.sleep(max(0,(low+50_000_000-now())/1e9))
        if trigger:
            t.check(t.lib.gate(t.fd,1)==0, 'reassert failed')
        origin=now()
        held=False
        row.update(origin_ns=origin,hold_ns=origin-low)
        i=0
        while now()-origin<110_000_000 and not t.stop:
            sample(state,'window')
            sample(keys[i%len(keys)],'window')
            i+=1
        sample(state,'window')
        t.check(read(gate)==1,'gate readback failed')
        for k in keys:
            sample(k,'after')
        time.sleep(.4)
        row['final']=t.baseline()
        t.check(s==row['final'],'baseline changed')
        t.check(not t.stop and i>0,'interrupted')
        row['complete']=True
    finally:
        try:
            if held and read(gate)==0:
                t.check(t.lib.gate(t.fd,1)==0,'restore failed')
                t.check(read(gate)==1,'restore mismatch')
        finally:
            with (dest/('%s-%s-%d.json'%(name,('retry' if trigger else 'control'),int(reverse)))).open('x') as f:
                json.dump(row,f)
    changes=[]
    for phase,a,b,k,v in row['reads']:
        if phase=='window' and k==label(state) and (not changes or changes[-1][1]!=v&63):
            changes.append((round((b-origin)/1e6,3),v&63))
    print(name,trigger,reverse,i,changes,flush=True)
    t.check(changes[-1][1]==1 and (trigger == any(v!=1 for _,v in changes)), 'unexpected sequence')
    for k in keys:
        vals=sorted(set(v for phase,a,b,key,v in row['reads'] if key==label(k)))
        print(label(k),[f'{v:08x}' for v in vals])

def main():
    global t
    if has_ss():
        print('Already at 5000 Mbps. No transactions issued.')
        return
    import wake_trial as t
    import tempfile
    mode=sys.argv[1:]
    t.check(mode in (['--control'],['--paired'],['--reverse'],['--once']),'explicit mode required')
    os.umask(0o077)
    for sig in (signal.SIGTERM,signal.SIGINT,signal.SIGHUP):
        signal.signal(sig,t.cancel)
    with (t.root/'outputs/efuse-review/.trial.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        t.ready()
        t.fd=os.open(f'/dev/bus/usb/001/{t.num:03d}',os.O_RDWR)
        try:
            t.check(os.pread(t.fd,18,0)[8:14]==bytes.fromhex('950b90170002'),'device changed')
            with open('/dev/bus/usb/002/001','rb',buffering=0) as h:
                t.check(h.read(12)[8:12]==bytes.fromhex('6b1d0300'),'hub mismatch')
                time.sleep(.2)
                dest=Path(tempfile.mkdtemp(dir=t.root/'outputs/rx-termination',prefix='capture-'))
                print(dest.name,flush=True)
                for name in (['gate'] if mode==['--once'] else groups):
                    t.check(t.attr(Path('/sys/bus/usb/devices/usb2/power/runtime_status'))=='active','hub asleep')
                    if mode!=['--reverse']:
                        capture(name,False,False,dest)
                    if mode!=['--control']:
                        capture(name,True,mode==['--reverse'],dest)
        finally:
            os.close(t.fd)
if __name__=='__main__':
    try:
        main()
    except (RuntimeError,OSError) as exc:
        # A successful SS handover can invalidate the original HS endpoint.
        # Never send a restore or retry to a newly enumerated target.
        print('USB 2 sampling stopped.',exc,flush=True)
        for _ in range(60):
            if has_ss():
                print('SuperSpeed confirmed on the companion port. Stopping all retries.')
                break
            time.sleep(.05)
        else:
            raise

