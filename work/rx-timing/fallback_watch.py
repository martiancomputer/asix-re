"""Linux AX88179A HS capture. Only the fixed vendor IN requests below."""
import hashlib, re, csv, ctypes, fcntl, json, os, struct, tempfile, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE.parents[1] / 'outputs/rx-termination/fallback-watch'
USB = Path('/sys/bus/usb/devices')
EVENTS = ['0:'+x for x in '1000 1850 1854 253c 2540 3418 341c'.split()]
REGULAR = ['1:0300', '1:0318', 'p:1920', 'p:18c8']
REGULAR += ['0:'+x for x in '1030 1034 1800 180c 1c84 2410 2414 2418 241c 2534 260c 2610 3404 3414 3444 3e00 3e08 3e10 3e14 3e30 3e50 3e98'.split()]
REGULAR += ['1:'+x for x in '0304 0910 0914 09dc 0b00 0b1c'.split()]

KEYS = EVENTS + REGULAR
PASSES = (KEYS, REGULAR[::-1], REGULAR)

def references():
    with (HERE/'ss_baselines.csv').open() as f:
        previous = {k:(a,b) for k,a,b in list(csv.reader(f))[1:]}
    data = (HERE/'ss_events.csv').read_bytes()
    pairs = list(csv.reader(data.decode('ascii').splitlines()))[1:]
    latest = dict(pairs)
    if (len(pairs)!=39 or len(latest)!=39 or set(latest)!=set(KEYS)
            or set(previous)!=set(KEYS)-{'0:1000','0:1850','0:1854','0:2540','0:341c'}
            or not all(re.fullmatch('[0-9a-f]{8}',v) for v in latest.values())
            or int(latest['0:1800'],16)&7 != 4 or int(latest['0:2534'],16)&63 != 13):
        raise ValueError('invalid SuperSpeed reference')
    return previous,latest,hashlib.sha256(data).hexdigest()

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
        for i,keys in enumerate(PASSES):
            if i:
                time.sleep(.15)
            row = {}
            for key in keys:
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

def save(rows,wire,ref):
    previous,latest,digest = ref
    if len(rows)!=3 or any(list(row)!=order for row,order in zip(rows,PASSES)):
        raise ValueError('incomplete register capture')
    expected = [(k,bytes.fromhex(v)[::-1].hex()) for row in rows for k,v in row.items()]
    if [(k,v) for _,_,k,v in wire]!=expected:
        raise ValueError('raw capture mismatch')
    dest = Path(tempfile.mkdtemp(prefix='hs-',dir=OUT))
    (dest/'dump.json').write_text(json.dumps(dict(speed=480,config=2,reads=rows,wire=wire,
        ss_reference_sha256=digest),indent=2))
    (dest/'wire.bin').write_bytes(b''.join(bytes.fromhex(x[-1]) for x in wire))
    changed = []
    with (dest/'comparison.csv').open('x') as f:
        w = csv.writer(f,lineterminator='\n')
        w.writerow('register hs1 hs2 hs3 ss1 ss2 xor_ss1_hs1 xor_ss2_hs1 stable ss5000 xor_ss5000_hs1 passes'.split())
        for key in KEYS:
            values = [r[key] for r in rows if key in r]
            prior = previous.get(key,('',''))
            def delta(v):
                return '%08x'%(int(values[0],16)^int(v,16)) if v else ''
            if latest[key]!=values[0]:
                changed.append(key)
            stable = int(len(set(values))==1) if len(values)>1 else ''
            w.writerow([key,*(r.get(key,'') for r in rows),*prior,*map(delta,prior),
                        stable,latest[key],delta(latest[key]),len(values)])
    print('saved',dest.name,'changed vs SS',len(changed),*changed,flush=True)
    return dest

def watch():
    ref = references()
    done = None
    failures = 0
    print('armed',len(KEYS),'registers, SS reference',ref[2],flush=True)
    while True:
        try:
            target = detect()
            if target and target!=done:
                time.sleep(.8)
                guard(target)
                with (OUT.parents[1]/'efuse-review/.trial.lock').open('a') as lock:
                    fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
                    save(*acquire(target),ref)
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
