"""Verify the two distinct SS observations and the last preceding retry."""
from pathlib import Path
import json,os
os.umask(0o077)
d=Path(__file__).resolve().parents[2]/'outputs/rx-termination'
cold=[json.loads(l) for l in (d/'cold-207649885119231.jsonl').read_text().splitlines()]
old=json.loads((d/'ss-206207689407725.json').read_text())
new=json.loads((d/'ss-207895840648845.json').read_text())
p=Path('/sys/bus/usb/devices/2-1')
assert new['initial']==new['final'] and new['final']['speed']=='5000' and cold[-1]['superspeed']
assert len(old['reads'][0])==25 and all(r==old['reads'][0] for r in new['reads']+old['reads'])
last=max(w[1] for f in d.glob('*2414-*/trial-*.json') for w in json.loads(f.read_text())['writes'] if w[1]<new['start'])
assert last < cold[-2]['time_ns'] < cold[-1]['time_ns'] < new['start']
assert not Path('/sys/bus/usb/devices/1-1').exists()
stat={'last_pulse_before_superspeed_s':round((cold[-1]['time_ns']-last)/1e9,6),'matched_words':len(old['reads'][0]),'new_snapshots':len(new['reads']),'speed_mbps':int((p/'speed').read_text()),'usb_version':(p/'version').read_text().strip(),'bulk_max_bytes':[int((a/'wMaxPacketSize').read_text(),16) for a in p.glob('*/ep_*') if (a/'type').read_text().strip()=='Bulk'],'connected_ms':int((p/'power/connected_duration').read_text())}
assert stat['speed_mbps']==5000 and stat['bulk_max_bytes']==[1024,1024]
print(stat)
dest=d/'cold-ss-verification.json'
if not dest.exists():dest.write_text(json.dumps(stat,indent=2)+'\n')
