"""Independent mode 3 / pull-down full read verification. No erase or program commands."""
import sys,fcntl,os,struct
from bridge import Bridge
from restore_stock import check_bus,dump,require,validate,digest,stock,out

def verify(dest):
    os.umask(0o077)
    expected=stock()
    require(dest.parent==out and dest.is_dir(),'expected existing restoration directory')
    target=dest/'readback-mode3.bin'
    require(not target.exists(),'readback already exists')
    with (out/'.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        b=Bridge()
        try:
            require(b.dev.bcdDevice==0x0105 and b.dev.bus==1 and b.dev.port_numbers==(1,),'programmer mismatch')
            b.cmd(1,25)
            info=b.cmd(0)
            require(info[10]==25 and struct.unpack_from('<I',info,11)[0]&3==3,'unexpected mode')
            check_bus(b)
            print('JEDEC',b.cmd(2).hex(' '),'status',b.cmd(3).hex(),'mode 3, pull-down',flush=True)
            data=dump(b,target,True)
            print('Status after final read',b.cmd(3).hex())
            b.cmd(5)
            require(b.cmd(0)[10]==0 and b.cmd(11)[0]==0,'pins still active')
        finally:
            b.close()
    require(data==expected,'mode 3 readback differs')
    validate(data)
    print('Independent 512 KiB verification passed, SPI pins released',digest(data))
if __name__=='__main__':verify(out/sys.argv[1])
