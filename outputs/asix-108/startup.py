from campaign import *
from early import checked
from startup_results import decode
def trace(d):
 event('link',address=u.key(d),speed=u.speed(d),cfg=u.cfg(d))
 if u.speed(d)>=5000:raise SystemExit('SuperSpeed')
 n,b=read(d)
 if n>=25:event('decoded',values=decode(n,b))
 event('trace',build=n,raw=b.hex())
 if b[2]==83:raise SystemExit('raw speed 4 or 5')
 return n,b
def live(d):
 orig=u.cfg(d)
 try:
    u.configure(d,1)
    for attempt in range(2):
        regs={}
        for a in (0x3404,0x1800,0x3e50,0x3e00,0x3e08,0x3e10,0x3e14,0x3e30,0x3e98,0x2534):
            r=bytes(d.ctrl_transfer(192,0x81,a,0,4))
            assert len(r)==4
            regs[hex(a)]=hex(int.from_bytes(r,'little'))
        if any(int(x,16) for x in regs.values()):break
        if attempt:raise IOError('all zero USB_DC snapshot persisted')
        event('all zero USB_DC, retry after configuration cycle')
        u.configure(d,2)
        u.configure(d,1)
    event('live',values=regs)
 finally:u.configure(d,orig)
def cycle(d,n):
 orig=u.cfg(d)
 try:
    u.configure(d,1)
    assert read(d)[0]==n
    assert bytes(d.ctrl_transfer(192,42,i,1,1)[0] for i in (253,254,255,252))==H('01000884')
    rom=u.reconnect(d,True)
    try:assert bytes(rom.ctrl_transfer(192,33,0,0,256))==verify(n)[:256]
    finally:d=u.reconnect(rom,False)
 finally:
    if u.speed(d)==480:u.configure(d,orig)
 return d
def run_startup(plan):
 d=u.device()
 old,b=trace(d)
 for n in plan:
    if u.stopping:return
    if n!=old:d=deploy(d,old,n)
    old,b=trace(d)
    assert old==n
    if n==23:return
    time.sleep(1)
    assert read(d)==(old,b)
    if n>=36:
        from post_read import sample_regs
        sample_regs(d)
    else:live(d)
    if u.stopping:return
    d=cycle(d,n)
    nn,second=trace(d)
    assert nn==n
    event('delta',positions=[i for i in range(36) if b[i]!=second[i]])
    if n==47:continue
    if b!=second:return
    if 36<=n<=38:
        if b[34]!=128+(n-35)*13:return
    elif any(b[i]!=0 for i in (24,26,30)) or b[22]!=2:return
if __name__=='__main__':
 assert __debug__
 if not __debug__:raise RuntimeError()
 for sig in (signal.SIGINT,signal.SIGTERM,signal.SIGHUP):signal.signal(sig,u.request_stop)
 u.start=time.monotonic()
 with (root/'.auto-d16.lock').open('a') as lock,(root/f'startup-{time.time_ns()}.jsonl').open('x') as u.log:
    fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    print(u.log.name)
    plan=list(map(int,sys.argv[1:]))
    for n in plan:verify(n)
    from peer import Peer
    with Peer(event):run_startup(plan)
