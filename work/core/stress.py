"""Focused offline fault injections. Hardware is never consulted."""
from validation import Sleep,capture,image,deepcopy,csvout,expect
from chip import out
import json
park=Sleep(code=image('park'),fuse=capture())
park.until({0x3f20})
assert park.sfr[0x81]==0x50 and park.sfr[0xa8]==0x80
# Counter stays constant until resume. Skip identical watchdog iterations only;
# the separate C binary test clocks the complete 1,048,576-iteration interval.
class GateClock(Sleep):
 def now(self):
    if self.park_time is None:return super().now()
    if self.count[0xa324]==0:return self.park_time
    if not hasattr(self,'resumed'):self.resumed=self.steps
    return self.park_time+(self.steps-self.resumed)//self.tick
q=deepcopy(park);q.__class__=GateClock
q.until({0x493d})
for _ in range(128):
    q.step();q.until({0x493d})
assert q.x[0x14bf]==ord('T') and q.count[0xa324]==0
assert q.ram[0:3]==bytes([128,0,16])
q.ram[0:3]=bytes([1,1,1])
q.until({0x3f84});expect(q)
assert q.x[0x14bf]==ord('W') and q.count[0xa324]==1 and q.count[0x9139]==1
print('PASS P500 synthetic parked stall, accelerated budget expiry, restored timer at A324, marker W, one gate, main loop')
# Test an intentionally injected edge during a selector transaction. Delivery
# is forced at vector 3 with EA set; this is a context test, not a prediction.
rows=[]
for at in (0x48d4,0x48d9,0x48e0,0x48e7,0x498f,0x49b1):
    m=deepcopy(park);m.until({at})
    saved=(bytes(m.ram[:8]),m.dptr(),m.sfr[224],m.sfr[208],m.sfr[129])
    m.interrupt(3);m.until({at})
    assert saved==(bytes(m.ram[:8]),m.dptr(),m.sfr[224],m.sfr[208],m.sfr[129])
    m.until({0x3f84});expect(m)
    assert m.x[0x14bf]==ord('D') and m.x[0x15]==1
    rows.append(dict(pc=hex(at),sp=hex(saved[-1]),max_sp=hex(m.peak),marker='D',event_pending=m.x[0x15]))
csvout('interrupt-injection.csv',rows)
print('PASS six forced vector 3 context tests during hold, pending flag preserved')
# Failure before the gate: flip only PBUS 18C8 bit 4.
q=Sleep(code=image('park'),fuse=capture());q.pbus[0x18c8]|=16
q.until({0x7c57});n=q.steps
for _ in range(1000):q.step()
assert q.pc==0x7c57 and q.count[0x9139]==0 and q.count[0x3f20]==0
print('PASS synthetic ID bit-4 branch stays at 7C57 for 1000 steps before P500 hook')
