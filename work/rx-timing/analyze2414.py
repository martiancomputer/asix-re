"""Summarize only observed values. Missing samples are not counted as attempts."""
import csv,json,statistics as st, sys
from collections import Counter
from pathlib import Path

def summarize(folder):
    result=[]
    for path in folder.glob('trial-*.json'):
        try:r=json.loads(path.read_text())
        except json.JSONDecodeError:continue
        start=r.get('origin_ns')
        if start is None:continue
        words=[];states=[];low=[];last_zero=None
        for phase,a,b,k,v in r['reads']:
            tm=(b-start)/1e6
            if k=='2414':
                if phase=='low':low.append(v)
                if phase=='window' and not v&256:last_zero=tm
                if not words or words[-1][1]!=v:words.append((tm,v))
            if k=='2534' and phase=='window' and (not states or states[-1][1]!=v&63):
                states.append((tm,v&63))
        t8=next((tm for tm,v in words if tm>=0 and v&256),None)
        t1=next((tm for tm,v in states if v==1),None)
        fields=dict(session=folder.name,attempt=r['attempt'],origin_ns=start,hold_ms=r['hold_ns']/1e6,
            complete=r.get('complete',False),error=r.get('error',''),zero_while_low=bool(low) and set(low)=={0},
            writes_verified=[(v,rc) for a,b,v,rc in r['writes']]==[(0,0),(1,0)],
            baseline_match=(r['before']==r.get('after')) if 'after' in r else None,
            last_bit8_clear_ms=last_zero,first_bit8_set_ms=t8,first_state1_ms=t1,
            difference_ms=round(t8-t1,6) if t8!=None and t1!=None else None,
            words=' '.join(f'{v:03x}' for tm,v in words),states=' '.join(str(v) for tm,v in states))
        fields.update({f'count{i}_ms':next((tm for tm,v in words if tm>=0 and v==i),None) for i in range(1,9)})
        result.append(fields)
    return result

def main():
    out=Path(__file__).resolve().parents[2]/'outputs/rx-termination'
    trials=sorted([r for folder in (map(Path,sys.argv[1:]) if len(sys.argv)>1 else out.glob('*2414-*')) for r in summarize(folder)],key=lambda r:r['origin_ns'])
    with (out/'bit2414.csv').open('w') as f:
        w=csv.DictWriter(f,fieldnames=trials[0].keys());w.writeheader();w.writerows(trials)
    complete=[r for r in trials if r['complete']]
    print('total',len(trials),'complete',len(complete),'writes_ok',sum(r['writes_verified'] for r in trials),
          'matched',sum(r['baseline_match'] for r in complete),'cleared',sum(r['zero_while_low'] for r in trials))
    print(Counter((r['words'],r['error']) for r in trials).most_common(10))
    for k in [f'count{i}_ms' for i in range(1,9)]+['first_bit8_set_ms','first_state1_ms','difference_ms']:
        a=[r[k] for r in complete if r[k] is not None]
        if a:print(k,len(a),round(min(a),4),round(st.median(a),4),round(max(a),4))
    print('ordering',Counter('bit8 first' if r['difference_ms']<0 else 'state first' for r in complete if r['difference_ms']!=None))
if __name__=='__main__':main()
