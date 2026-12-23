"""JEDEC, status and header test for the SPI2 breakout. No NOR erase or program commands."""
import fcntl,struct,time,sys,os
from collections import Counter
from pathlib import Path
from bridge import Bridge,check

def main():
    if sys.argv[1:]!=['--wired']:raise SystemExit('Use --wired only after connecting the breakout to PB12 through PB15.')
    os.umask(0o077)
    out=Path(__file__).resolve().parents[2]/'outputs/spi-breakout'
    with (out/'.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        b=Bridge()
        try:
            check(b.dev.bcdDevice==0x105 and b.dev.bus==1 and b.dev.port_numbers==(1,),'unexpected programmer')
            check(b.cmd(10,data=bytes(range(48)))==bytes(range(48)),'USB echo failure')
            check(b.cmd(0)[10]==0 and b.cmd(11)[0]==0,'SPI bus not idle')
            success=True
            previous=None
            for route in (14,24,15,25):
                b.cmd(1,route)
                info=b.cmd(0)
                cr,clk=struct.unpack_from('<II',info,11)
                mode=(route&1)*3
                check(info[10]==route and (cr&0x7f)==(0x7c|mode),'SPI mode mismatch')
                check(b.cmd(11)[0]==0xa9,'pin configuration mismatch')
                print('SPI2',clk//256,'Hz, mode',mode,'pull',('up' if route<20 else 'down'),flush=True)
                if route==14:
                    print('initial ID',b.cmd(2).hex(' '),flush=True)
                    b.cmd(12)
                    time.sleep(.02)
                ids=Counter(b.cmd(2).hex() for _ in range(16))
                status=Counter(b.cmd(3).hex() for _ in range(4))
                headers=Counter(b.read(0,20).hex() for _ in range(3))
                print('IDs',dict(ids),'status',dict(status),'prefix',dict(headers),flush=True)
                current=(ids,status,headers)
                success &= ids=={'856013':16} and len(status)==len(headers)==1 and (previous is None or current==previous)
                previous=current
                b.cmd(5)
                check(b.cmd(11)[0]==0,'release failed')
            check(success,'no consistent P25Q40 response across pull settings and modes')
            print('P25Q40 responded consistently in both SPI modes.')
        finally:b.close()
if __name__=='__main__':main()
