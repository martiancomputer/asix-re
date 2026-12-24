"""Inject before and after the startup status reset, with explicit W1C semantics."""
from event_latch import *
b=Latch(fuse=capture());b.until({0x913c})
rows=[]
for pc in (0x913c,0x9146,0x2d1c,0x2d1f,0x2dc8,0x92ab):
 m=deepcopy(b);m.until({pc});r=m.ctrl[0]
 m.turn=0;m.log=[];m.origin_step=m.steps;m.arrive(0)
 m.until({0x3f84})
 initial=[hex(r[0x1854]),hex(m.sources()),hex(r[0x1800]),m.x[0x772],hex(r[0x3e50])]
 if m.sources():m.start()
 rows.append([hex(pc),*initial,m.x[0x772],hex(r[0x3e50])])
print(rows)
save('startup.csv','arrival pending1854 source speed_word initial_class initial50 end_class end50',rows)
