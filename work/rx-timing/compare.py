import json,csv,statistics as st
from collections import Counter
from pathlib import Path
out=Path(__file__).resolve().parents[2]/'outputs/rx-timing'
data=[]
for f in sorted(out.glob('run-*.json'))+sorted(out.glob('control-*.json')):
 d=json.loads(f.read_text())
 active=d['low_ns'] is not None
 valid=[(a/1e6,b/1e6,v&63) for a,b,v,e in d['samples'] if e==0 and b<=100000000]
 complete=not d['samples'][-1][-1] and d['samples'][-1][1]>=100000000
 if complete:assert d['final']==d['baseline']==d['post100']
 edges=[];prev=None
 for a,b,v in valid:
    if v!=prev:edges.append((b,v));prev=v
 visits=[t for t,v in edges if v==5]
 full=complete and [v for t,v in edges]==[5,6]*7+[5,1]
 if not active:assert edges[0][1]==1 and len(edges)==1
 data.append(dict(file=f.name,active=active,complete=complete,valid=valid,visits=visits,edges=edges,full=full,write=(d['write_ns'] or 0)/1e6,low=(d['low_ns'] or 0)/1e6))
runs=[r for r in data if r['active']]
ok=[r for r in runs if r['complete']]
full=[r for r in runs if r['full']]
assert all(r['edges'][-1][1]==1 for r in ok)
def stats(a):
 a=list(a);return {k:round(fn(a),4) for k,fn in [('min',min),('median',st.median),('mean',st.mean),('max',max)]}
summary=dict(controls=len(data)-len(runs),completed=len(ok),partial=len(runs)-len(ok),exact=len(full),observed_visit_counts=Counter(len(r['visits']) for r in ok),completed_samples=sum(len(r['valid']) for r in ok),read_duration_us=stats((b-a)*1000 for r in ok for a,b,_ in r['valid']),clear_to_set_ms=stats(r['low'] for r in ok),reassert_request_ms=stats(r['write'] for r in ok),first_observed_1_ms=stats(r['edges'][-1][0] for r in ok),full_only_interval_ms=stats(t-s for r in full for s,t in zip(r['visits'],r['visits'][1:])),full_only_visit_ms=[stats(r['visits'][i] for r in full) for i in range(8)])
print(summary)
(out/'timing.json').write_text(json.dumps(summary,indent=2)+'\n')
with (out/'comparison.csv').open('w') as f:
 w=csv.writer(f);w.writerow(['trace','kind','complete','reads_by_100ms','observed_visits','exact_sequence','initial_low_ms','write_ms','first_state_1_ms','sampled_edges_ms:state'])
 for r in data:w.writerow([r['file'],'toggle' if r['active'] else 'control',r['complete'],len(r['valid']),len(r['visits']),r['full'],r['low'],r['write'],next((t for t,v in r['edges'] if v==1),''),' '.join(f'{t:.4f}:{v}' for t,v in r['edges'])])
s=['<svg xmlns="http://www.w3.org/2000/svg" width="1120" height="615" font-family="DejaVu Sans,sans-serif"><rect width="100%" height="100%" fill="white"/>']
def text(x,y,t,size=15,color='#1c3246',bold=False):
 s.append(f'<text x="{x}" y="{y}" fill="{color}" font-size="{size}" font-weight="{700 if bold else 400}">{t}</text>')
def line(x,y,xx,yy,col,w):s.append(f'<path d="M{x} {y}L{xx} {yy}" stroke="{col}" stroke-width="{w}"/>')
text(30,38,'AX88179A   /   First 100 ms after reasserting 0x241C bit 0',25,bold=True)
text(30,68,'0x2534 low six bits   •   Each mark is a USB read completion. No missed states were filled in.',16)
colors={5:'#006e69',6:'#aec7dd',1:'#d65a23'}
for i,k in enumerate([5,6,1]):
 x=32+i*250;line(x,95,x+26,95,colors[k],7);text(x+36,100,'State '+str(k))
text(980,131,'Visits to 5',14,bold=True)
for j in range(11):
 x=110+84*j;line(x,142,x,546,'#e1e7ec',1);text(x-9,131,str(10*j),13)
for i,r in enumerate(runs):
 y=155+31*i;text(30,y+5,f'{i+1:02d}',14)
 for a,b,v in r['valid']:
    x=110+8.4*b;h=9 if v==5 else 5
    line(x,y-h,x,y+h,colors[v],3 if v==5 else 2)
 text(1004,y+5,str(len(r['visits'])),15,bold=r['full'])
 if not r['complete']:text(1025,y+5,'partial',13,'#aa320e')
text(30,575,'The three no-toggle controls stayed at state 1. Run 12 ended on a USB timeout.',15)
text(30,599,'Time is measured from completion of the reassertion request. State labels are numeric, not electrical measurements.',13)
(out/'timing.svg').write_text(''.join(s)+'</svg>')
