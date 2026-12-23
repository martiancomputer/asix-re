"""Verify the same unit's negotiated speed and bulk configuration without any USB transfers."""
from pathlib import Path
import time,json
base=Path('/sys/bus/usb/devices')
def get(p):
    try:return p.read_text().strip()
    except OSError:return ''
def sample():
    for bus in (2,1):
        p=base/f'{bus}-1'
        if (get(p/'idVendor'),get(p/'idProduct'),get(p/'bcdDevice'))!=('0b95','1790','0200'):continue
        num=get(p/'devnum')
        row=dict(speed=get(p/'speed'),version=get(p/'version'),configuration=get(p/'bConfigurationValue'),drivers=sorted(f.resolve().name for f in p.glob('*/driver')),bulk=sorted(get(e/'wMaxPacketSize') for e in p.glob('*/ep_*') if get(e/'type')=='Bulk'))
        if num and num==get(p/'devnum'):return (bus,num,get(p/'serial')),row
    return None,None
def emit(event,**kw):print(json.dumps(dict(time=round(time.monotonic()-start,3),event=event,**kw)),flush=True)
start=time.monotonic()
identity,initial=sample()
if not identity or not identity[2]:raise SystemExit('Missing reference')
last=None;since=None;heartbeat=start
while time.monotonic()-start<3000:
    key,row=sample()
    if key and key[2]!=identity[2]:key,row=None,None
    now=time.monotonic()
    if (key,row)!=last:
        last=(key,row);since=now;emit('link',state=row)
    if key and key[0]==2 and row['speed']=='5000' and row['version'].startswith('3.') and row['bulk']==['0400','0400'] and row['drivers'] and now-since>=10:
        emit('verified SuperSpeed',state=row,stable_s=round(now-since,2));break
    if now-heartbeat>=20:emit('watching',state=row);heartbeat=now
    time.sleep(.1)
