"""One-shot restore after D47. Refuse to erase without exact readback match."""
from campaign import *
import usb.core
def recover():
    target=verify(44)
    source=verify(47)
    backup=(root/'backup-d44-1797930595619508983.bin').read_bytes()
    assert backup==full(target)
    event('watching for ASIX',restore_sha256=sha(backup))
    until=time.monotonic()+600
    while time.monotonic()<until and not u.stopping:
        try:
            d=u.device()
            if not d:time.sleep(.15);continue
            time.sleep(1)
            if not u.device():continue
            event('adapter',addr=u.key(d),speed=u.speed(d))
            if u.speed(d)>=5000:return
            u.idle(d)
            try:
                b=bytes(d.ctrl_transfer(128,6,772,1033,255,timeout=1000))
            except usb.core.USBError:
                b=b''
            event('descriptor',value=b.hex() if len(b)==36 and b[2:8:2] in (b'D47',b'S47',b'D44') else 'no marker')
            if b[2:8:2]==b'D44':return
            if b[2:8:2] in (b'D47',b'S47'):
                event('D47 data',raw=b.hex())
                if u.stopping:return
                d=deploy(d,47,44)
            else:
                # Accept only an exact D47 SPI image in the existing ROM recovery configuration.
                if u.cfg(d)!=1 or bytes(d.ctrl_transfer(192,33,0,0,256))!=source[:256]:
                    event('unrecognized, no writes');return
                if dump(d)!=full(source) or u.stopping:return
                # Without ROM confirmation do not issue programming requests.
                event('source verified but no runtime marker, inspect ROM');return
            assert read(d)[0]==44
            if u.cfg(d)!=2:u.configure(d,2)
            event('D44 restored',addr=u.key(d),speed=u.speed(d),cfg=u.cfg(d))
            return
        except usb.core.USBError as e:
            event('USB error',error=str(e));return
    event('watch ended')
if __name__=='__main__':
    if not __debug__:raise RuntimeError()
    for sig in (signal.SIGINT,signal.SIGTERM,signal.SIGHUP):signal.signal(sig,u.request_stop)
    u.start=time.monotonic()
    with (root/'.auto-d16.lock').open('a') as lock,(root/f'recovery-{time.time_ns()}.jsonl').open('x') as u.log:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        print(u.log.name)
        recover()
