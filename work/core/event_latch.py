"""No device backend. Replay native R4 code against explicit interrupt hypotheses."""
from chip import Chip,root,capture
from copy import deepcopy
import csv
out=root/'outputs/event-latch'
gh={int(p,16):inst for p,n,inst in (s.split('\t') for s in (out/'decode.tsv').read_text().splitlines())}
for p,needle in [(0x31ee,'#0x10'),(0x322e,'#0x4'),(0x32c9,'#0x20'),(0x3228,'002de4'),(0x3268,'002de4'),(0x3303,'002de4'),(0x33ac,'0031aa'),(0x34f6,'008c2e'),(0x350c,'0045f8'),(0x109ab,'0xa8'),(0x3f9b,'0xa8')]:
 assert needle in gh[p],(p,gh[p])
banks={0x341c:16,0x2540:4,0x1854:32}
class Latch(Chip):
 def note(self,k,v):
    if hasattr(self,'log'):self.log.append((self.turn,self.steps-self.origin_step,hex(self.last),k,hex(v)))
 def sources(self):
    r=self.ctrl[0]
    return sum(flag for a,flag in banks.items() if r[a]&r[a-4])
 def put(self,i,v):
    active=i==0xa5 and self.sfr[0xa4]==1 and v in (1,2)
    if active:
        a=(self.sfr[0xa6]*256+self.sfr[0xa7])*4
        r=self.ctrl[0]
        if a==0x1000 and v==2:r[a]=self.sources()
        old=r[a]
    super().put(i,v)
    if active:
        if a in banks or a in (0x1000,0x1800,0x3e50,0x2534,0x1850,0x3418,0x253c):
            self.note(('W' if v==1 else 'R')+hex(a),r[a])
        if v==1 and a in banks:r[a]=old & ~r[a] # assumed write-one-to-clear
        if v==1 and a==0x1800 and getattr(self,'driven',False):r[a]=(r[a]&~7)|(old&7)
 def xput(self,i,v):
    if i in (0x772,0x15,0x888,0x894,0x898,0x89c):self.note('X'+hex(i),v)
    super().xput(i,v)
 def start(self):
    assert self.pc in (0x3f84,0x3f9d) and self.bit(0xa8) and self.sources()
    self.turn+=1
    self.interrupt(3)
    self.until({0x3f84})
    self.until({0x3f9d})
    assert not self.interrupts and self.bit(0xa8) and not self.x[0x15]
 def arrive(self,extra):
    r=self.ctrl[0];r[0x1854]|=1;r[0x2540]|=extra;r[0x1800]=0x40004;r[0x2534]=0x3fff010d
    self.note('inject',self.sources())
def save(name,header,rows):
 with (out/name).open('w') as f:
    w=csv.writer(f);w.writerow(header.split());w.writerows(rows)
def boot():
 m=Latch(fuse=capture());m.until({0x3f84})
 print('masks',*[hex(m.ctrl[0][k-4]) for k in banks], 'irq',m.bit(0xa8))
 assert m.sources()==0
 m.origin_step=m.steps;m.turn=0;m.log=[]
 return m
def case(b,pc,extra=0,driven=False,refresh='never',redeliver=True,prior=False):
 m=deepcopy(b);r=m.ctrl[0];m.driven=driven
 r[0x341c]=4;r[0x1854]=int(prior);r[0x1800]=0;r[0x2534]=0x3fff0106
 m.turn=1;m.interrupt(3);m.until({pc});m.arrive(extra)
 m.until({0x3f9d});assert m.bit(0xa8) and not m.x[0x15]
 first=[hex(m.sources()),r[0x1800]&7,m.x[0x772]]
 if refresh=='before':r[0x1800]=0x40004
 if redeliver and m.sources():m.start()
 if refresh=='after':r[0x1800]=0x40004
 end=[hex(m.sources()),r[0x1800]&7,m.x[0x772],hex(r[0x3e50]),m.mac[2]&7]
 m.until({0x3f84})
 return m,[hex(pc),hex(extra),int(driven),refresh,int(redeliver),int(prior),*first,*end,m.x[0x772]]
if __name__=='__main__':
 b=boot();rows=[];trace=[]
 for pc in (0x31e5,0x31e8,0xc308,0xc30b,0xc333,0x8d8f):
    for extra in (0,2,1024):
        for driven,refresh,re in [(False,'never',True),(True,'never',True),(False,'before',True),(False,'after',True),(False,'never',False)]:
            m,row=case(b,pc,extra,driven,refresh,re)
            rows.append(row)
            if pc in (0xc30b,0x31e5) and not driven and refresh=='never' and re:trace += [[len(rows),*x] for x in m.log]
 for pc in (0x32e3,0x32e6,0x3303,0x3306,0x33ac,0x33af,0xc30b):
    m,row=case(b,pc,prior=True);rows.append(row);trace += [[len(rows),*x] for x in m.log]
 save('matrix.csv','arrival extra driven refresh redelivery prior pending1 low1 class1 pending2 low2 class2 r3e50 selector02 class_loop',rows)
 save('trace.csv','case pass step pc operation value',trace)
 print('cases',len(rows))
