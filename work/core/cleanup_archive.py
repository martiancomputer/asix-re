"""Audit previously captured observations. No device handles."""
from pathlib import Path
import csv,json,re,collections
d=Path(__file__).resolve().parents[2]/'outputs'
out=d/'cleanup-trace'
with (out/'markers.csv').open('w') as f:
 w=csv.writer(f);w.writerow('build observed_handles samples everSS_values class_values'.split())
 for i in (7,8,10,11):
    lines=[s for p in (d/'asix-108').glob(f'd{i}-*.log') for s in p.read_text().splitlines() if 'everSS=' in s]
    def vals(key):return sorted({re.search(key+r'=([0-9a-f]+)',s)[1] for s in lines})
    w.writerow([i,len({re.search(r'\(\d+, \d+\)',s)[0] for s in lines}),len(lines),' '.join(vals('everSS')),' '.join(vals('0772'))])
    assert vals('everSS')==['0'] and vals('0772')==['02']
with (out/'windows.csv').open('w') as f:
 w=csv.writer(f);w.writerow('profile attachment first341c cleanup_start first_assignment class first_speed speed HS_branch repeats'.split())
 for p in sorted((d/'rx-termination/refitted').glob('ss[5-8]/*/capture.jsonl')):
    n=0;found=collections.Counter()
    for s in p.read_text().splitlines():
        r=json.loads(s)
        if r['event']=='fresh ASIX':n+=1
        if r['event']!='window' or r.get('phase')!='R':continue
        e=r['events']
        found[r['profile'],n,r.get('raw_events',{}).get('first_341c',{}).get('tick_mod256',''),e['cleanup_entry'],e['first_assignment'],r['first_class'],e['first_speed'],r['first_speed_code'],e['HS_branch']]+=1
    for k,v in found.items():w.writerow([*k,v])
with (out/'fallback.csv').open('w') as f:
 keys='0:1800 0:2414 0:2534 0:3418 0:3404 0:3e50'.split()
 w=csv.writer(f);w.writerow(['capture',*keys,'stable_words'])
 for i,p in enumerate(sorted((d/'rx-termination/fallback-watch').glob('hs-*/comparison.csv'),key=lambda x:x.stat().st_mtime)):
    rows={r['register']:r for r in csv.DictReader(p.open())}
    w.writerow([i+1,*[rows[k]['hs1'] for k in keys],sum(int(r['stable'] or 0) for r in rows.values())])
