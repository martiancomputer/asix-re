"""USBFS vendor IN only, single validated open handle, no interface claim."""
from pathlib import Path
import ctypes as c,os,struct,fcntl,json,time
base=Path(__file__).resolve().parents[2]
p=Path('/sys/bus/usb/devices/2-1')
def get(k):return (p/k).read_text().strip()
def guard():
    if [get(k) for k in ['idVendor','idProduct','bcdDevice','devnum','speed','bConfigurationValue','version']]!=['0b95','1790','0200',num,'5000','2','3.20'] or sorted(z.resolve().name for z in p.glob('*/driver'))!=['cdc_ncm','cdc_ncm']:raise RuntimeError('attachment changed')
def ns():return time.clock_gettime_ns(time.CLOCK_MONOTONIC_RAW)
regs={'1:0300':(129,0x300,1,4),'1:0318':(129,0x318,1,4),'p:1920':(16,0x1920,0,4),'p:18c8':(16,0x18c8,0,4),'0:1800':(129,0x1800,0,4),'0:2534':(129,0x2534,0,4),'0:2414':(129,0x2414,0,4)}
clk={'pair':(1,6,2,2),'lo':(1,6,1,1),'hi':(1,7,1,1)}
def read(label):
    cmd,v,i,n=(regs|clk)[label]
    data=c.c_uint32()
    req=bytearray(struct.pack('@BBHHHIP',0xc0,cmd,v,i,n,800,c.addressof(data)))
    t=ns()
    if fcntl.ioctl(fd,0xc0005500|(len(req)<<16),req,True)!=n:raise RuntimeError('short read')
    return [t,ns(),c.string_at(c.addressof(data),n).hex()]
def store(**row):print(json.dumps(row),file=out,flush=True)
def snap(j):
    guard()
    r={k:read(k) for k in (reversed(regs) if j%2 else regs)}
    store(shot=j,reads=r)
    print('snapshot',j,{k:bytes.fromhex(v[2])[::-1].hex() for k,v in r.items()},flush=True)
def sample(j):
    guard()
    a=read('pair');h=read('hi');l=read('lo');h2=read('hi');b=read('pair')
    store(seq=j,a=a,h=h,l=l,h2=h2,b=b)
    if j%100==0:print('sample',j,a[-1],h[-1],l[-1],h2[-1],b[-1],flush=True)
if __name__=='__main__':
    os.umask(0o077)
    num=get('devnum');guard()
    dest=base/'outputs/park500/live'/f'ss-{ns()}.jsonl'
    print(dest.name,flush=True)
    with (base/'outputs/efuse-review/.trial.lock').open('a') as lock, dest.open('x') as out:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        fd=os.open('/dev/bus/usb/002/%03d'%int(num),os.O_RDWR)
        try:
            guard()
            if os.pread(fd,18,0)[8:14]!=bytes.fromhex('950b90170002'):raise RuntimeError('identity')
            store(before_ms=get('power/connected_duration'),speed=get('speed'),config=get('bConfigurationValue'))
            snap(0);snap(1);snap(2)
            start=ns()
            for j in range(681):
                time.sleep(max(0,(start+j*100000000-ns())/1e9))
                sample(j)
                if j in (100,300,500,680):snap(3+(j//200))
            guard();store(after_ms=get('power/connected_duration'),speed=get('speed'),config=get('bConfigurationValue'))
        finally:os.close(fd)
