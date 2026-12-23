"""Compare observed read completions against earlier complete, unpaired runs."""
import json
from pathlib import Path
from statistics import median
import subprocess
import sys
from correlate import BASE, report

session = Path(sys.argv[1]).resolve(strict=True)
data = report(session)
assert json.loads(json.dumps(data)) == json.loads((session/'paired.json').read_text())
assert data['host']['links'] == ['RxDetect'] and all(not t['host_changes'] for t in data['trials'])

def samples(r):
    return [(b/1e6,v & 63) for a,b,v,e in r['samples'] if not e and b <= 100_000_000]

def starts(rows, wanted):
    return [t for i,(t,v) in enumerate(rows) if v == wanted and (not i or rows[i-1][1] != v)]

historical = []
for folder in [BASE.parent, BASE.parent/'peer-check', BASE.parent/'wake-check']:
    for f in folder.glob('run-*.json'):
        r = json.loads(f.read_text())
        if r.get('final') != r['baseline'] or r['samples'][-1][1] < 100_000_000:
            continue
        rows = samples(r)
        if [v for i,(t,v) in enumerate(rows) if not i or rows[i-1][1] != v] == [5,6]*7+[5,1]:
            historical.append(starts(rows,5))
ref = list(map(median,zip(*historical)))
assert len(ref)==8
summary = dict(reference_count=len(historical),reference_ms=ref,trials=[])
svg=['<svg xmlns="http://www.w3.org/2000/svg" width="1160" height="482" font-family="DejaVu Sans,sans-serif"><rect width="100%" height="100%" fill="white"/>']
def label(x,y,s,size=15,color='#1c3446',weight=400,align='start'):
    svg.append(f'<text x="{x}" y="{y}" fill="{color}" font-size="{size}" font-weight="{weight}" text-anchor="{align}">{s}</text>')
def x(t):return 122+8.4*t
label(25,38,'AX88179A   /   Four retries with the host port held awake',24,weight=700)
label(25,69,'Host port     RxDetect throughout all five windows     •     No sampled transition to Polling',17,'#345a77')
colors={5:'#007660',6:'#6e8eac',1:'#b2441a'}
for i,(v,desc) in enumerate([(5,'State 5'),(6,'State 6'),(1,'State 1')]):
    label(25+i*120,104,'●  '+desc,16,colors[v],700)
label(409,104,f'Vertical guides show median state 5 times from {len(historical)} earlier complete sequences.',15)
for i,t in enumerate(ref):
    svg.append(f'<path d="M{x(t)} 144V390" stroke="#b5c4cd" stroke-dasharray="4 4"/>')
    label(x(t),136,str(i+1),14,align='middle')
label(25,136,'Slot',14)
label(1080,136,'First state 1',14,align='middle')
for index,trial in enumerate(data['trials']):
    r=json.loads((session/trial['file']).read_text())
    assert r['baseline']==r['final']==r['post100']
    rows=samples(r)
    assert all(not e for a,b,v,e in r['samples'])
    visits=starts(rows,5)
    hits=[min(range(8),key=lambda i:abs(t-ref[i]))+1 for t in visits]
    assert len(set(hits))==len(visits)
    diff=[round(t-ref[i-1],6) for t,i in zip(visits,hits)]
    end=starts(rows,1)[0] if index else None
    summary['trials'].append(dict(trial=index,observed_ms=visits,nearest_slots=hits,offset_ms=diff,
                                  first_state_1_ms=end,host_gap_bound_us=trial['max_host_gap_us']))
    y=169+51*index
    label(25,y+5,f'Retry {index}' if index else 'Control',16,weight=700)
    label(1080,y+5,f'{end:.3f} ms' if index else 'Always 1',16,align='middle')
    for t,v in sorted(rows,key=lambda pair:pair[1]==5):
        radius=5 if v==5 else 1.4
        svg.append(f'<circle cx="{x(t):.2f}" cy="{y}" r="{radius}" fill="{colors[v]}"/>')
for tick in range(0,101,10):
    label(x(tick),411,str(tick),14,align='middle')
label(540,438,'Time from the start of sampling (ms)',15,align='middle')
label(25,466,'Each point is a completed read of 0x2534[5:0]. Unobserved state 5 visits are left blank. State numbers are ASIX values.',15)
svg.append('</svg>')
(session/'slot-check.json').write_text(json.dumps(summary,indent=2)+'\n')
(session/'paired-timing.svg').write_text('\n'.join(svg))
subprocess.run(['rsvg-convert',str(session/'paired-timing.svg'),'-o',str(session/'paired-timing.png')],check=True)
print('Largest deviation from nearest reference time (ms)',max(abs(d) for row in summary['trials'] for d in row['offset_ms']))
