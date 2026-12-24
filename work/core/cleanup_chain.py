"""Offline R4 replay. No hardware backend. All inputs after reset are synthetic."""
from controller import Usb
from chip import root,capture,stock
from copy import deepcopy
import csv
out=root/'outputs/cleanup-chain'
class Audit(Usb):
 def step(self):
    if hasattr(self,'pcs'):
        if self.pc in (0x8d32,0x8d8c,0x8d8f,0x8d92,0x8dc5,0x2313,0x231f) or 0x2322<=self.pc<0x241a:self.section=self.pc
        self.pcs.append(self.pc)
    super().step()
 def log(self,t,k,v):
    if hasattr(self,'pcs'):self.ops.append((len(self.pcs),self.section,self.last,t,k,v))
 def event(self,t,k,v):
    if t!='cpu':self.log(t,k,v)
    super().event(t,k,v)
 def xput(self,k,v):
    self.log('x',k,v)
    super().xput(k,v)
 def read(self,k):
    v=super().read(k)
    if k in (0xb7,0xe5):self.log('sel-R',self.sfr[k-1],v)
    return v
def enter(m,spd=0,evt=4):
 m.ctrl[0].update({0x1000:16,0x1854:0,0x341c:evt,0x2540:0,0x1080:0,0x1800:spd,0x2534:0x3fff0106,0x2414:4})
 m.interrupt(3);m.until({0x8d32})
def segment(m):
 m.pcs=[];m.ops=[];m.section=0
 m.until({0x8dc5})
 return m
def write(name,header,rows):
 with (out/name).open('w') as f:
    w=csv.writer(f);w.writerow(header.split());w.writerows(rows)
def boot():
 m=Audit(fuse=capture());m.until({0x3f84});return m
if __name__=='__main__':
 b=boot();m=deepcopy(b);enter(m);segment(m)
 print('steps',len(m.pcs),'unique',len(set(m.pcs)), 'flags',hex(m.x[0x1670]),hex(m.x[0x1675]))
 write('bus.csv','step section pc op key value',[(n,hex(s),hex(p),t,hex(k),hex(v)) for n,s,p,t,k,v in m.ops])
 (out/'offsets').write_text(''.join(f'{p:05x}\n' for p in sorted(set(m.pcs))))
 write('path.csv','step pc',enumerate(map(hex,m.pcs),1))
