"""Only upgrade a verified SS7 device to SS8 Observe."""
import sys,os,time,struct,binascii,signal,fcntl,subprocess
from pathlib import Path
import resume_rom as spi
from resume_rom import u,check,sha
import usb.util
os.umask(0o077)
def idle_and_detach(d):
    for nic in u.path(d).glob('*/net/*'):
        for args in [('ip','-o','addr','show'),('ip','-4','route','show'),('ip','-6','route','show')]:
            check(not subprocess.check_output([*args,'dev',nic.name]),'network in use')
    if d.is_kernel_driver_active(0):d.detach_kernel_driver(0)
    u.idle(d)
    check(not list(u.path(d).glob('*/net/*')),'network still bound')
def deploy(fw):
    sys.path.insert(0,str(fw/'tools'))
    from read_ss_v7 import decode
    images=fw/'build/ss-v7'
    image=(fw/'build/ss-v8/observe.offline.bin').read_bytes()
    check(sha(image)=='8a82251943ce774e4a078ede90d1fe00627b49e6b163b2649f8cfbc66fb566f5','unexpected target')
    check(len(image)==79872 and struct.unpack_from('>IIH',image,4)==(512,78955,binascii.crc_hqx(image[512:79467],0)) and sum(struct.unpack_from('>10H',image))==65535,'image integrity')
    from read_ss_v8 import decode as target_decode
    check(target_decode(image[0x33f:0x363])['variant']=='observe','wrong variant')
    target=image.ljust(524288,b'\xff')
    prior=(images/'startup.offline.bin').read_bytes().ljust(524288,b'\xff')
    check(sha(prior)=='d75869818f483fea8cee90f5e4c577315b71a720ebebddb0235c8aac8a8c50e2','unexpected source')
    stock,=(spi.out/'spi-breakout').glob('P25*/stock.bin')
    original=stock.read_bytes()
    check(sha(original)=='90df46d7566bf4fc878fe85f26ce9018c16e5a9a60acca9051e86e0df68d2bad','bad rescue image')
    check(all(stock.with_name(n).read_bytes()==original for n in ['readback.bin','readback-mode3.bin']),'bad rescue copy')
    check(any(p.read_bytes()==prior and p.with_name('second.bin').read_bytes()==prior for p in (spi.here.parent/'ss7').glob('startup-*/verified.bin')),'prior readback')
    d=u.device()
    check(d and u.speed(d)==480 and u.cfg(d) in (1,2),'expected HS NCM')
    state=decode(bytes(d.ctrl_transfer(128,6,772,1033,36)))
    check(state['profile']=='SS7' and state['phase']=='R','wrong running firmware')
    u.event('runtime verified',state=state,target=sha(image),full=sha(target))
    idle_and_detach(d)
    if u.cfg(d)!=1:d.set_configuration(1);time.sleep(2)
    check(u.cfg(d)==1 and bytes(d.ctrl_transfer(192,42,i,1,1)[0] for i in (253,254,255,252))==bytes.fromhex('01000784'),'unexpected R4 version')
    check(not u.stopping,'cancelled')
    rom=u.reconnect(d,True)
    try:
        check(u.cfg(rom) in (1,2) and u.speed(rom)==480,'unexpected ROM')
        idle_and_detach(rom)
        check(bytes(rom.ctrl_transfer(192,33,0,0,256))==prior[:256],'ROM header')
        before=spi.dump(rom)
        spi.save('before.bin',before)
        check(before==prior==spi.dump(rom),'unstable or wrong live image')
        u.event('two matching SS7 reads')
        check(not u.stopping,'cancelled before erase')
        try:
            result=spi.write(rom,target)
            second=spi.dump(rom)
            check(result==second==target,'second readback failed')
        except Exception:
            u.event('write error, restoring verified SS7')
            u.idle(rom)
            check(spi.write(rom,before)==before,'restore failed')
            u.event('SS7 restored')
            raise
        spi.save('verified.bin',result)
        spi.save('second.bin',second)
        u.event('SS8 Observe fully verified, waiting for physical replug',image=sha(second[:len(image)]),rom_address=rom.address)
    finally:usb.util.dispose_resources(rom)
if __name__=='__main__':
    check(len(sys.argv)==3 and sys.argv[2]=='--ss8-observe','explicit SS8 Observe required')
    spi.folder=spi.here.parent/'ss8'/('observe-'+str(time.monotonic_ns()));spi.folder.mkdir(mode=0o700)
    for sig in (signal.SIGINT,signal.SIGTERM,signal.SIGHUP):signal.signal(sig,u.request_stop)
    u.start=time.monotonic()
    with (spi.out/'asix-108/.auto-d16.lock').open('a') as lock,(spi.folder/'deploy.jsonl').open('x') as u.log:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        print(spi.folder.name,flush=True)
        deploy(Path(sys.argv[1]))
