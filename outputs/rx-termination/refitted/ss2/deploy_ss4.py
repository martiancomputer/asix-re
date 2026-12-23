"""Only upgrade a verified SS3 device to SS4."""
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
    from read_ss_v3 import decode
    images=fw/'build/ss-v3'
    image=(fw/'build/ss-v4/window.offline.bin').read_bytes()
    check(sha(image)=='aa739b942dfe7a4a70e609766820fecfb5567d296ffa54b13da6193c347bc4ae','unexpected target')
    check(len(image)==79872 and struct.unpack_from('>IIH',image,4)==(512,78955,binascii.crc_hqx(image[512:79467],0)) and sum(struct.unpack_from('>10H',image))==65535,'image integrity')
    target=image.ljust(524288,b'\xff')
    prior=(images/'hold.offline.bin').read_bytes().ljust(524288,b'\xff')
    check(sha(prior)=='3120961c973bedeb14f64fa9578e9bfc2364ec87b6bca9497bba3453583e53a1','unexpected source')
    stock,=(spi.out/'spi-breakout').glob('P25*/stock.bin')
    original=stock.read_bytes()
    check(sha(original)=='90df46d7566bf4fc878fe85f26ce9018c16e5a9a60acca9051e86e0df68d2bad','bad rescue image')
    check(all(stock.with_name(n).read_bytes()==original for n in ['readback.bin','readback-mode3.bin']),'bad rescue copy')
    check(any(p.read_bytes()==prior and p.with_name('second.bin').read_bytes()==prior for p in (spi.here.parent/'ss3').glob('hold-*/verified.bin')),'prior readback')
    d=u.device()
    check(d and u.speed(d)==480 and u.cfg(d) in (1,2),'expected HS NCM')
    state=decode(bytes(d.ctrl_transfer(128,6,772,1033,36)))
    check(state['profile']=='SS3' and state['phase']=='R','wrong running firmware')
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
        u.event('two matching SS3 reads')
        check(not u.stopping,'cancelled before erase')
        try:
            result=spi.write(rom,target)
            second=spi.dump(rom)
            check(result==second==target,'second readback failed')
        except Exception:
            u.event('write error, restoring verified SS3')
            u.idle(rom)
            check(spi.write(rom,before)==before,'restore failed')
            u.event('SS3 restored')
            raise
        spi.save('verified.bin',result)
        spi.save('second.bin',second)
        u.event('SS4 fully verified, waiting for physical replug',image=sha(second[:len(image)]),rom_address=rom.address)
    finally:usb.util.dispose_resources(rom)
if __name__=='__main__':
    check(len(sys.argv)==3 and sys.argv[2]=='--ss4','explicit SS4 required')
    spi.folder=spi.here.parent/'ss4'/('window-'+str(time.monotonic_ns()));spi.folder.mkdir(mode=0o700)
    for sig in (signal.SIGINT,signal.SIGTERM,signal.SIGHUP):signal.signal(sig,u.request_stop)
    u.start=time.monotonic()
    with (spi.out/'asix-108/.auto-d16.lock').open('a') as lock,(spi.folder/'deploy.jsonl').open('x') as u.log:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        print(spi.folder.name,flush=True)
        deploy(Path(sys.argv[1]))
