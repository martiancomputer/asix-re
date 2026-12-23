"""Watch the two companion sysfs nodes without opening a device or claiming an interface."""
import json,os,time,sys
from pathlib import Path
os.umask(0o077)
base=Path('/sys/bus/usb/devices')
out=Path(__file__).resolve().parents[2]/'outputs/rx-termination/refitted'
def rd(p):
    try:return p.read_text().strip()
    except OSError:return ''
def snapshot():
    r=[]
    for bus in (1,2):
        root=base/f'usb{bus}'
        port=root/f'{bus}-0:1.0/usb{bus}-port1'
        d=base/f'{bus}-1'
        r.append([rd(port/'state'),rd(d/'speed'),rd(d/'bConfigurationValue'),rd(root/'power/runtime_status')])
    return r
start=time.monotonic_ns()
last=None;prev=start;gap=0;n=0
with (out/f'host-{start}.jsonl').open('x') as f:
    print(Path(f.name).name,flush=True)
    while time.monotonic_ns()-start < int(sys.argv[1])*10**9:
        cur=snapshot();ts=time.monotonic_ns();n+=1;gap=max(gap,ts-prev);prev=ts
        if last!=cur:
            print(json.dumps([ts,cur]),file=f,flush=True)
            print(round((ts-start)/1e9,4),cur,flush=True)
            last=cur
        time.sleep(.001)
    print(json.dumps(dict(count=n,end=prev,max_gap_us=gap/1000)),file=f)
