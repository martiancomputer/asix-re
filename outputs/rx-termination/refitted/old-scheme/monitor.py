"""USB sysfs observation only."""
import time,json
from pathlib import Path
base=Path('/sys/bus/usb/devices')
start=time.monotonic()
def rd(p):
    try:return p.read_text().strip()
    except OSError:return ''
def sample(i):
    hub=base/f'usb{i}';port=hub/f'{i}-0:1.0/usb{i}-port1'
    p=base/f'{i}-1'
    result=dict(port=rd(port/'state'),quirks=rd(port/'quirks'),default=rd(hub/'interface_authorized_default'))
    if rd(p/'idVendor')=='0b95' and rd(p/'idProduct')=='1790':
        result.update(speed=rd(p/'speed'),cfg=rd(p/'bConfigurationValue'),number=rd(p/'devnum'),version=rd(p/'version'))
        result['interfaces']=[(x.name.split(':')[-1],rd(x/'authorized'),(x/'driver').resolve().name if (x/'driver').exists() else '-') for x in sorted(base.glob(p.name+':*'))]
        result['bulk']=sorted(rd(e/'wMaxPacketSize') for e in p.glob('*/ep_*') if rd(e/'type')=='Bulk')
    return result
last=None;beat=start
while time.monotonic()-start<3600:
    st=[sample(i) for i in (1,2)]
    now=time.monotonic()
    if st!=last or now-beat>15:
        print(json.dumps(dict(t=round(now-start,5),hs=st[0],ss=st[1])),flush=True)
        last=st;beat=now
    time.sleep(.004)
