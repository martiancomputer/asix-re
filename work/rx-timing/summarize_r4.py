"""Generate the bench table from actual R4 trials only."""
import csv,json
from pathlib import Path
base=Path(__file__).resolve().parents[2]/'outputs/rx-termination/refitted'
events={237601731424790:237601731923000,237690182909076:237690183405000}
rows=[]
for f in [*base.glob('bounded-*.json'),*base.glob('matrix-*.json')]:
 data=json.loads(f.read_text())
 for r in data['tests']:
    writes=r.get('writes',[])
    if not writes:continue
    def fields(phase):
        return [r.get(phase,{}).get(k,'') for k in ('1:0b1c','1:09dc','0:241c','0:2414','0:2534','0:1800')]
    gate=[w for w in writes if w[2]=='0:241c']
    assert all(w[2] in ('0:241c','1:09dc','1:0b1c') and w[-1]==4 for w in writes)
    start=gate[-1][1] if gate else 0
    delta=(events[start]-start)/1000 if start in events else ''
    assert not r.get('match') or all(r['restored'][a]==r['before'][a] for a in ('1:0b1c','1:09dc','0:241c'))
    rows.append((writes[0][0],[r['profile'],f.name,r.get('hold_ms',''),delta,*fields('configured')[:2],*fields('settled'),r.get('reconnected',''),r.get('ss_speed',''),r.get('usb_error',''),r.get('match',''),r.get('before')==r.get('restored') if r.get('restored') else '']))
with (base/'volatile-results.csv').open('w') as handle:
 w=csv.writer(handle)
 w.writerow('profile source hold_ms kernel_disconnect_us configured_B1C configured_9DC settled_B1C settled_9DC gate count state speed_word new_address ss_mbps usb_error baseline_verified exact_25_match'.split())
 w.writerows(r for _,r in sorted(rows))
print((base/'volatile-results.csv').read_text())
