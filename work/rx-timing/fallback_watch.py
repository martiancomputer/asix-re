"""Linux AX88179A HS capture. Only the fixed vendor IN requests below."""
import csv, ctypes, fcntl, json, os, struct, tempfile, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE.parents[1] / 'outputs/rx-termination/fallback-watch'
USB = Path('/sys/bus/usb/devices')
KEYS = ['1:0300', '1:0318', 'p:1920', 'p:18c8']
KEYS += ['0:'+x for x in '1030 1034 1800 180c 1c84 2410 2414 2418 241c 2534 253c 260c 2610 3404 3414 3418 3444 3e00 3e08 3e10 3e14 3e30 3e50 3e98'.split()]
KEYS += ['1:'+x for x in '0304 0910 0914 09dc 0b00 0b1c'.split()]

def detect():
    found = []
    for p in USB.glob('[0-9]*-*'):
        if ':' in p.name:
            continue
        def attr(name):
            return (p/name).read_text().strip()
        if (attr('idVendor'),attr('idProduct')) != ('0b95','1790'):
            continue
        if (attr('speed'),attr('bcdDevice'),attr('bConfigurationValue')) != ('480','0200','2'):
            return None
        if sorted(d.resolve().name for d in p.glob('*/driver')) != ['cdc_ncm']*2:
            return None
        found.append((int(attr('busnum')),int(attr('devnum')),p.stat().st_ino))
    return found[0] if len(found)==1 else None

def guard(target):
    if not target or detect()!=target:
        raise RuntimeError('attachment changed')

def read(fd, key):
    bank, addr = key.split(':')
    cmd, index = (16,0) if bank=='p' else (129,int(bank))
    buf = ctypes.create_string_buffer(4)
    req = bytearray(struct.pack('@BBHHHIP',0xc0,cmd,int(addr,16),index,4,800,ctypes.addressof(buf)))
    if fcntl.ioctl(fd,0xc0005500 | (len(req)<<16),req,True)!=4:
        raise RuntimeError('short transfer')
    return buf.raw

def acquire(target):
    guard(target)
    fd = os.open('/dev/bus/usb/%03d/%03d'%target[:2],os.O_RDWR)
    passes, wire = [], []
    try:
        if os.pread(fd,18,0)[8:14]!=bytes.fromhex('950b90170002'):
            raise RuntimeError('descriptor mismatch')
        for i in range(3):
            if i:
                time.sleep(.15)
            row = {}
            for key in (reversed(KEYS) if i==1 else KEYS):
                guard(target)
                t = time.monotonic_ns()
                data = read(fd,key)
                wire.append([t,time.monotonic_ns(),key,data.hex()])
                row[key] = data[::-1].hex()
            guard(target)
            if int(row['0:1800'],16)&7 != 3 or not int(row['0:2534'],16):
                raise RuntimeError('invalid HS status')
            passes.append(row)
    finally:
        os.close(fd)
    return passes,wire

def save(rows,wire):
    with (HERE/'ss_baselines.csv').open() as f:
        refs = {k:(a,b) for k,a,b in list(csv.reader(f))[1:]}
    if set(refs)!=set(KEYS):
        raise ValueError('reference table mismatch')
    dest = Path(tempfile.mkdtemp(prefix='hs-',dir=OUT))
    (dest/'dump.json').write_text(json.dumps(dict(speed=480,reads=rows,wire=wire),indent=2))
    (dest/'wire.bin').write_bytes(b''.join(bytes.fromhex(x[-1]) for x in wire))
    with (dest/'comparison.csv').open('x') as f:
        w = csv.writer(f,lineterminator='\n')
        w.writerow('register hs1 hs2 hs3 ss1 ss2 xor_ss1_hs1 xor_ss2_hs1 stable'.split())
        for key in KEYS:
            v = [r[key] for r in rows]
            delta = ['%08x'%(int(v[0],16)^int(x,16)) for x in refs[key]]
            w.writerow([key,*v,*refs[key],*delta,int(len(set(v))==1)])
    print('saved',dest.name,flush=True)

def watch():
    done = None
    failures = 0
    print('armed',flush=True)
    while True:
        try:
            target = detect()
            if target and target!=done:
                time.sleep(.8)
                guard(target)
                with (OUT.parents[1]/'efuse-review/.trial.lock').open('a') as lock:
                    fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
                    save(*acquire(target))
                done = target
                failures = 0
        except (OSError,RuntimeError) as exc:
            failures += 1
            if failures<=3 or failures%60==0:
                print(time.time(),str(exc),flush=True)
            time.sleep(min(30,failures*2))
        time.sleep(.5)

if __name__=='__main__':
    os.umask(0o077)
    OUT.mkdir(parents=True,exist_ok=True)
    (OUT.parents[1]/'efuse-review').mkdir(exist_ok=True)
    with (OUT/'.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        (OUT/'pid').write_text(str(os.getpid()))
        watch()
