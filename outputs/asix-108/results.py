"""Reconstruct one row per enumerated boot from local diagnostic records."""
from variants import *
import json,csv
def collect():
 rows={}
 for f in sorted([*root.glob('campaign-*.jsonl'),*root.glob('repeat-*.jsonl')],key=lambda f:f.stat().st_mtime_ns):
    addr=None
    for ln in f.read_text().splitlines():
        e=json.loads(ln)
        if e['action']=='enumerated':addr=tuple(e['addr']);speed=e['speed']
        if e['action']!='capture' or e['build']==16:continue
        n=e['build'];b=H(e['raw'])
        assert b[11]==masks[n] and b[10]==b[8]&~masks[n] and b[9]==1
        assert b[22]==(2 if b[20]&16 else 3)
        assert b[4:8:2]==str(n).encode()
        poll={0:'match',1:'timeout',255:'unobserved'}
        row=dict(build=f'D{n}',mask=hex(masks[n]),first=hex(b[8]),reread=hex(b[10]),gate=hex(b[28]),gate_count=b[29],poll_3563=poll[b[24]],poll_3595=poll[b[26]],poll_35cb=poll[b[30]],reg3404=hex(b[20]),state0772=b[22],sticky45=int(b[2]==83),Mbps=speed,sha256=sha(build(n)))
        assert addr is not None
        if addr in rows:assert rows[addr]==row
        rows[addr]=row
 return list(rows.values())
if __name__=='__main__':
 rows=collect()
 with (root/'mask-results.csv').open('w') as f:
    w=csv.DictWriter(f,fieldnames=rows[0].keys());w.writeheader();w.writerows(rows)
 from collections import Counter
 print(Counter((r['build'],r['poll_3595'],r['Mbps']) for r in rows))
