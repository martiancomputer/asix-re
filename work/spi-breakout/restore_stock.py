"""P25Q40 external SPI restore. Only a matching D47 source can enter the write path."""
from pathlib import Path
from hashlib import sha256
import binascii, struct, os, time, tempfile, sys, fcntl

root=Path(__file__).resolve().parents[2]
out=root/'outputs/spi-breakout'
original=Path.cwd()/'firmware-reconstruction/outputs/ax88179a-spi-backup.bin'
stock_hash='90df46d7566bf4fc878fe85f26ce9018c16e5a9a60acca9051e86e0df68d2bad'
d47_hash='8f55c1249b2d2ab54c5dd492769c0273ae4eecff5ab80e3c13014397d819485e'
CAP=524288
SECTOR=4096
PAGE=256
END=79872
ID=bytes.fromhex('856013')
def digest(blob):return sha256(blob).hexdigest()
def require(cond,msg):
    if not cond:raise RuntimeError(msg)
def validate(b):
    require(len(b)==CAP and b[:4]==bytes.fromhex('5aa50100'),'size or magic')
    off,n,checksum=struct.unpack_from('>IIH',b,4)
    require((off,n)==(512,78955),'layout mismatch')
    require(sum(struct.unpack_from('>10H',b))==65535,'header checksum')
    require(binascii.crc_hqx(b[off:off+n],0)==checksum,'payload CRC')
def stock():
    b=original.read_bytes()
    require(digest(b)==stock_hash,'wrong stock file')
    validate(b)
    require(b[512:512+78955]==(root/'work/compare/v7.bin').read_bytes(),'stock payload mismatch')
    return b
def plan(a,b,target):
    require(a==b,'independent reads differ')
    require(digest(target)==stock_hash,'unexpected target')
    validate(target);validate(a)
    if a==target:return []
    require(digest(a[:END])==d47_hash,'unexpected source, no writes permitted')
    require(a[END:]==target[END:],'different data outside firmware')
    return [i for i in reversed(range(0,CAP,SECTOR)) if a[i:i+SECTOR]!=target[i:i+SECTOR]]
def check_bus(b):
    require(all(b.cmd(2)==ID for _ in range(5)),'JEDEC mismatch')
    status=b.cmd(3)
    require(len(status)==1 and status[0]&0x7f==0,'flash busy, protected or unstable')
def save(path,data):
    with path.open('xb') as f:
        f.write(data);f.flush();os.fsync(f.fileno())
    require(path.read_bytes()==data,'disk verification failed')
def dump(b,path,reverse=False):
    check_bus(b)
    blob=bytearray(CAP)
    order=list(range(0,CAP,SECTOR))
    if reverse:order.reverse()
    for n,addr in enumerate(order):
        data=b.read(addr,SECTOR)
        require(len(data)==SECTOR,'short read')
        blob[addr:addr+SECTOR]=data
        if (n+1)%16==0:
            check_bus(b)
            print(path.name,n+1,'of 128 sectors',flush=True)
    save(path,blob)
    print(path.name,digest(blob),flush=True)
    return bytes(blob)
def program(b,old,target,offsets):
    require(offsets==plan(old,old,target),'wrong edit plan')
    for addr in offsets:
        check_bus(b)
        before=old[addr:addr+SECTOR]
        after=target[addr:addr+SECTOR]
        require(b.read(addr,SECTOR)==before,'changed since backup')
        erase=any((x & y)!=y for x,y in zip(before,after))
        if erase:
            b.write_op(9,addr)
            before=b'\xff'*SECTOR
            require(b.read(addr,SECTOR)==before,'erase verification failed')
        for off in reversed(range(0,SECTOR,PAGE)):
            page=after[off:off+PAGE]
            if page!=before[off:off+PAGE]:
                b.write_op(8,addr+off,page)
        require(b.read(addr,SECTOR)==after,'sector verification failed')
        print(f'verified 0x{addr:05x}',flush=True)
def live(commit):
    from bridge import Bridge
    os.umask(0o077)
    target=stock()
    with (out/'.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        b=Bridge()
        try:
            require(b.dev.bcdDevice==0x0105 and b.dev.bus==1 and b.dev.port_numbers==(1,),'programmer mismatch')
            b.cmd(1,14);b.cmd(12)
            check_bus(b)
            dest=Path(tempfile.mkdtemp(dir=out,prefix='P25Q40-'))
            print(dest.name,flush=True)
            a=dump(b,dest/'before-1.bin')
            b.cmd(5);time.sleep(.1);b.cmd(1,14)
            other=dump(b,dest/'before-2.bin',True)
            offsets=plan(a,other,target)
            save(dest/'stock.bin',target)
            print('Changed sectors',len(offsets),'target',digest(target),flush=True)
            if not commit or not offsets:return
            program(b,a,target,offsets)
            b.cmd(5);time.sleep(.2);b.cmd(1,14)
            v=dump(b,dest/'readback.bin')
            require(v==target,'full readback mismatch')
            validate(v);print('Verified entire stock flash')
        finally:b.close()
if __name__=='__main__':
    if sys.argv[1:] not in (['--backup'],['--restore-stock']):raise SystemExit('explicit --backup or --restore-stock required')
    live(sys.argv[1]=='--restore-stock')
