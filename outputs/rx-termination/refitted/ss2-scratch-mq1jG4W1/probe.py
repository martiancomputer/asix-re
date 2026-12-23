import sys
sys.path.insert(0,'tests')
from ss_v2 import *
class Bus2(Bus):
 def __getitem__(self,k):
    if k not in self:dict.__setitem__(self,k,0)
    return super().__getitem__(k)
c=machine((out/'once.offline.bin').read_bytes()[512:]);c.bus=Bus2({0x3e10:0x1013f0f,0x3e14:1,0x3e30:2,0x3e50:2})
c.stubs={p:lambda r:None for p in (0x458b,0x42b1,0x854,0x1079)}
c.stubs[0x42b8]=lambda r:r.__setitem__(7,1)
c.bus.update({9524: 1073676545, 9244: 1, 9232: 547, 9740: 0, 9744: 0, 6144: 33554435, 15888: 16858895, 15892: 1, 15880: 0, 15872: 373362720, 15952: 72, 13316: 25073, 6156: 15796493, 4144: 1114129, 4148: 1114129, 13332: 1024, 7300: 4215040, 15920: 520, 9236: 256})
c.step_limit=12000
try:print(c.run(0x9074,1),c.mem[PH])
except Exception as e:print(type(e),e,[hex(i) for i in c.trace[-10:]])
print([hex(i) for i in c.bus],len(c.trace))

print(c.mem[0x772],c.mem[0x1496:0x1498], c.mem[0x15],[(hex(a),hex(b)) for a,b in c.bus.writes()])
