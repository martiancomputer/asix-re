"""Bracket fallback in historical captures. No new sampling."""
from pathlib import Path
import json,csv
base=Path(__file__).resolve().parents[2]/'outputs'
with (base/'edge-trace/hardware.csv').open('w') as f:
 w=csv.writer(f);w.writerow('trace first_state1_us address count distinct last_before_us first_after_us'.split())
 for number,p in enumerate(sorted((base/'phy-path').glob('volatile-*.jsonl')),1):
    records=[json.loads(x) for x in p.read_text().splitlines()]
    rows=next(e['rows'] for e in records if e['event']=='samples')
    edge=next(t for t,k,v in rows if k=='0x2534' and int(v,16)&63==1)
    for a in (0x3e10,0x3e14,0x3e50):
        z=[(t,v) for t,k,v in rows if int(k,16)==a]
        w.writerow([f"run-{number}",edge,hex(a),len(z),' '.join(sorted(set(v for t,v in z))),max(t for t,v in z if t<edge),min(t for t,v in z if t>=edge)])
