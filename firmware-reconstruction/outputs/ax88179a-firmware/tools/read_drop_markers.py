"""Read only USB string descriptor 4. Do not change driver or configuration."""
from drop_markers import decode
import sys,json
def main():
    import usb.core,usb.util
    d,=usb.core.find(find_all=True,idVendor=0xb95,idProduct=0x1790)
    if d.bcdDevice!=512 or d.port_numbers!=(1,) or d.bus not in (1,2):raise ValueError('wrong unit')
    try:
        b=bytes(d.ctrl_transfer(0x80,6,0x304,0x409,255,timeout=1000))
        print(json.dumps(decode(b),indent=2))
    finally:usb.util.dispose_resources(d)
if __name__=='__main__':
    if sys.argv[1:]!=['--read']:raise SystemExit('explicit --read required')
    main()
