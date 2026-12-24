"""Offline only. Hold external link outcome independent of firmware effects."""
from cleanup_chain import *
from itertools import product
from collections import Counter
gh={int(p,16):(int(n),op) for p,n,op in (s.split('\t',2) for s in (out/'decode.tsv').read_text().splitlines())}
b=boot();enter(b)
m=segment(deepcopy(b))
assert set(m.pcs)==set(gh)
for a,z in zip(m.pcs,m.pcs[1:]):
 n,op=gh[a]
 if op.startswith(('J','AJMP','ACALL','LJMP','LCALL','RET','SJMP','CJNE','DJNZ')):continue
 assert z==a+n,(hex(a),op,hex(z))
assert m.pcs[m.pcs.index(0x1db7):m.pcs.index(0x2322)]==[0x1db7,0x1dbb,0x1dbc,0x1dbf,0x1e6f]
print('verified',len(gh),len(m.pcs))
def later(c):
 c.until({0x3f9d})
 assert not c.interrupts
 c.dispatch({0x1000:32,0x1854:1})
 return [c.x[0x772],c.mac[2]&7,hex(c.ctrl[0][0x3e50])]
rows=[]
for v in [0,3,4,5,0x01040004,0x02000003,0xff123456,0xffffffff]+[1<<i for i in range(32)]:
 c=deepcopy(b);c.ctrl[0][0x1800]=v;segment(c)
 w=[(a,x) for _,_,_,t,a,x in c.ops if t=='CW0']
 assert dict(w)[0x1800]==v&0xffffff,(hex(v),w)
 assert [a for a,x in w]==[0x3e08,0x3e30,0x3e50,0x1800,0x1110,0x1120]
 rows.append([hex(v),hex(c.ctrl[0][0x1800])])
write('rmw.csv','input emitted',rows)
rows=[]
for pos,mode in product([0x8d32,0xc308,0xc30b,0xc333,0x8d8f,0x231f,0x8d92,0x8dc5],['ram','status']):
 c=deepcopy(b);c.events=[];c.until({pos});c.ctrl[0].update({0x1800:0x40004,0x2534:0x3fff010d,0x2414:0})
 c.until({0x8dc5})
 wrote=next(v for _,_,t,k,v in c.events if t=='CW0' and k==0x1800)
 # Model an alternative with the low three speed bits driven by hardware.
 if mode=='status':c.ctrl[0][0x1800]|=4
 seen=c.ctrl[0][0x1800];r=later(c)
 assert (r[0]==1)==(seen&7==4)
 rows.append([hex(pos),mode,hex(wrote),hex(seen),*r])
write('arrival.csv','before_pc speed_model outgoing1800 next1800 class selector2 final3e50',rows)
print('arrival',rows)
rows=[]
for count,state,speed in product(range(4,9),[5,6],[3,4,5]):
 c=deepcopy(b);c.ctrl[0].update({0x2414:count,0x2534:0x3fff0100|state})
 segment(c)
 assert c.ctrl[0][0x241c]==1 and c.ctrl[0][0x2414]==count and c.ctrl[0][0x2534]&63==state
 assert c.pcs==m.pcs
 c.ctrl[0][0x1800]=speed
 r=later(c)
 assert r[0]==(2 if speed==3 else 1)
 rows.append([count,state,speed,*r])
write('later.csv','counter state external_speed class selector2 final3e50',rows)
print('late events',len(rows))
