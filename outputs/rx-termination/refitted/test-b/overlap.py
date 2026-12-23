"""Targeted re-detection followed by an overlapping USB reset on an idle ROM adapter."""
import boot_check as b
from boot_check import *
def run():
    d=device();idle(d)
    ident=rd(path(d)/'serial');number=d.address
    check(ident and version(d)==['errno 32']*4 and marker(d)=='R4 default','not ROM')
    def reg(k):
        raw=read(d,129,k,0,4)
        check(len(raw)==4,'short read')
        return int.from_bytes(raw,'little')
    def gate(x):
        check(x in (0,1) and d.ctrl_transfer(64,129,0x241c,0,x.to_bytes(4,'little'),timeout=1200)==4,'gate')
    b.data['start']=snap(d)
    for delay in (35,5,70):
        d=device()
        if not d or d.address!=number or d.bus!=1:return
        idle(d);check(rd(path(d)/'serial')==ident and state(d)['config']=='2','identity')
        check(rd(root/'usb2/power/runtime_status')=='active' and not (root/'2-1').exists(),'peer')
        check(reg(0x241c)==1 and reg(0x2534)&63==1 and reg(0x1800)&7==3,'link changed')
        row={'delay':delay,'prior':reg(0x2414)}
        b.data['trials'].append(row);b.persist()
        try:
            gate(0);t=time.monotonic_ns()
            check(reg(0x241c)==0 and reg(0x2414)==0,'not cleared')
            time.sleep(max(0,.05-(time.monotonic_ns()-t)/1e9))
        finally:gate(1)
        t0=time.monotonic_ns()
        time.sleep(max(0,delay/1000-.002))
        row['counter']=reg(0x2414);row['state']=reg(0x2534)&63
        if row['state'] not in (5,6) or (root/'2-1').exists():return
        row['elapsed_ms']=(time.monotonic_ns()-t0)/1e6
        try:d.reset()
        finally:usb.util.dispose_resources(d)
        time.sleep(.8)
        n=device()
        if not n:return
        row['final']=state(n)
        if n.bus==1 and n.address==number:
            row['after']=int.from_bytes(read(n,129,0x2414,0,4),'little')
        print(row,flush=True);b.persist()
        if n.bus!=1 or n.address!=number:return
if __name__=='__main__':
    check(sys.argv[2:]==['--overlap'],'explicit')
    with (work/'outputs/asix-108/.auto-d16.lock').open('a') as lock,open('/dev/bus/usb/002/001','rb',buffering=0) as hub:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        check(hub.read(12)[8:12]==bytes.fromhex('6b1d0300'),'hub')
        b.folder=base/f'overlap-{time.monotonic_ns()}';b.folder.mkdir(mode=0o700);print(b.folder.name)
        b.data={'trials':[]};done=threading.Event();th=threading.Thread(target=monitor,args=(done,),daemon=True);th.start()
        try:time.sleep(.2);run()
        finally:done.set();th.join(2);b.persist()
