from startup import *
from peer import Peer
addresses=(0x3e00,0x3e08,0x3e10,0x3e14,0x3e30,0x3e50,0x1800,0x3404)
def scan(d,phase,count=12):
 last=None
 for i in range(count):
    vals={}
    for a in addresses:
        try:r=bytes(d.ctrl_transfer(192,129,a,0,4,timeout=500))
        except u.usb.core.USBError as e:
            event('read unavailable',phase=phase,addr=hex(a),error=str(e));return
        if len(r)!=4:event('short read',phase=phase);return
        vals[hex(a)]=f'{int.from_bytes(r,"little"):08x}'
    if vals!=last:event('snapshot',phase=phase,sample=i,regs=vals)
    last=vals
    time.sleep(.02)
def attempt():
 d=u.device()
 n,b=trace(d)
 orig=u.cfg(d)
 u.idle(d)
 try:
    u.configure(d,1)
    scan(d,'running')
    d.reset()
    time.sleep(.25)
    d=u.device()
    if u.speed(d)>=5000:raise SystemExit('SuperSpeed')
    u.configure(d,1)
    scan(d,'USB reset')
    time.sleep(2)
    scan(d,'reset plus 2 seconds',2)
    version=bytes(d.ctrl_transfer(192,42,i,1,1)[0] for i in (253,254,255,252))
    event('version',value=version.hex())
    scan(d,'after version',2)
    if version!=H('01000884'):return
    scan(d,'pre-toggle',2)
    u.configure(d,2)
    u.configure(d,1)
    scan(d,'config toggle',3)
    assert read(d)[0]==n and bytes(d.ctrl_transfer(192,42,i,1,1)[0] for i in (253,254,255,252))==H('01000884')
    if u.stopping:return
    r=u.reconnect(d,True)
    try:
        assert bytes(r.ctrl_transfer(192,33,0,0,256))==verify(n)[:256]
        scan(r,'ROM',3)
    finally:d=u.reconnect(r,False)
    if u.speed(d)>=5000:raise SystemExit('SuperSpeed')
    u.configure(d,1)
    scan(d,'restarted')
 finally:
    if u.speed(d)==480:u.configure(d,orig)
 trace(d)
if __name__=='__main__':
 if not __debug__:raise RuntimeError()
 for sig in (signal.SIGINT,signal.SIGTERM,signal.SIGHUP):signal.signal(sig,u.request_stop)
 u.start=time.monotonic()
 with (root/'.auto-d16.lock').open('a') as lock,(root/f'phase-{time.time_ns()}.jsonl').open('x') as u.log:
    fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    print(u.log.name)
    with Peer(event):attempt()
