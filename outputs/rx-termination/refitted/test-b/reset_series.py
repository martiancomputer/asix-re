"""One volatile gate cycle with silent settling, then up to two device resets."""
import bus_reset_check as reset_trial
import boot_check as b
from boot_check import *
def series():
    d=device();idle(d)
    check(state(d)['config']=='2' and marker(d)=='R4 default' and version(d)==['errno 32']*4,'ROM')
    def reg(k):return int.from_bytes(read(d,129,k,0,4),'little')
    check(reg(0x241c)==1 and reg(0x2414)==0x300 and not (root/'2-1').exists(),'not at limit')
    def send(v):
        check(v in (0,1),'gate')
        check(d.ctrl_transfer(64,129,0x241c,0,v.to_bytes(4,'little'),timeout=1500)==4,'short')
    b.data['initial']=snap(d)
    try:
        send(0);t=time.monotonic_ns()
        b.data['gate_low']=[reg(0x241c),reg(0x2414)]
        time.sleep(max(0,.050-(time.monotonic_ns()-t)/1e9))
    finally:send(1)
    b.data['hold_ms']=(time.monotonic_ns()-t)/1e6
    usb.util.dispose_resources(d)
    time.sleep(1)
    check(rd(path(d)/'devnum')==str(d.address) and not (root/'2-1').exists(),'stop on link change')
    b.data['released']=snap(device());print('low',b.data['gate_low'],'after',b.data['released']['regs']['0:2414'])
    b.persist()
    for j in range(2):
        if rd(path(d)/'devnum')!=str(d.address) or (root/'2-1').exists():return
        reset_trial.run()
        b.data[f'reset{j}']={k:b.data.pop(k) for k in ('before','after','elapsed_ms','final','reset_error') if k in b.data}
        b.persist()
        if b.data[f'reset{j}'].get('final',{}).get('speed')!='480':return
if __name__=='__main__':
    check(sys.argv[2:]==['--series'],'explicit')
    with (work/'outputs/asix-108/.auto-d16.lock').open('a') as lock,open('/dev/bus/usb/002/001','rb',buffering=0) as hub:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        check(hub.read(12)[8:12]==bytes.fromhex('6b1d0300'),'root')
        b.folder=base/f'series-{time.monotonic_ns()}';b.folder.mkdir(mode=0o700);print(b.folder.name)
        b.data={};done=threading.Event();th=threading.Thread(target=monitor,args=(done,),daemon=True);th.start()
        try:time.sleep(.2);series()
        finally:done.set();th.join(2);b.persist()
