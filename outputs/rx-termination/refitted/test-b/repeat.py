"""Recheck the ASIX ROM transition, controlling for host runtime power."""
from pathlib import Path
import time,sys,json,os,fcntl,threading
import boot_check as b
from usb import core,util
from boot_check import check,device,state,read,value,marker,version,idle,rd,path,registers,snap
def log(what,**details):
    b.data.setdefault('events',[]).append(dict(event=what,ns=time.monotonic_ns(),**details))
    b.persist()
    print(what,details,flush=True)
def same(d):
    check(rd(path(d)/'serial')==identity and bool(identity),'identity changed')
    return state(d)
def transition(d,where):
    idle(d)
    old=d.bus,d.address
    check(same(d)['speed']=='480' and not (b.root/'2-1').exists(),'new SS attachment')
    check(rd(b.root/'usb2/power/runtime_status')=='active','companion asleep')
    status='completed'
    try:
        if where=='SS8':
            # ax88179a_sw_reset, ax88179a_772d.c. No flash or eFuse commands.
            n=d.ctrl_transfer(0x40,0x10,0x18e8,15,bytes((1,0,0,0)),timeout=1500)
            check(n==4,'short software reset')
        elif where=='ROM':
            n=d.ctrl_transfer(0x40,0x9f,0x5a5a,0xa5a5,b'',timeout=1500)
            check(n==0,'short ROM request')
        else:raise ValueError('wrong target')
    except core.USBError as e:
        status=f'errno {e.errno}'
        if e.errno not in (5,19,108,71):raise
    finally:util.dispose_resources(d)
    log('requested '+where,status=status)
    end=time.monotonic()+20
    while time.monotonic()<end:
        time.sleep(.08)
        try:n=device()
        except core.USBError:continue
        if n and (n.bus,n.address)!=old and rd(path(n)/'bConfigurationValue'):
            log('enumeration',target=where,state=same(n))
            time.sleep(1.3)
            check(same(n)['config'] in ('1','2'),'unexpected config')
            return n
    raise RuntimeError('new attachment missing')
def sample(d,label):
    st=same(d)
    if st['speed']!='480':
        log('preserving faster link',state=st)
        return False
    check(st['config']=='2','unexpected USB configuration')
    s=snap(d)
    r=registers(d,True)
    b.data[label]=s
    b.data[label+'_repeat']=r
    log('measured '+label,marker=s['marker'],version=s['version'],speed=s['state']['speed'],r9dc=s['regs']['1:09dc'],stable=r==s['regs'])
    return True
def run():
    global identity
    d=device()
    identity=rd(path(d)/'serial')
    idle(d)
    check(marker(d)=='R4 default' and version(d)==['errno 32']*4,'not in ROM')
    check(read(d,0x21,0,0,256)==image[:256],'SPI header differs')
    if not sample(d,'initial_rom'):return
    for i in range(2):
        if i:
            check(marker(d)=='R4 default' and version(d)==['errno 32']*4 and read(d,0x21,0,0,256)==image[:256],'not our ROM')
        d=transition(d,'SS8')
        if same(d)['speed']!='480':log('preserving SS8 link',state=state(d));return
        check(marker(d)=='observe','missing SS8 marker after reset')
        log('SS8 resumed',marker=marker(d),state=state(d))
        idle(d)
        if state(d)['config']!='1':b.select(d,1)
        check(version(d)==['01','00','07','84'],'unexpected SS8 runtime')
        b.data['control'+str(i)]=snap(d)
        check(len(read(d,1,36,1,1))==1,'monitor check')
        d=transition(d,'ROM')
        if not sample(d,'rom'+str(i)):return
        check(marker(d)=='R4 default' and version(d)==['errno 32']*4,'missing ROM behavior')
    b.data['final_spi_sha256']=b.digest_spi(d)
    check(b.data['final_spi_sha256']==b.expected,'SPI comparison failed')
    log('final SPI readback matches SS8',state=state(d));util.dispose_resources(d)
if __name__=='__main__':
    check(sys.argv[2:]==['--two-awake'],'explicit mode required')
    image=(b.fw/'build/ss-v8/observe.offline.bin').read_bytes()
    check(b.hashlib.sha256(image.ljust(524288,bytes([255]))).hexdigest()==b.expected,'unexpected image')
    with (b.work/'outputs/asix-108/.auto-d16.lock').open('a') as lock,open('/dev/bus/usb/002/001','rb',buffering=0) as hub:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        check(hub.read(12)[8:12]==bytes.fromhex('6b1d0300'),'unexpected root')
        b.folder=b.base/f'awake-{time.monotonic_ns()}';b.folder.mkdir(mode=0o700);print(b.folder.name,flush=True)
        time.sleep(.3)
        check(rd(b.root/'usb2/power/runtime_status')=='active','root not awake')
        b.data={};done=threading.Event();thread=threading.Thread(target=b.monitor,args=(done,),daemon=True);thread.start()
        try:run()
        finally:done.set();thread.join(2);b.persist()
