"""One targeted USB bus reset. Only USB IN requests otherwise."""
import boot_check as b
from boot_check import *
def run():
    d=device();idle(d)
    ident=rd(path(d)/'serial')
    check(ident and marker(d)=='R4 default' and version(d)==['errno 32']*4,'expected ROM')
    before=snap(d);b.data['before']=before
    print('before',state(d),before['regs']['0:2414'])
    check(rd(root/'usb2/power/runtime_status')=='active' and not (root/'2-1').exists(),'peer')
    b.persist()
    start=time.monotonic_ns()
    try:d.reset()
    except usb.core.USBError as e:b.data['reset_error']=str(e);print(str(e))
    finally:usb.util.dispose_resources(d)
    b.data['elapsed_ms']=(time.monotonic_ns()-start)/1e6
    for _ in range(80):
        time.sleep(.1)
        n=device()
        if n and rd(path(n)/'bConfigurationValue'):
            check(rd(path(n)/'serial')==ident,'identity')
            time.sleep(.5)
            b.data['final']=state(n);print(b.data['elapsed_ms'],state(n))
            if state(n)['speed']=='480':
                after=snap(n);b.data['after']=after
                print('changes',[(k,v,after['regs'][k]) for k,v in before['regs'].items() if after['regs'][k]!=v])
                print(after['marker'],after['version'],after['regs']['0:2414'])
            usb.util.dispose_resources(n);return
    print('not attached')
if __name__=='__main__':
    check(sys.argv[2:]==['--once'],'explicit mode')
    with (work/'outputs/asix-108/.auto-d16.lock').open('a') as lock,open('/dev/bus/usb/002/001','rb',buffering=0) as hub:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        check(hub.read(12)[8:12]==bytes.fromhex('6b1d0300'),'hub')
        b.folder=base/f'bus-{time.monotonic_ns()}';b.folder.mkdir(mode=0o700);print(b.folder.name)
        b.data={};done=threading.Event();th=threading.Thread(target=monitor,args=(done,),daemon=True);th.start()
        try:time.sleep(.2);run()
        finally:done.set();th.join(2);b.persist()
