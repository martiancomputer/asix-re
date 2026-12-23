"""Cross-check archived SS7 attachments and offline replay without accessing USB."""
from pathlib import Path
import csv,json,statistics,sys
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'tests'))
from ss_v7 import fresh,tick
from read_ss_v7 import window
def main(rx):
    assert __debug__
    target,=(rx/'refitted/ss7').glob('startup-*')
    groups=[]; records=[];counts={}
    for fw in ('ss5','ss6','ss7'):
        feed,=(rx/'refitted'/fw).glob('*/capture.jsonl')
        for line in feed.read_text().splitlines():
            event=json.loads(line)
            if event['event']=='fresh ASIX':
                groups.append([]);counts[fw]=counts.get(fw,0)+1
            if event['event']=='window':
                v={k:a for k,a in event.items() if k!='t'}
                if groups[-1]:assert v==groups[-1][0]
                else:records.append((fw+f"-{counts[fw]}",v))
                groups[-1].append(v)
    now=json.loads((target/'followup-read.json').read_text())
    current=window(*(bytes.fromhex(now[k]) for k in ('raw','metadata','pairs')))
    assert current==now['state']
    records.append(('ss7-later',current))
    with (target/'cross-boot.csv').open('w') as f:
        w=csv.writer(f);w.writerow(['attachment','initial_to_clear_mod256','hold_ticks','check_gap','first_class','HS_speed_read','HS_branch','first_341c','late_state5','late_2540','late_3404_write','first_bit9_sample','second_341c','second_class','341c_spacing'])
        for name,d in records:
            g=d['gate_writes']; assert [r['value'] for r in g]==['00000001','00000000','00000001']
            e=d['events'];ev=d.get('raw_events',{})
            first=ev.get('first_341c',{}).get('tick_mod256')
            second=ev.get('next_341c',{}).get('tick_mod256')
            pulse=next((x[0] for x in d['samples'] if x[0]>=150 and x[2]==5),None)
            secondwrite=next((x['tick_mod256'] for x in d.get('writes',[]) if x.get('register')=='3404' and x['tick_mod256']>=150),None)
            b9=next((x[0] for x in d['samples'] if x[1]&512),None)
            w.writerow([name,(g[1]['clock']-g[0]['clock'])&255,d['hold_ticks'],d.get('settle_ticks'),e['first_assignment'],e['first_speed'],e['HS_branch'],first,pulse,ev.get('prior_2540',{}).get('tick_mod256'),secondwrite,b9,second,d['decisions'][1]['tick_mod256'] if second else None,second-first if second else None])
    settled=[]
    for row in csv.DictReader((rx/'bit2414.csv').open()):
        if row['complete']!='True':continue
        trial=json.loads((rx/row['session']/('trial-%06d.json'%int(row['attempt']))).read_text())
        start=trial['origin_ns']
        samples=[((end-start)/1e6,value) for phase,begin,end,addr,value in trial['reads'] if addr=='2414' and end>start]
        settled.append(samples[-1])
    assert len(settled)==361 and all(x==256 for _,x in settled)
    print('Last 2414 read was 0x100 in',len(settled),'flashless attached trials. Median final read at',round(statistics.median(t for t,_ in settled),3),'ms')
    # Hypothetical samples at the two SS7 decision ticks. SS6 did not
    # record its own first decision tick, so this is a sufficiency check.
    for v,file in ((6,'hsprobe'),(7,'startup')):
        code=(root/f'build/ss-v{v}/{file}.offline.bin').read_bytes()[512:]
        res={}
        for delta in (1,19,20,49):
            c=fresh(code)
            assert tick(c,True,30)=='P'
            res[delta]=tick(c,True,30+delta)
        print('SS',v,'phase at second eligible check by tick gap',res)
        assert res[49]=='H' and res[19]==('P' if v==7 else 'H')
if __name__=='__main__':main(Path(sys.argv[1]))
