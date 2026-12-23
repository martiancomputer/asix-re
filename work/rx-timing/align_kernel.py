"""Extract relative event times only. Never copy raw kernel messages into outputs."""
import json,re,sys,statistics
from pathlib import Path
from decimal import Decimal

d=Path(__file__).resolve().parents[2]/'outputs/rx-termination'
r=json.loads((d/'capture-l2iryxbw/gate-retry-0.json').read_text())
origin=r['origin_ns']
events={}
times=[]
pending=None
timeouts=[]
for line in Path(sys.argv[1]).read_text().splitlines():
    m=re.search(r'^\[\s*([0-9.]+)\].*?\b(usb [12]-1|cdc_ncm [12]-1:2\.0)(?: \w+)?: (.*)',line)
    if not m:continue
    ns=int(Decimal(m[1])*10**9)
    key=m[2];msg=m[3]
    if key=='usb 1-1':
        if msg.startswith('new high-speed'):pending=ns
        if msg.startswith('New USB device found'):
            if 'idVendor=0b95, idProduct=1790' in msg and pending is not None:
                times.append((pending,ns))
            pending=None
        if msg.startswith('USB disconnect'):pending=None
        if msg.endswith('ret -110'):timeouts.append(ns)
    if ns<origin:continue
    for dev,prefix,name in (
        ('usb 1-1','usbfs: USBDEVFS_CONTROL failed','hs_control_failed'),
        ('usb 1-1','USB disconnect','hs_disconnect'),
        ('usb 2-1','new SuperSpeed USB','ss_announcement'),
        ('usb 2-1','New USB device found, idVendor=0b95, idProduct=1790','ss_identified'),
        ('usb 2-1','Int endpoint with wBytesPerInterval','interrupt_endpoint_adjusted'),
        ('cdc_ncm 2-1:2.0',"register 'cdc_ncm'",'ss_driver_registered'),
        ('usb 2-1','USB disconnect','ss_disconnect')):
        if key==dev and msg.startswith(prefix):events.setdefault(name,ns)
before=max(row for row in times if row[1]<origin)
durations=[round((b-a)/1e6,3) for a,b in times]
other=[(b-a)/1e6 for a,b in times if (a,b)!=before]
deltas={k:round((v-origin)/1e6,6) for k,v in events.items()}
assert 0<deltas['hs_control_failed']<deltas['hs_disconnect']<deltas['ss_announcement']<deltas['ss_identified']<deltas['interrupt_endpoint_adjusted']<deltas['ss_driver_registered']
matched=[]
for f in d.glob('*2414-*/trial-*.json'):
    try:tr=json.loads(f.read_text())
    except json.JSONDecodeError:continue
    if 'errno 110' not in tr.get('error',''):continue
    dt=[(v-tr['origin_ns'])/1e6 for v in timeouts if 0<v-tr['origin_ns']<1_000_000_000]
    if len(dt)==1:matched.append([round((tr['reads'][-1][2]-tr['origin_ns'])/1e6,4),round(dt[0],4)])
result=dict(origin='completion of the 0x241C reassert transfer',relative_ms=deltas,
            ss_announced_to_disconnect_s=round((events['ss_disconnect']-events['ss_announcement'])/1e9,6),
            announcement_to_identity_ms=dict(samples=len(times),successful_attachment=round((before[1]-before[0])/1e6,3),
                median=statistics.median(durations),other_max=round(max(other),3),latest=durations[-1]),
            hs_identity_to_write_s=round((origin-before[1])/1e9,6),
            matched_timeout_last_read_and_kernel_error_ms=sorted(matched))
print(json.dumps(result,indent=1))
(d/'kernel-timeline.json').write_text(json.dumps(result,indent=2)+'\n')
