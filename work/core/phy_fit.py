"""Estimate retry timing on old register traces. Check against later sessions."""
from pathlib import Path
import statistics,csv,json,collections
from chip import root
from phy import Phy,LinkInput
out=root/'outputs/phy-machine'
data=root/'outputs/rx-termination'
def load():
 rows=[r for r in csv.DictReader((data/'bit2414.csv').open()) if r['complete']=='True']
 slots=[statistics.median(float(r[f'count{i}_ms']) for r in rows if r[f'count{i}_ms']) for i in range(1,9)]
 dt=statistics.median(b-a for a,b in zip(slots[1:6],slots[2:7]))
 edge=statistics.median(float(r['first_state1_ms']) for r in rows)
 return dict(complete=len(rows),count8=sum(bool(r['count8_ms']) for r in rows),first_counter_ms=slots,period_us=round(1000*dt),fallback_us=round(1000*edge))
def fit():
 m=load()
 summary=[]
 for f in ['experiment-g.log','experiment-h.log','experiment-i-OGbFnGM9.log','experiment-j-FUJZwIru.log']:
    series=collections.defaultdict(list);j=1
    for line in (data/'refitted/old-scheme'/f).open():
        s=line.split()
        if len(s)<5:continue
        if s[1]=='TRIAL':j=int(s[2])
        if s[1]=='TRACE_us' and s[3] in ('0x2414','0x2534'):
            series[j].append((int(s[2]),int(s[3],16),int(s[4],16)))
    for j,obs in series.items():
        mem=[collections.defaultdict(int),collections.defaultdict(int)]
        mem[0][0x2534]=0x3fff0101
        p=Phy(mem,{0x1920:0x2a760},LinkInput(None,'miss'),period=m['period_us'],fallback=m['fallback_us'])
        p.control(0,'ctl',0x241c,1)
        ctr=state=None;errors=total=0;state_err=state_total=0
        for t,k,v in obs:
            pred=p.read(t,k)
            if k==0x2414:
                if ctr is None and v&256:ctr=t
                if t<92000:errors+=((pred&1023)!=(v&1023));total+=1
            else:
                if state is None and v&63==1:state=t
                if t<92000:state_err+=((pred&63)!=(v&63));state_total+=1
        summary.append(dict(session=f[11],trial=j,first_100_us=ctr,first_1_us=state,
                predicted_us=m['fallback_us'],delta_us=None if state is None else state-m['fallback_us'],
                counter_n=total,counter_errors=errors,state_n=state_total,state_errors=state_err))
 with (out/'held-out.csv').open('w') as fp:
    w=csv.DictWriter(fp,list(summary[0]));w.writeheader();w.writerows(summary)
 diffs=[abs(r['delta_us']) for r in summary if r['delta_us'] is not None]
 m.update(trials=len(summary),fallback_observed=len(diffs),median_absolute_difference_us=statistics.median(diffs),maximum_absolute_difference_us=max(diffs))
 for k in ('counter','state'):
    n=sum(r[k+'_n'] for r in summary);bad=sum(r[k+'_errors'] for r in summary)
    m[k+'_match']=[n-bad,n]
 print(m)
 (out/'fit.json').write_text(json.dumps(m,indent=2)+'\n')
if __name__=='__main__':fit()
