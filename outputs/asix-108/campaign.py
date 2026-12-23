"""Local AX88179A masked-startup experiments. Default offline. --run deploys."""
import auto_d16 as u
from variants import *
import time,sys,signal,fcntl,os
event=u.event
full=lambda im:im.ljust(524288,b'\xff')
def verify(n):
 if n>=25:
    from early import checked
    return checked(n)
 im=save(n)
 ref=build(17)
 assert sha(ref)=='1b8daa1fcf54466241e6907298ae019b5e93bfe90b6dfef3e4bce38fb924aa54'
 assert 'Boundaries verified' in (root/'d17-listing.txt').read_text()
 if n!=16:
    validate(n,im)
    assert all(a==b or i in (12,13,18,19,0x343,0x345,0x362,512+0x455d) for i,(a,b) in enumerate(zip(ref,im)))
 return im
def read(d):
 b=bytes(d.ctrl_transfer(128,6,772,1033,255))
 assert len(b)==36 and b[2] in (68,83) and b[4:8:2].isdigit()
 n=int(b[4:8:2])
 if n>=25:verify(n)
 else:assert n in masks and b[9]==1 and b[11]==masks[n]
 return n,b
def capture(d):
 event('enumerated',addr=u.key(d),speed=u.speed(d),cfg=u.cfg(d))
 if u.speed(d)>=5000:raise SystemExit('SuperSpeed')
 n,b=read(d)
 assert n in masks,"use startup runner"
 event('capture',build=n,raw=b.hex(),writes=[b[i:i+4].hex() for i in range(8,8+4*min(b[32],3),4)],status=b[20],assignment=b[22],polls=None if n==16 else [b[24],b[26],b[30]],gate=None if n==16 else b[28])
 if b[2]==83:raise SystemExit('latched speed 4/5, preserve trace')
 time.sleep(1)
 assert read(d)==(n,b),'unstable snapshot'
 return n,b
def dump(d):
 return b''.join(bytes(d.ctrl_transfer(192,33,i>>16,i&65535,256)) for i in range(0,524288,256))
def program(d,im):
 def send(cmd,i=0,data=b''):
    if d.ctrl_transfer(64,cmd,i>>16,i&65535,data,timeout=131072)!=len(data):raise IOError('short transfer')
 for start,end in [(0,0),(512,len(im)),(0,512)]:
    send(34)
    try:
        if not end:send(37)
        for i in range(start,end,256):
            send(36,i,im[i:i+256])
            time.sleep(.01)
    finally:send(35)
    if end:
        assert dump(d)[start:]==full(im)[start:],'SPI mismatch'
        event('verified payload' if start else 'verified full SPI')
def deploy(d,old,n):
 if n==47:raise RuntimeError("D47 did not enumerate. Recovery source only.")
 previous=verify(old)
 im=verify(n)
 event('validated',build=n,sha256=sha(im))
 u.idle(d)
 orig=u.cfg(d)
 assert orig in (1,2) and read(d)[0]==old
 rom=None
 safe=True
 try:
    u.configure(d,1)
    assert bytes(d.ctrl_transfer(192,42,i,1,1)[0] for i in (253,254,255,252))==H('01000884')
    rom=u.reconnect(d,True)
    before=dump(rom)
    assert before==full(previous),'unexpected source SPI'
    backup=root/f'backup-d{old}-{time.time_ns()}.bin'
    with backup.open('xb') as f:
        f.write(before); f.flush();os.fsync(f.fileno())
    assert backup.read_bytes()==before
    event('backup',file=backup.name,sha256=sha(before))
    if u.stopping:raise SystemExit('cancelled')
    u.idle(rom)
    safe=False
    try:program(rom,im)
    except Exception:
        event('write error: restoring verified prior image')
        u.idle(rom)
        program(rom,previous)
        safe=True
        raise
    safe=True
 finally:
    if safe:
        if rom is not None:d=u.reconnect(rom,False)
        if u.speed(d)==480:u.configure(d,orig)
    else:event('unverified SPI: leave ROM connected')
 return d
def run(plan):
 d=u.device()
 old,b=capture(d)
 if plan=="isolate":
    assert old==23 and b[24:31:2]==bytes([0,0,0x48,0])
    plan=[24,21,22,23]
 if plan=="adaptive":
    assert old in masks
    if old==23:event('control installed, no pending masks');return
    if old!=16:assert b[10]==b[8]&~masks[old] and b[21] and b[22]==2 and b[20]==241 and [b[24],b[26],b[30]]==[0,255 if b[28]&2 else 0,0]
    order=[16,17,18,19,20,24,21,22,23]
    plan=order[order.index(old)+1:]
 for n in plan:
    if u.stopping:return
    if old==n:continue
    d=deploy(d,old,n)
    old,b=capture(d)
    assert old==n
    if n==16:return
    assert b[8]&~masks[n]==b[10] and b[21] and b[22]==(2 if b[20]&16 else 3),'unexpected readback'
    if any(b[i]==1 for i in (24,26,30)):
        event('poll returned one: investigate before next variant')
        if n==20 and [b[24],b[26],b[30]]==[0,1,0] and b[28]==0x4d and b[22]==2 and b[20]==241:
            event('repeat E22 and compare to control')
            from repeat import repeat
            if not repeat() or u.stopping:return
            d=u.device()
            d=deploy(d,20,23)
            old,b=capture(d)
            assert old==23 and b[24:31:2]==bytes([0,0,0x48,0])
            if not repeat() or u.stopping:return
            d=u.device()
            continue
        if n==24 and [b[24],b[26],b[30]]==[0,1,0] and b[28]==0x49 and b[22]==2 and b[20]==241:
            event('E22 with bit 0 alone, proceed to isolated bit 1 plus 2')
            continue
        return
    if b[28]==255 or b[29]==0:
        event('gate absent: inspect');return
    expected=[0,255 if b[28]&2 else 0,0]
    if [b[i] for i in [24,26,30]]!=expected or b[20]!=241 or b[22]!=2 or b[8]!=0x4f:
        event('divergence: inspect before next mask');return
    event('no speed change',preserved=b[10]&7)
if __name__=='__main__':
 if not __debug__:raise RuntimeError('checks required')
 for n in masks:verify(n)
 if len(sys.argv)==1:print('offline validation passed');sys.exit()
 assert sys.argv[1] in ('--run','--restore','--control','--isolate') and len(sys.argv)==2
 for sig in (signal.SIGINT,signal.SIGTERM,signal.SIGHUP):signal.signal(sig,u.request_stop)
 u.start=time.monotonic()
 with (root/'.auto-d16.lock').open('a') as lock,(root/f'campaign-{time.time_ns()}.jsonl').open('x') as u.log:
    fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    print(u.log.name)
    run({'--isolate':'isolate','--run':'adaptive','--restore':[16],'--control':[23]}[sys.argv[1]])
