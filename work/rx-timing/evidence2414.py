"""Compare recorded controls against the original handover without touching the device."""
import csv, json, statistics
from pathlib import Path
from analyze2414 import summarize
out=Path(__file__).resolve().parents[2]/'outputs/rx-termination'
def load(f):return json.loads(f.read_text())
success=load(out/'capture-l2iryxbw/gate-retry-0.json')
end=load(out/'handover.json')
assert success['origin_ns']==end['reassert_ns'] and end['speed_mbps']==5000
assert not any(x[0]=='window' for x in success['reads'])
def selected(r):
    return [(phase,k.split(':')[-1],v) for phase,a,b,k,v in r['reads'] if phase in ('before','low') and k!='2414']
sessions=sorted((p for p in out.glob('*2414-*') if p.is_dir()),key=lambda p:p.stat().st_ctime_ns)
target=success['hold_ns']
summary=[]
for session in sessions:
    cases=summarize(session)
    if not cases:continue
    ok=[r for r in cases if r['complete']]
    exact=0
    for r in cases:
        rec=load(session/f"trial-{r['attempt']:06d}.json")
        if selected(rec)==selected(success) and rec['before']==success['base']:exact+=1
    summary.append(dict(session=session.name,pulses=len(cases),complete=len(ok),order_matches_excluding_2414=exact,
       first_word=min(cases,key=lambda r:r['origin_ns'])['words'].split()[0],
       counter8_seen=sum(r['count8_ms']!=None for r in ok),cleared_during_hold=sum(r['zero_while_low'] for r in cases),
       within_1us=sum(abs(r['hold_ms']*1e6-target)<=1000 for r in ok),
       bit8_set=sum(r['first_bit8_set_ms']!=None for r in ok),
       bit8_median_ms=round(statistics.median(r['first_bit8_set_ms'] for r in ok if r['first_bit8_set_ms']!=None),4) if any(r['first_bit8_set_ms']!=None for r in ok) else None))
summary.sort(key=lambda x:load(out/x['session']/'trial-000001.json')['origin_ns'])
with (out/'sessions.csv').open('w') as f:
    w=csv.DictWriter(f,fieldnames=summary[0].keys());w.writeheader();w.writerows(summary)
print((out/'sessions.csv').read_text())
