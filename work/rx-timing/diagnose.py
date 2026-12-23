"""Analyze only recorded time series. Host status is a separate observable."""
from pathlib import Path
from collections import Counter
from statistics import median
import csv,json
out=Path(__file__).resolve().parents[2]/'outputs/rx-timing'
results=[]
def row(f):
    r=json.loads(f.read_text());events=[]
    samples=[(a,b,v&63) for a,b,v,e in r['samples'] if e==0 and b<=100_000_000]
    for a,b,v in samples:
        if not events or v!=events[-1][2]:events.append((a,b,v))
    vs=[v for _,_,v in events];active=f.name.startswith('run')
    valid=(not r['samples'][-1][3] and r['samples'][-1][1]>=100_000_000)
    high=[b/1e6 for a,b,v in events if v==5]
    mode=r.get('peer_condition','not tracked')
    if mode=='active':mode='held awake'
    elif mode=='suspended':mode='automatic PM (started suspended)'
    if out/'xhci-check' in f.parents:mode='PORTSC paired'
    return dict(source=str(f.relative_to(out)),mode=mode,trigger=active,complete=valid,reads=len(samples),visits=vs.count(5),
      full=vs==[5,6]*7+[5,1],state_1_ms=round(events[-1][1]/1e6,4) if vs[-1]==1 and active else None,
      interval_ms=round(median([y-x for x,y in zip(high,high[1:])]),5) if len(high)==8 else None,
      states=' '.join(map(str,vs)),baseline_matched=r['baseline']==r.get('final')==r.get('post100') if valid else None,
      host_samples=r.get('host_samples'),port_states=' '.join(sorted(set(x[1] for x in r.get('observed',[])))))
for folder in (out,out/'peer-check',out/'wake-check',out/'xhci-check',*sorted((out/'xhci-check').glob('session-*'))):
    for pat in ('run-*.json','control-*.json'):
        for f in sorted(folder.glob(pat)):
            results.append(row(f))
with (out/'fault-isolation.csv').open('w') as f:
    w=csv.DictWriter(f,fieldnames=results[0].keys());w.writeheader();w.writerows(results)
for k in ('not tracked','held awake','automatic PM (started suspended)','PORTSC paired','overall'):
    subset=[r for r in results if k=='overall' or r['mode']==k]
    run=[r for r in subset if r['trigger'] and r['complete']]
    if not run:continue
    print(k,'completed',len(run),'exact',sum(r['full'] for r in run),'visits',dict(Counter(r['visits'] for r in run)),'controls',sum(not r['trigger'] for r in subset),'fallback median ms',median(r['state_1_ms'] for r in run),'all matched',all(r['baseline_matched'] for r in run))
    print('end range',min(r['state_1_ms'] for r in run),max(r['state_1_ms'] for r in run))
print('Controls:',Counter(r['states'] for r in results if not r['trigger']))
print('Host states:',Counter(r['port_states'] for r in results if r['host_samples']))
