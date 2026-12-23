"""Explicit, hash-pinned Observe-only deployment with full ROM readbacks."""
import os,sys,hashlib,fcntl,time,json,signal,subprocess,struct,binascii
from pathlib import Path
here=Path(__file__).resolve().parent
out=here.parents[2]
sys.path.insert(0,str(out/'asix-108'))
import auto_d16 as u
import usb.core,usb.util
def check(ok,msg):
    if not ok: raise RuntimeError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def save(name,data):
    p=folder/name
    with p.open('xb') as f:
        f.write(data);f.flush();os.fsync(f.fileno())
    check(p.read_bytes()==data,'disk verification failed')
    u.event(name,bytes=len(data),sha256=sha(data))
def dump(d):
    result=bytearray()
    for a in range(0,524288,256):
        b=bytes(d.ctrl_transfer(192,33,a>>16,a&65535,256,timeout=3000))
        check(len(b)==256,'short SPI read')
        result.extend(b)
    return bytes(result)
def send(d,cmd,a=0,data=b''):
    check(cmd in (34,35,36,37),'unexpected opcode')
    check(d.ctrl_transfer(64,cmd,a>>16,a&65535,data,timeout=131072)==len(data),'short OUT')
def write(d,target):
    u.idle(d)
    check(u.cfg(d) in (1,2) and not d.is_kernel_driver_active(0) and not list(u.path(d).glob('*/net/*')),'ROM not idle')
    stop=max(i for i,v in enumerate(target) if v!=255)+1
    stop=(stop+255)//256*256
    check(stop in (79616,79872),'unrecognized extent')
    for first,end in [(0,0),(512,stop),(0,512)]:
        u.event('erase' if not end else 'payload' if first else 'header',end=end)
        send(d,34)
        try:
            if not end:send(d,37)
            for i in range(first,end,256):
                send(d,36,i,target[i:i+256]);time.sleep(.01)
        finally:send(d,35)
        if end:
            result=dump(d)
            check(result==(b'\xff'*first+target[first:]),'full SPI mismatch')
            u.event('payload verified, header blank' if first else 'whole SPI verified')
    return result
def run():
    fw=Path(sys.argv[1]);im=(fw/'build/ss-v2/observe.offline.bin').read_bytes()
    check(sha(im)=='f6bce27c5ab436ea585e9d4b7d519b369cba45702f240c17f1e83593ccf812f2','wrong image')
    check(len(im)==79872 and struct.unpack_from('>IIH',im,4)==(512,78955,binascii.crc_hqx(im[512:79467],0)) and sum(struct.unpack_from('>10H',im))==65535,'integrity')
    stock,=(out/'spi-breakout').glob('P25*/stock.bin')
    old=stock.read_bytes()
    check(len(old)==524288 and sha(old)=='90df46d7566bf4fc878fe85f26ce9018c16e5a9a60acca9051e86e0df68d2bad','bad backup')
    check(all(stock.with_name(p).read_bytes()==old for p in ('readback.bin','readback-mode3.bin')),'backup verification')
    target=im.ljust(524288,b'\xff')
    d=u.device()
    check(d is not None and u.speed(d)==480 and u.cfg(d)==2,'expected R4 at HS NCM')
    check(bytes(d.ctrl_transfer(128,6,772,1033,36))==b'\x24\x03'+'Network_Interface'.encode('utf-16le'),'unexpected stock descriptor')
    nic,=u.path(d).glob('*/net/*')
    check(not subprocess.check_output(['ip','-o','addr','show','dev',nic.name]),'network in use')
    for af in ('-4','-6'):
        check(not subprocess.check_output(['ip',af,'route','show','dev',nic.name]),'network routed')
    serial=(u.path(d)/'serial').read_text().strip()
    check(serial,'no serial')
    u.event('validated Observe',digest=sha(im),full=sha(target))
    check(u.key(d)==(1,27),"wrong ROM instance")
    if d.is_kernel_driver_active(0):d.detach_kernel_driver(0)
    rom=d
    try:
        # The stock ROM has re-enumerated in NCM and accepts 0x21 there.
        # Keep the configuration unchanged, with the idle driver detached.
        check(u.key(rom)==(1,27) and u.speed(rom)==480,'expected existing ROM instance')
        u.idle(rom)
        check(not rom.is_kernel_driver_active(0) and not list(u.path(rom).glob('*/net/*')),'interface busy')
        check(bytes(rom.ctrl_transfer(192,33,0,0,256))==old[:256],'ROM header mismatch')
        before=dump(rom)
        save('before.bin',before)
        check(before==old,'live SPI differs from verified stock')
        check(dump(rom)==before,'unstable SPI')
        check(not u.stopping,'cancel before write')
        u.event('two matching stock reads')
        try:
            after=write(rom,target)
            check(after==dump(rom)==target,'second verification failed')
        except Exception:
            u.event('program failed, restoring same unit verified stock')
            u.idle(rom)
            check(write(rom,old)==old,'stock recovery failed')
            u.event('stock restored')
            raise
        save('verified.bin',after)
        check(sha(after[:len(im)])==sha(im),'image verification')
        u.event('Observe verified twice, awaiting physical power cycle',image=sha(after[:len(im)]),rom_address=rom.address)
    finally:
        usb.util.dispose_resources(rom)
if __name__=='__main__':
    check(len(sys.argv)==3 and sys.argv[2]=='--observe-only','explicit Observe required')
    folder=here/str(time.monotonic_ns());folder.mkdir(mode=0o700)
    for sig in (signal.SIGINT,signal.SIGTERM,signal.SIGHUP):signal.signal(sig,u.request_stop)
    u.start=time.monotonic()
    with (out/'asix-108/.auto-d16.lock').open('a') as lock,(folder/'deploy.jsonl').open('x') as u.log:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        print(folder.name,flush=True)
        run()
