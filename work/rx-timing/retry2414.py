"""Capture 2414[8] during 241C retries on one existing idle HS handle only."""
import fcntl, json, os, signal, sys, tempfile, time
from pathlib import Path
from termination import has_ss, ss
now=time.monotonic_ns
def trial(t,folder,n,replay=False):
    rec={'attempt':n,'replay':replay,'reads':[],'writes':[]}
    def sample(addr,phase):
        a=now()
        val=t.rd(addr)
        rec['reads'].append([phase,a,now(),f'{addr:04x}',val])
        return val
    def gate(v):
        a=now()
        rc=t.lib.gate(t.fd,v)
        b=now()
        rec['writes'].append([a,b,v,rc])
        t.check(rc==0,f'gate {v} failed ({rc})')
        return b
    try:
        rec['before']=t.baseline()
        sample(0x2414,'before')
        if replay:
            for k in (0x2534,0x241c,0x2410,0x260c,0x2610,0x2534):
                sample(k,'before')
        t.ready()
        t.check(not t.stop and not ss.exists(),'cancel or companion changed')
        held=True
        try:
            low=gate(0)
            t.check(sample(0x241c,'low')==0,'clear mismatch')
            for _ in range(2):
                if not replay:sample(0x2414,'low')
                t.check(sample(0x2534,'low')&63==1,'unexpected low state')
                if replay:
                    for k in (0x241c,0x2410,0x260c,0x2610):sample(k,'low')
            if replay:sample(0x2414,'low')
            time.sleep(max(0,(low+50_000_000-now())/1e9))
            start=gate(1)
            held=False
        finally:
            if held and not ss.exists() and t.rd(0x241c)==0:
                gate(1)
        rec['origin_ns']=start
        rec['hold_ns']=start-low
        while now()-start<110_000_000 and not t.stop:
            if not replay:sample(0x2414,'window')
            state=sample(0x2534,'window')&63
            if replay:sample(0x2414,'window')
            if state not in (1,5,6) or ss.exists():break
        t.check(not ss.exists(),'companion appeared')
        sample(0x2414,'after')
        time.sleep(.45)
        t.check(not ss.exists(),'companion appeared')
        rec['after']=t.baseline()
        sample(0x2414,'settled')
        t.check(rec['after']==rec['before'],'baseline changed')
        rec['complete']=True
    except (OSError,RuntimeError) as exc:
        rec['error']=str(exc)
        raise
    finally:
        with (folder/f'trial-{n:06d}.json').open('x') as f:
            json.dump(rec,f)
        changes=[]
        for phase,a,b,key,v in rec['reads']:
            if key=='2414' and (not changes or changes[-1][-1] != (v>>8)&1):
                changes.append((phase,round((b-rec.get('origin_ns',b))/1e6,3),(v>>8)&1))
        print(n,'hold_ms',rec.get('hold_ns',0)/1e6,'bit8',changes[:10],rec.get('error',''),flush=True)

def main():
    if sys.argv[1:]!=['--until-ss']:raise SystemExit('explicit --until-ss required')
    if has_ss():
        print('Already at 5000 Mbps. No transactions issued.')
        return
    import wake_trial as t
    os.umask(0o077)
    for sig in (signal.SIGTERM,signal.SIGINT,signal.SIGHUP):signal.signal(sig,t.cancel)
    with (t.root/'outputs/efuse-review/.trial.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        t.ready()
        t.fd=os.open(f'/dev/bus/usb/001/{t.num:03d}',os.O_RDWR)
        try:
            t.check(os.pread(t.fd,18,0)[8:14]==bytes.fromhex('950b90170002'),'device changed')
            with open('/dev/bus/usb/002/001','rb',buffering=0) as hub:
                t.check(hub.read(12)[8:12]==bytes.fromhex('6b1d0300'),'wrong hub')
                time.sleep(.2)
                folder=Path(tempfile.mkdtemp(dir=t.root/'outputs/rx-termination',prefix='retry2414-'))
                print(folder.name,flush=True)
                initial=t.baseline()
                control=[(now(),t.rd(0x2414),t.rd(0x2534)) for _ in range(32)]
                (folder/'control.json').write_text(json.dumps(dict(initial=initial,reads=control)))
                n=0
                while not t.stop:
                    if ss.exists():break
                    t.check(t.attr(Path('/sys/bus/usb/devices/usb2/power/runtime_status'))=='active','hub asleep')
                    t.check(t.baseline()==initial,'baseline changed')
                    n+=1
                    try:
                        trial(t,folder,n)
                    except (RuntimeError,OSError) as exc:
                        print('Stopped pulses.',exc,flush=True)
                        for _ in range(100):
                            if has_ss() or t.stop:break
                            time.sleep(.05)
                        if has_ss():break
                        if str(exc) not in ('read 2414 errno 110','read 2534 errno 110') or t.stop:raise
                        for _ in range(3):
                            t.check(t.baseline()==initial and t.rd(0x2414)==0x100,'no recovery after timeout')
                            time.sleep(.15)
                        print('Read timeout recovered. Same adapter and baseline confirmed.',flush=True)
                    for _ in range(10):
                        if ss.exists() or t.stop:break
                        time.sleep(.04)
                result={'trials':n,'superspeed':has_ss(),'end_ns':now(),'cancelled':t.stop}
                (folder/'stop.json').write_text(json.dumps(result))
                print(result,flush=True)
        finally:os.close(t.fd)
if __name__=='__main__':main()
