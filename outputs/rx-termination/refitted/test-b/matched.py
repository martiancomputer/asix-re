"""Separate matched warm-switch run. One previously validated bank-1 volatile field only."""
from pathlib import Path
import time,threading,fcntl,sys,json
import boot_check as b
import repeat as r
from boot_check import check,read,idle,marker,version,device,registers
def launch(d):
    check(marker(d)=='R4 default' and version(d)==['errno 32']*4,'not ROM')
    check(read(d,0x21,0,0,256)==im[:256],'unexpected SPI')
    d=r.transition(d,'SS8')
    if r.same(d)['speed']!='480':return d
    idle(d)
    check(marker(d)=='observe','SS8 marker missing')
    if r.same(d)['config']!='1':b.select(d,1)
    check(version(d)==['01','00','07','84'],'version')
    return d
def finish(d,key):
    check(len(read(d,1,36,1,1))==1,'monitor')
    n=r.transition(d,'ROM')
    if not r.sample(n,key):return n
    check(marker(n)=='R4 default' and version(n)==['errno 32']*4,'not ROM')
    b.data[key+'_spi']=b.digest_spi(n)
    check(b.data[key+'_spi']==b.expected,'SPI mismatch')
    r.log('full SPI verified',profile=key)
    return n
def run():
    d=device();r.identity=b.rd(b.path(d)/'serial')
    d=launch(d)
    if r.same(d)['speed']!='480':return
    ref=json.loads(next(b.base.glob('warm-*/test.json')).read_text())['before']['regs']
    check(registers(d)==ref and ref['1:09dc']=='03000080','unexpected baseline')
    idle(d);check(r.same(d)['config']=='1','config')
    check(d.ctrl_transfer(0x40,0x81,0x09dc,1,bytes.fromhex('80000000'),timeout=1200)==4,'short volatile transfer')
    after=registers(d,True);b.data['staged']=after
    r.log('volatile pre-boot match',delta=[k for k in ref if ref[k]!=after[k]],value=after['1:09dc'])
    check(after=={**ref,'1:09dc':'00000080'},'volatile readback')
    d=finish(d,'matched')
    if r.same(d)['speed']!='480':return
    # Restore normal runtime values through an unmodified SS8 boot, then leave in ROM.
    d=launch(d)
    if r.same(d)['speed']!='480':return
    check(registers(d)==ref,'SS8 reloaded register mismatch')
    r.log('SS8 baseline restored without register overrides')
    d=finish(d,'restored')
    b.usb.util.dispose_resources(d)
if __name__=='__main__':
    check(sys.argv[2:]==['--match-before-boot'],'explicit mode')
    im=(b.fw/'build/ss-v8/observe.offline.bin').read_bytes()
    check(b.hashlib.sha256(im.ljust(524288,bytes([255]))).hexdigest()==b.expected,'SS8 hash')
    with (b.work/'outputs/asix-108/.auto-d16.lock').open('a') as lock,open('/dev/bus/usb/002/001','rb',buffering=0) as hub:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        check(hub.read(12)[8:12]==bytes.fromhex('6b1d0300'),'root')
        b.folder=b.base/f'matched-{time.monotonic_ns()}';b.folder.mkdir(mode=0o700);print(b.folder.name,flush=True)
        time.sleep(.3)
        b.data={};done=threading.Event();th=threading.Thread(target=b.monitor,args=(done,),daemon=True);th.start()
        try:run()
        finally:done.set();th.join(2);b.persist()
