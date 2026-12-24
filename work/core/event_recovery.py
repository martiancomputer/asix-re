"""Offline event survival, refresh, and independent retry controls."""
from event_latch import *
b=boot()
print('startup writes',[(hex(a),hex(v)) for n,p,t,a,v in b.events if t=='CW0' and a in (*banks,0x1000,0x1008,0x1850,0x253c,0x3418)])
rows=[]
for extra in [0,2,1024]:
 m,_=case(b,0xc30b,extra,redeliver=False)
 assert m.sources()==(0x24 if extra else 0x20)
 assert not any(j[3]=='W0x1854' for j in m.log)
 m.turn=2;m.interrupt(3)
 for pc in [0x31e5,0x3303,0x3306,0x33ac,0x33af]+([0x108f5,0x108f8] if extra==1024 else [])+[0x3f93]:
    c=deepcopy(m);c.until({pc});r=c.ctrl[0];r[0x1800]=0x40004
    c.until({0x3f9d})
    assert c.sources()==0
    ops=[(k,v) for t,n,p,k,v in c.log if t==2]
    assert ops.index(('W0x1854','0x1')) < next(i for i,(k,v) in enumerate(ops) if k=='R0x1800')
    reads=' '.join(v for k,v in ops if k=='R0x1800')
    rows.append([hex(extra),hex(pc),reads,c.x[0x772],c.mac[2]&7,hex(r[0x3e50])])
save('refresh.csv','extra refresh_before reads1800 class selector02 reg3e50',rows)
print(rows)
m,_=case(b,0xc30b,refresh='after')
assert m.x[0x772]==0 and m.sources()==0
m.log=[]
for _ in range(20):
 m.step();m.until({0x3f84})
print('idle',m.x[0x772],sum(x[3]=='R0x1800' for x in m.log))
rows=[]
for a,val in [(0x1854,1),(0x2540,2),(0x2540,1024),(0x341c,4)]:
 c=deepcopy(m);c.ctrl[0][a]=val;c.start()
 rows.append([hex(a),hex(val),c.x[0x772],c.mac[2]&7,hex(c.ctrl[0][0x3e50]),sum(x[3]=='R0x1800' for x in c.log)])
print(rows)
save('retrigger.csv','bank event class selector02 reg3e50 reads1800',rows)
