"""Blank only the confirmed external SS8 Observe image. No page or fuse programming."""
import sys,fcntl,signal,time
from pathlib import Path
from deploy_ss8_observe import idle_and_detach
import resume_rom as spi
from resume_rom import u,check,sha
import usb.util
def run():
    from read_ss_v8 import decode
    factory,=(spi.out/'spi-breakout').glob('P25*/stock.bin')
    stock=factory.read_bytes()
    check(len(stock)==524288 and sha(stock)=='90df46d7566bf4fc878fe85f26ce9018c16e5a9a60acca9051e86e0df68d2bad','factory hash')
    check(all(factory.with_name(n).read_bytes()==stock for n in ('readback.bin','readback-mode3.bin')),'factory verification')
    prior=(spi.here.parent/'ss8/observe-11469982119265/verified.bin').read_bytes()
    check(sha(prior)=='f9698ad541d61ff65761fb68284e0d7f80ccb4a09bb04e3cd4812b07787941aa' and len(prior)==524288,'SS8 hash')
    d=u.device()
    check(d and u.speed(d)==480 and u.cfg(d)==2,'wrong device configuration')
    identity=(u.path(d)/'serial').read_text().strip()
    check(identity and decode(bytes(d.ctrl_transfer(128,6,772,1033,36)))['variant']=='observe','wrong runtime')
    spi.save('factory.bin',stock)
    idle_and_detach(d);d.set_configuration(1);time.sleep(2)
    check(u.cfg(d)==1 and bytes(d.ctrl_transfer(192,42,i,1,1)[0] for i in (253,254,255,252))==bytes.fromhex('01000784'),'firmware check')
    check(not u.stopping,'cancelled')
    rom=u.reconnect(d,True)
    try:
        check(u.speed(rom)==480 and u.cfg(rom) in (1,2) and (u.path(rom)/'serial').read_text().strip()==identity,'ROM identity')
        check(bytes(rom.ctrl_transfer(128,6,772,1033,36))[2:]=='Network_Interface'.encode('utf-16le'),'not ROM')
        idle_and_detach(rom)
        for name in ('before.bin','before-second.bin'):
            data=spi.dump(rom)
            spi.save(name,data)
            check(data==prior,'unexpected live SPI')
        u.idle(rom)
        check(not u.stopping and not rom.is_kernel_driver_active(0),'cancelled or active')
        u.event('external SPI erase')
        spi.send(rom,0x22)
        try:spi.send(rom,0x25)
        finally:spi.send(rom,0x23)
        time.sleep(1)
        for name in ('blank.bin','blank-second.bin'):
            data=spi.dump(rom);spi.save(name,data)
            check(data==bytes([255])*524288,'erase verification failed')
        u.event('verified twice, all bytes FF',bytes=len(data))
    finally:usb.util.dispose_resources(rom)
if __name__=='__main__':
    check(sys.argv[2:]==['--blank-external-ss8'],'explicit mode')
    sys.path.insert(0,str(Path(sys.argv[1])/'tools'))
    for sig in (signal.SIGINT,signal.SIGTERM,signal.SIGHUP):signal.signal(sig,u.request_stop)
    u.start=time.monotonic()
    spi.folder=spi.here.parent/('blank-'+str(time.monotonic_ns()));spi.folder.mkdir(mode=0o700)
    with (spi.out/'asix-108/.auto-d16.lock').open('a') as lock,(spi.folder/'erase.jsonl').open('x') as u.log:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        print(spi.folder.name,flush=True)
        run()
