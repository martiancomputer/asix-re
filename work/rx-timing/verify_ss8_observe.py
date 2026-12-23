"""Offline cross-check of SS8 Observe, older boots and in-session retries."""
import csv,json,hashlib,statistics,sys
from pathlib import Path
from collections import Counter
assert __debug__
hw=Path(__file__).resolve().parents[2]
rx=hw/'outputs/rx-termination'
fw=Path(sys.argv[1])
sys.path.insert(0,str(fw/'tools'))
from read_ss_v8 import window
def get(p):return json.loads(p.read_text())
def capture(v):
    f,=(rx/'refitted'/v).glob('*/capture.jsonl')
    return f.parent,[json.loads(l) for l in f.read_text().splitlines()]
folder,log=capture('ss8')
im=(folder/'verified.bin').read_bytes()
assert im==(folder/'second.bin').read_bytes()
assert hashlib.sha256(im[:79872]).hexdigest()=='8a82251943ce774e4a078ede90d1fe00627b49e6b163b2649f8cfbc66fb566f5'
active=get(folder/'checked-live.json')
pages=[v for v in log if v['event']=='pages']
assert len(pages)==3 and all(p['metadata']==active['metadata'] and p['pairs']==active['pairs'] for p in pages)
raw,meta,pairs=[bytes.fromhex(active[s]) for s in ('raw','metadata','pairs')]
d=window(raw,meta,pairs)
assert d==active['state'] and d['variant']=='observe' and d['phase']=='R'
assert not d['write_overflow'] and not d['late_event']['skipped']
# Check actual bytes without relying on the decoder's periodic bit-9 summary.
assert meta[124:134]==bytes.fromhex('0007ffff 00000048 00 20')
assert meta[151:155]==bytes.fromhex('000061f1')
e=[]
def add(t,kind,data,source):
    e.append((t,kind,data,source))
for key,t in d['events'].items():add(t,key,'','first occurrence')
for key,w in d['raw_events'].items():add(w['tick_mod256'],key,w['word'],'native status read')
for t,n,s,g,f in d['samples']:add(t,'periodic',f'{n:03x} / {s:02x} / {g}','counter, state, gate')
for label,i in [('before',134),('after',139)]:
    tm,hi,lo,state,gate=meta[i:i+5]
    assert (hi,lo,state,gate)==(2,0,1,1)
    t=(tm-raw[0x14be-0x149d])%256
    assert t==(174 if label=='before' else 175)
    add(t,label+' 48C9','0200 / 01 / 1','sequential branch snapshot')
wj=d['writes']
release=next(i for i,w in enumerate(wj) if w.get('phase')=='H' and w['value']=='00000001')
for i,w in enumerate(wj):
    t=(w['clock']-d['origin'])%256
    if i<release:t-=256
    add(t,'staged '+w['register'],w['value'],w.get('site','register writer'))
assert wj[10]['register']=='3404' and wj[10]['tick_mod256']==175
assert not any(w['register']=='2414' for w in wj)
assert d['first_bit9']['tick']==179 and d['events']['first_speed']==92
with (folder/'observe-timeline.csv').open('w') as f:
    writer=csv.writer(f);writer.writerow(['tick_from_release_mod256','event','hex_data','source'])
    writer.writerows(sorted(e,key=lambda x:(x[0],x[1]=='after 48C9')))
stats={}
deltas=[];ends=[];times=[];series=Counter();states=Counter()
for r in csv.DictReader((rx/'bit2414.csv').open()):
    if r['complete']!='True':continue
    trial=get(rx/r['session']/('trial-%06d.json'%int(r['attempt'])))
    origin=trial['origin_ns']
    reads=[((end-origin)/1e6,value) for phase,start,end,key,value in trial['reads'] if key=='2414' and end>origin]
    seq=list(dict.fromkeys(v for t,v in reads))
    assert seq in ([*range(1,8),256],[*range(1,9),256]) and reads[-1][1]==256
    series[seq[-2]]+=1
    first=[next(t for t,v in reads if v==n) for n in seq[:-1]]
    deltas.extend(y-x for x,y in zip(first,first[1:]))
    ends.append(reads[-1][0]);times.append(next(t for t,v in reads if v==256))
    states.update([v&63 for ph,a,b,k,v in trial['reads'] if b>origin and k=='2534'])
assert len(times)==361
stats['completed_flashless_retries']={'count':len(times),'highest_observed_count':dict(series),'state_samples':dict(states),'intersample_increments':len(deltas),'median_counter_step_ms':statistics.median(deltas),'median_first_100_ms':statistics.median(times),'median_last_read_ms':statistics.median(ends)}
ss=[]
for f in rx.glob('ss-*.json'):
    doc=get(f);assert doc['initial']['speed']=='5000'
    for sample in doc['reads']:
        assert int(sample['0:1800'],16)&7==4 and int(sample['0:2534'],16)&63==13
        if '0:2414' in sample:ss.append(int(sample['0:2414'],16))
assert ss and set(ss)=={0}
stats['5000Mbps_snapshots_with_2414']=len(ss)
stats['5000Mbps_2414_values']=sorted(set(ss))
stats['host_paired_earlier']=get(next((hw/'outputs/rx-timing/xhci-check').glob('session-*/host-summary.json')))['host']
stats['observe']={'raw_before':meta[134:139].hex(),'raw_after':meta[139:144].hex(),'late_write_tick':175,'first_bit9_periodic':179,'first_bit9_dedicated':174,'late_readings_identical':len(pages),'attachment_count':sum(r['event']=='fresh ASIX' for r in log)}
boots=[]
for name in ('ss6','ss7','ss8'):
    p,frames=capture(name)
    grouped=[]
    for row in frames:
        if row['event']=='fresh ASIX':grouped.append([])
        if row['event']=='window':grouped[-1].append(row)
    if name=='ss7':grouped.append([get(p/'followup-read.json')['state']])
    for n,g in enumerate(grouped,1):
        w=g[0]
        assert all(w['samples']==x['samples'] for x in g)
        def when(k):return w.get('raw_events',{}).get(k,{}).get('tick_mod256')
        gate=w['gate_writes']
        first=when('first_341c');second=when('next_341c')
        boots.append([name,n,(gate[1]['clock']-gate[0]['clock'])%256,w['events']['first_speed'],first,when('prior_2540'),w['first_bit9']['tick'],second,second-first if first else None])
with (folder/'reset-comparison.csv').open('w') as f:
    writer=csv.writer(f);writer.writerow(['firmware','attachment','initial_to_clear_mod256','HS_speed','first_341C','late_2540','first_periodic_bit9','second_341C','341C_gap'])
    writer.writerows(boots)
(folder/'evidence.json').write_text(json.dumps(stats,indent=2)+'\n')
print(json.dumps(stats,indent=2))
