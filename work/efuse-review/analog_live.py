"""Only vendor IN reads of the requested fields and previously observed status words."""
import usb.core, json, time,os
from pathlib import Path
os.umask(0o077)
p=Path('/sys/bus/usb/devices/1-1')
def attr(k):return (p/k).read_text().strip()
def state():return {k:attr(k) for k in ('bConfigurationValue','speed','idVendor','idProduct')}
before=state()
if before!={'bConfigurationValue':'2','speed':'480','idVendor':'0b95','idProduct':'1790'}:raise RuntimeError('target changed')
d,=usb.core.find(find_all=True,idVendor=0xb95,idProduct=0x1790)
if d.port_numbers!=(1,) or d.bus!=1 or d.address!=int(attr('devnum')):raise RuntimeError('target changed')
regs=[(1,k) for k in (0x304,0x910,0x914,0xb00,0xb1c,0x9dc)]+[(0,k) for k in (0x3e10,0x3e14,0x241c,0x2534)]
samples=[]
for j in range(8):
    row={}
    for index,reg in (regs if j%2==0 else regs[::-1]):
        val=bytes(d.ctrl_transfer(0xc0,0x81,reg,index,4,timeout=1000))
        if len(val)!=4:raise RuntimeError('short read')
        row[f'{index}:{reg:04X}']=val.hex()
    samples.append(row)
    time.sleep(.20)
after=state()
results={'before':before,'after':after,'wire_order':samples,'little_endian_unique':{k:sorted({bytes.fromhex(r[k])[::-1].hex() for r in samples}) for k in row}}
print(before,after,results['little_endian_unique'])
(Path(__file__).resolve().parents[2]/'outputs/efuse-review/analog-live.json').write_text(json.dumps(results,indent=2)+'\n')
