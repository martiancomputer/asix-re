"""USB IN only, no driver or configuration changes. Compare in memory, suppress identifiers."""
from pathlib import Path
import usb.core,time,json
from hashlib import sha256
out=Path(__file__).resolve().parents[2]/'outputs/efuse-review'
d,=usb.core.find(find_all=True,idVendor=0x0b95,idProduct=0x1790)
def rd(cmd,value,index,size):
    r=bytes(d.ctrl_transfer(0xc0,cmd,value,index,size,timeout=1200))
    if len(r)!=size:raise RuntimeError('short reply')
    return r
def state():return dict(configuration=d.get_active_configuration().bConfigurationValue,speed=Path(f'/sys/bus/usb/devices/{d.bus}-{d.port_number}/speed').read_text().strip())
s=state()
base=Path.home()/'efuse-capture/config1'
a=(base/'efuse-read-1.bin').read_bytes()
assert (base/'efuse-read-2.bin').read_bytes()==a and len(a)==640
results={'before':s,'efuse_matches':[],'snapshots':[]}
for i in range(2):
    live=b''.join(rd(5,n*16,0,20) for n in range(32))
    results['efuse_matches'].append([j for j in range(32) if live[j*20:j*20+20]==a[j*20:j*20+20]])
    if live!=a:raise RuntimeError('record mismatch, review')
    row={'pbus_18c8':rd(0x10,0x18c8,0,4)[::-1].hex()}
    for bank,addrs in [(0,[0x241c,0x2534,0x1800,0x3404,0x3e10,0x3e14]),(1,[0x304,0x910,0x914,0xb00,0xb1c,0x9dc])]:
        for addr in addrs:
            try:row[f'index{bank}_{addr:04x}']=rd(0x81,addr,bank,4)[::-1].hex()
            except usb.core.USBError as exc:
                row[f'index{bank}_{addr:04x}']=str(exc);break
    results['snapshots'].append(row)
    time.sleep(.15)
results['after']=state()
results['nonempty']=[n for n in range(32) if any(a[n*20:n*20+20])]
print('Matched counts',[len(v) for v in results['efuse_matches']],results['nonempty'])
print(results['snapshots'],s,results['after'])
(out/'flags-live.json').write_text(json.dumps(results,indent=2)+'\n')
