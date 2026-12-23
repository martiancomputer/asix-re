from campaign import *
def repeat():
 d=u.device()
 n,b=capture(d)
 orig=u.cfg(d)
 for i in range(3):
    if u.stopping:return
    u.idle(d)
    try:
        u.configure(d,1)
        assert read(d)[0]==n
        assert bytes(d.ctrl_transfer(192,42,k,1,1)[0] for k in (253,254,255,252))==H('01000884')
        r=u.reconnect(d,True)
        try:assert bytes(r.ctrl_transfer(192,33,0,0,256))==verify(n)[:256]
        finally:d=u.reconnect(r,False)
    finally:
        if u.speed(d)==480:u.configure(d,orig)
    nn,bb=capture(d)
    assert nn==n
    event('changed',positions=[i for i in range(36) if b[i]!=bb[i]])
    if b!=bb:return False
 return True
if __name__=='__main__':
 if not __debug__:raise RuntimeError()
 for sig in (signal.SIGINT,signal.SIGTERM,signal.SIGHUP):signal.signal(sig,u.request_stop)
 u.start=time.monotonic()
 with (root/'.auto-d16.lock').open('a') as lock,(root/f'repeat-{time.time_ns()}.jsonl').open('x') as u.log:
    fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    print(u.log.name)
    repeat()
