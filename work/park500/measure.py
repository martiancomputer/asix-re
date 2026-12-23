from pathlib import Path
import statistics as stats,csv,json,sys
path=Path(sys.argv[1])
log=list(map(json.loads,path.read_text().splitlines()))
def val(t):return int.from_bytes(bytes.fromhex(t[-1]),'little')
def mid(t):return (t[0]+t[1])/2
shots=[{k:f'{val(v):08x}' for k,v in row['reads'].items()} for row in log if 'shot' in row]
assert all(s==shots[0] for s in shots)
rows=[r for r in log if 'seq' in r]
series=[];last=None;unwrapped=0;bad=[];wraps=[];lo_sum=0
for r in rows:
 t=mid(r['a']);raw=val(r['a'])
 if last is not None:
    dt=(t-series[-1][0])/1e6
    unwrapped+=(raw-last)%65536
    lo_sum+=(val(r['l'])-series[-1][3])%256
    if raw<last:wraps.append(r['seq'])
    if abs(dt-(raw-last)%65536)>3:bad.append((r['seq'],dt,(raw-last)%65536))
 span=(val(r['b'])-raw)%65536
 agree=((val(r['l'])-raw)&255)<=span
 series.append([t,raw,unwrapped,val(r['l']),lo_sum,agree,span])
 last=raw
x=[(q[0]-series[0][0])/1e9 for q in series]
y=[q[2] for q in series]
slope,off=stats.linear_regression(x,y)
lowtime=(mid(rows[-1]['l'])-mid(rows[0]['l']))/1e9
rates=[(y[j]-y[j-100])/(x[j]-x[j-100]) for j in range(100,len(y),100)]
result=dict(sets=len(shots),registers=shots[0],samples=len(rows),seconds=x[-1],ticks=y[-1],endpoint_hz=y[-1]/x[-1],fit_hz=slope,low_hz=lo_sum/lowtime,ten_second_hz=rates,host_ms_for_500_ticks=500000/slope,wrap_at_sample=wraps,high_individual_values=sorted(set(val(r[k]) for r in rows for k in ('h','h2'))),bracket_matches=sum(q[5] for q in series),outliers_over_3ms=bad,max_sample_interval_ms=max(b-a for a,b in zip(x,x[1:]))*1000,initial=log[0],final=log[-1])
print(json.dumps(result,indent=2)[:1800])
if 'after_ms' in log[-1]:
 path.with_suffix('.summary.json').write_text(json.dumps(result,indent=2)+'\n')
 with path.with_suffix('.csv').open('w') as f:
    w=csv.writer(f);w.writerow(['elapsed_sec','pair_06_07','ticks_since_start','low_06','unwrapped_low_delta','low_in_bracket','bracket_ticks'])
    for t,q in zip(x,series):w.writerow([t,*q[1:]])
