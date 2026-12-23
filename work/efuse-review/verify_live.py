"""Read exactly two eFuse records through device-recipient vendor IN 05."""
import json,usb.core
from pathlib import Path
d,=usb.core.find(find_all=True,idVendor=0xb95,idProduct=0x1790)
base=Path.home()/'efuse-capture/config1'
saved=(base/'efuse-read-1.bin').read_bytes()
assert len(saved)==640 and saved==(base/'efuse-read-2.bin').read_bytes()
def config():return d.get_active_configuration().bConfigurationValue
out=dict(configuration_before=config(),records=[])
for i in (5,6):
    block=bytes(d.ctrl_transfer(0xc0,5,16*i,0,20,timeout=1000))
    assert len(block)==20 and block==saved[20*i:20*i+20]
    out['records'].append(dict(index=i,wValue=hex(16*i),raw=block.hex(),type=block[0]&15,checksum=block[0]>>4,operation=block[1],phase=block[2],header_last=block[3],operands=[int.from_bytes(block[x:x+4],'big') for x in (4,8,12)],trailer=block[16:].hex()))
out['configuration_after']=config()
assert out['configuration_before']==out['configuration_after']
print(out)
(Path(__file__).resolve().parents[2]/'outputs/efuse-review/live.json').write_text(json.dumps(out,indent=2)+'\n')
