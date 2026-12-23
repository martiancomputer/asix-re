"""One explicit, reversible USB_DC trial. No persistent programming or reset commands."""
from pathlib import Path
import os,json,time,signal,threading,fcntl,sys
import usb.core,usb.util
root=Path(__file__).resolve().parents[2]
out=root/'outputs/efuse-review'
base=Path('/sys/bus/usb/devices')
hs=base/'1-1'; ss=base/'2-1'
peer=(base/'usb1/1-0:1.0/usb1-port1/peer').resolve(strict=True)
def get(p):
    try:return p.read_text().strip()
    except OSError:return None
def guard(ok,msg):
    if not ok:raise RuntimeError(msg)
cfg=[(1,0x09dc),(1,0x0b1c),(0,0x241c)]
initial=[0x80,0x7245e100,1]
target=[0x03000080,0x7245e900,0]
state=(0,0x2534);speed=(0,0x1800)
extra=[state,speed,(0,0x3e10),(0,0x3e14),(0,0x3404)]
halt=threading.Event(); done=threading.Event()
rows=[];clock=time.monotonic
def record(what,**kw):
    row=dict(t=round(clock()-start,6),event=what,**kw)
    rows.append(row)
    if what!='sample':print(row,flush=True)
def monitor():
    last=None;count=0
    while not done.is_set():
        now=(get(hs/'speed'),get(ss/'speed'),get(peer/'state'),get(peer/'power/runtime_status'))
        if now!=last:record('host',ports=now);last=now
        count+=1
        done.wait(.002)
    record('host_polls',count=count)
def read(k):
    idx,a=k
    data=bytes(d.ctrl_transfer(0xc0,0x81,a,idx,4,timeout=500))
    guard(len(data)==4,'short response')
    return int.from_bytes(data,'little')
def snapshot(label):
    regs={f'{a:04X}':f'{read((i,a)):08x}' for i,a in cfg+extra}
    record(label,regs=regs)
    return regs
def identity():
    return get(hs/'devnum')==str(d.address) and get(hs/'idVendor')=='0b95' and get(hs/'idProduct')=='1790' and get(hs/'bConfigurationValue')=='2'
def put(i,x):
    guard(identity(),'target changed')
    guard((i,x) in ((0,0x80),(0,0x3000080),(1,0x7245e100),(1,0x7245e900),(2,0),(2,1)),'unapproved operation')
    idx,a=cfg[i]
    n=d.ctrl_transfer(0x40,0x81,a,idx,x.to_bytes(4,'little'),timeout=700)
    guard(n==4,'short write')
    record('volatile',addr=f'{a:04X}',value=f'{x:08x}')
def check_idle():
    guard(not halt.is_set(),'interrupted')
    guard(identity() and get(hs/'speed')=='480' and not ss.exists(),'port changed')
    guard([get(x) for x in hs.glob('*/net/*/carrier')]==['0'],'Ethernet active or missing')
def trial():
    check_idle()
    guard(peer.name=='usb2-port1' and get(peer/'disable')=='0','wrong peer')
    before=snapshot('baseline')
    guard(before['1800']=='02000003' and before['2534']=='3fff0101','unexpected starting state')
    guard([read(k) for k in cfg]==initial,'unexpected registers')
    changed=[]
    try:
        for i in [0,1]:
            check_idle()
            guard(read(cfg[i])==initial[i],'precondition changed')
            changed.append(i);put(i,target[i])
            got=read(cfg[i])
            record('ack',addr=hex(cfg[i][1]),readback=f'{got:08x}')
            guard(got==target[i],'requested register did not latch')
        time.sleep(.025)
        snapshot('configured')
        check_idle()
        guard([read(k) for k in cfg]==target[:2]+[1],'settings did not hold')
        changed.append(2)
        put(2,0)
        low=clock()
        guard(read(cfg[2])==0,'clear did not latch')
        snapshot('low')
        time.sleep(max(0,.050-(clock()-low)))
        put(2,1)
        high=clock()
        record('reasserted',low_interval_ms=round(1000*(high-low),3))
        samples=0;last=None;codes=set();speeds=set()
        while clock()-high<6 and not halt.is_set():
            v=read(state);w=read(speed)
            samples+=1;codes.add(v&63);speeds.add(w&7)
            if last!=(v,w):
                record('sample',dt=round(clock()-high,6),reg2534=f'{v:08x}',reg1800=f'{w:08x}')
                last=(v,w)
            if samples==1:
                guard(read(cfg[2])==1,'reassertion did not latch')
                changed.remove(2)
                snapshot('early')
            if clock()-high>.35:time.sleep(.012)
        record('sampling',n=samples,states=sorted(codes),speeds=sorted(speeds))
        snapshot('settled')
    finally:
        for i in reversed(changed):
            try:
                got=read(cfg[i])
                if got!=initial[i]:
                    guard(got==target[i],'unexpected value, refusing blind overwrite')
                    put(i,initial[i])
                guard(read(cfg[i])==initial[i],'restore mismatch')
                record('restored',reg=hex(cfg[i][1]))
            except Exception as e:record('restore_error',reg=hex(cfg[i][1]),error=str(e))
        if identity():
            after=snapshot('final')
            guard(all(after[f'{k[1]:04X}']==before[f'{k[1]:04X}'] for k in cfg),'final mismatch')
if __name__=='__main__':
    guard(sys.argv[1:]==['--one-trial'],'requires --one-trial')
    os.umask(0o077)
    start=clock()
    for sig in (signal.SIGTERM,signal.SIGINT,signal.SIGHUP):signal.signal(sig,lambda *_:halt.set())
    with (out/'.trial.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        d,=usb.core.find(find_all=True,idVendor=0xb95,idProduct=0x1790)
        guard(d.bus==1 and d.port_numbers==(1,) and d.bcdDevice==512,'wrong adapter')
        t=threading.Thread(target=monitor,daemon=True);t.start()
        try:trial()
        finally:
            done.set();t.join()
            path=out/f'volatile-{time.time_ns()}.json'
            path.write_text(json.dumps(sorted(rows,key=lambda r:r['t']),indent=2)+'\n')
            print(path)
            usb.util.dispose_resources(d)
