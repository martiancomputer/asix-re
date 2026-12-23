"""Reduce earlier measurements to anonymous transitions and final snapshots."""
import sys,json,csv
from pathlib import Path
from collections import Counter
p=Path(sys.argv[1])
groups=Counter()
for row in csv.DictReader((p/'bit2414.csv').open()):
    if row['complete']!='True':continue
    data=json.loads((p/row['session']/('trial-%06d.json'%int(row['attempt']))).read_text())
    seq=[]
    count=None
    for window,_,_,reg,value in data['reads']:
        if window!='window':continue
        if reg=='2414':count=value
        elif reg=='2534' and count is not None:
            if not seq or seq[-1]!=(count,value):seq.append((count,value))
            count=None
    after=tuple(int(data['after'][k],16) for k in ('1800','241c','2534'))
    assert data['complete'] and seq
    groups[tuple(seq),after]+=1
out=Path(__file__).resolve().parents[1]/'tests/ss_v2_captures.json'
out.write_text(json.dumps([[n,s,a] for (s,a),n in sorted(groups.items())],separators=(',',':'))+'\n')
print(sum(groups.values()),'complete captures,',len(groups),'unique sequences')
