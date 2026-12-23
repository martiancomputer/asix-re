"""Only upgrade a verified SS2 Observe device to the reviewed SS2 One-shot."""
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
    from read_ss_v2 import decode
    images=fw/'build/ss-v2'
    image=(images/'once.offline.bin').read_bytes()
    check(sha(image)=='c714150ee2d94962dea8606c4444f70595908568e35f8f7ea4947d8b09764bb6','unexpected target')
    check(len(image)==79872 and struct.unpack_from('>IIH',image,4)==(512,78955,binascii.crc_hqx(image[512:79467],0)) and sum(struct.unpack_from('>10H',image))==65535,'image integrity')
    target=image.ljust(524288,b'\xff')
    prior=(images/'observe.offline.bin').read_bytes().ljust(524288,b'\xff')
    check(sha(prior)=='925e86c5169b6a89c55c095a0894fee107fd0a9d796eb81e26aa0010a0a31f5e','unexpected source')
    stock,=(spi.out/'spi-breakout').glob('P25*/stock.bin')
    original=stock.read_bytes()
    check(sha(original)=='90df46d7566bf4fc878fe85f26ce9018c16e5a9a60acca9051e86e0df68d2bad','bad rescue image')
    check(all(stock.with_name(n).read_bytes()==original for n in ['readback.bin','readback-mode3.bin']),'bad rescue copy')
    check(any(p.read_bytes()==prior and p.with_name('before.bin').read_bytes()==original for p in spi.here.glob('*/verified.bin')),'prior readback')
    d=u.device()
    check(d and u.speed(d)==480 and u.cfg(d)==2,'expected HS NCM')
    state=decode(bytes(d.ctrl_transfer(128,6,772,1033,36)))
    check(state['profile']=='observe','wrong running firmware')
    u.event('runtime verified',state=state,target=sha(image),full=sha(target))
    idle_and_detach(d)
    d.set_configuration(1);time.sleep(2)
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
        u.event('two matching Observe reads')
        check(not u.stopping,'cancelled before erase')
        try:
            result=spi.write(rom,target)
            second=spi.dump(rom)
            check(result==second==target,'second readback failed')
        except Exception:
            u.event('write error, restoring verified Observe')
            u.idle(rom)
            check(spi.write(rom,before)==before,'restore failed')
            u.event('Observe restored')
            raise
        spi.save('verified.bin',result)
        spi.save('second.bin',second)
        u.event('One-shot fully verified, waiting for physical replug',image=sha(second[:len(image)]),rom_address=rom.address)
    finally:usb.util.dispose_resources(rom)
if __name__=='__main__':
    check(len(sys.argv)==3 and sys.argv[2]=='--one-shot','explicit One-shot required')
    spi.folder=spi.here/('once-'+str(time.monotonic_ns()));spi.folder.mkdir(mode=0o700)
    for sig in (signal.SIGINT,signal.SIGTERM,signal.SIGHUP):signal.signal(sig,u.request_stop)
    u.start=time.monotonic()
    with (spi.out/'asix-108/.auto-d16.lock').open('a') as lock,(spi.folder/'deploy.jsonl').open('x') as u.log:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        print(spi.folder.name,flush=True)
        deploy(Path(sys.argv[1]))
