"""USB IN only. Never change configuration, claim a driver interface or reset a link."""
import os, time, fcntl, json, ctypes as C
from pathlib import Path
root=Path(__file__).resolve().parents[2]
path=Path('/sys/bus/usb/devices/2-1')
def check(ok):
    if not ok:raise RuntimeError('device identity or link changed')
def attrs():
    row={k:(path/k).read_text().strip() for k in ('idVendor','idProduct','bcdDevice','speed','bConfigurationValue','version')}
    check([row[k] for k in ('idVendor','idProduct','bcdDevice','speed','bConfigurationValue')]==['0b95','1790','0200','5000','2'])
    row['drivers']=[f.resolve().name for f in sorted(path.glob('*/driver'))]
    row['carrier']=[f.read_text().strip() for f in path.glob('*/net/*/carrier')]
    return row
regs=[(0,k) for k in (0x2534,0x241c,0x2410,0x260c,0x2610,0x1800,0x3e10,0x3e14,0x3e08,0x3e00,0x3e50,0x3404,0x180c,0x1030,0x1034,0x3414,0x1c84,0x3e30,0x2414)]+[(1,k) for k in (0x304,0x910,0x914,0xb00,0xb1c,0x9dc)]
def main():
    os.umask(0o077)
    lib=C.CDLL(str(Path(__file__).with_name('fast.so')))
    lib.read_reg.argtypes=[C.c_int]*3+[C.POINTER(C.c_uint32)]
    with (root/'outputs/efuse-review/.trial.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        row=dict(start=time.monotonic_ns(),initial=attrs(),reads=[])
        num=int((path/'devnum').read_text())
        fd=os.open(f'/dev/bus/usb/002/{num:03d}',os.O_RDWR)
        p=root/'outputs/rx-termination'/f"ss-{row['start']}.json"
        try:
            d=os.pread(fd,18,0)
            check(d[8:14]==bytes.fromhex('950b90170002') and d[3]>=3)
            row['descriptor_usb']=d[2:4][::-1].hex()
            for i in range(3):
                check(int((path/'devnum').read_text())==num)
                attrs()
                shot={}
                row['reads'].append(shot)
                for bank,adr in (regs[::-1] if i%2 else regs):
                    v=C.c_uint32()
                    rc=lib.read_reg(fd,bank,adr,C.byref(v))
                    if rc:raise RuntimeError(f'IN {adr:x}, rc={rc}')
                    shot[f'{bank}:{adr:04x}']=f'{v.value:08x}'
                print(i,shot,flush=True)
                time.sleep(.15)
            row['final']=attrs()
            print(row['final'])
        finally:
            os.close(fd)
            row['end']=time.monotonic_ns()
            with p.open('x') as out:json.dump(row,out,indent=2)
            print(p.name)
if __name__=='__main__':main()
