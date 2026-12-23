"""Passive port observer. Records port attributes only and never opens a USB handle."""
from pathlib import Path
import json,sys,time
from termination import has_ss,ss
d=Path(sys.argv[1])
hs=ss.parent/'1-1'
def status(p):
    try:
        if [(p/k).read_text().strip() for k in ('idVendor','idProduct')]!=['0b95','1790']:return 'other'
        return (p/'speed').read_text().strip()
    except OSError:return 'absent'
last=None
with (d/'ports.jsonl').open('x') as f:
    while True:
        pair=status(hs),status(ss)
        if pair!=last:
            event={'ns':time.monotonic_ns(),'hs':pair[0],'ss':pair[1]}
            if pair[1]=='5000':
                try:event['connected_ms']=int((ss/'power/connected_duration').read_text())
                except OSError:pass
            print(json.dumps(event),file=f,flush=True);print(event,flush=True)
            last=pair
        if has_ss() or (d/'stop.json').exists():break
        time.sleep(.005)
