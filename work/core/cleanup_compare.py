"""Compare the cleanup with ordinary synthetic enumeration and prior device traces."""
from cleanup_chain import *
import json
class Extra(Audit):
 def put(self,k,v):
    if k==0xa1:self.log('SFR',k,v)
    super().put(k,v)
b=Extra(fuse=capture());b.until({0x3f84})
rows=[]
for kind in ('cleanup','hs-config','ss-config'):
 c=deepcopy(b)
 if kind=='cleanup':enter(c);segment(c)
 else:
    c.speed(4 if kind=='ss-config' else 3)
    c.pcs=[];c.ops=[];c.section=0
    c.ep0('0009020000000000')
 pulses=[v for _,_,_,t,k,v in c.ops if t=='SFR']
 print(kind,pulses,[(hex(k),hex(v)) for _,_,_,t,k,v in c.ops if t=='CW0' and k in (0x1110,0x1120,0x241c,0x3e50)],c.x[0x772])
 for n,s,p,t,k,v in c.ops:
    if t=='SFR' or (t=='CW0' and k in (0x1110,0x1120,0x241c,0x3e50)):rows.append([kind,n,hex(p),t,hex(k),hex(v)])
write('shared.csv','scenario step pc space key value',rows)
rows=[]
for p in sorted((root/'outputs/rx-termination/refitted').glob('ss[5-8]/*/capture.jsonl')):
 a=0;seen=True
 for line in p.read_text().splitlines():
    j=json.loads(line)
    if j['event']=='fresh ASIX':a+=1;seen=False
    if j['event']!='window' or seen or j['phase']!='R':continue
    seen=True;e=j['events'];t=e['first_assignment']
    samples=[r for r in j['samples'] if r[0]>=t]
    fall=next(r for r in samples if r[2]==1 and r[1] in (8,256))
    before=[r for r in samples if r[0]<fall[0]]
    assert {5,6,7}<=set(r[1] for r in before)
    assert all(r[3]==1 for r in before+[fall])
    rows.append([j['profile'],a,t,*[next(r[0] for r in before if r[1]==k) for k in (5,6,7)],before[-1][0],fall[0],e['first_speed']])
write('windows.csv','image run class_tick count5 count6 count7 last_active first_state1 first_speed_event',rows)
print(len(rows),'hardware windows')
