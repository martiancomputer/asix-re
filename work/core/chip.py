"""Peripheral model. Every transfer stays in local RAM. No USB access."""
from cpu import Core
from pathlib import Path
from collections import defaultdict,Counter,deque
import hashlib,json
root=Path(__file__).resolve().parents[2];out=root/'outputs/core'
stock=(root/'work/compare/v7.bin').read_bytes()
assert hashlib.sha256(stock).hexdigest()=='9738dff048958df09d61d3dfc6cb373ec3ce037e9ea39cf514547811e1abb176'
def capture():
    # Existing private dump. Never include the data in a report or bundle.
    r=(Path.home()/'efuse-capture/config1/efuse-read-1.bin').read_bytes()
    assert len(r)==640
    return r
class Chip(Core):
 def __init__(self,code=stock,fuse=None,tick=100,origin=0):
    super().__init__(code)
    self.fuse=fuse or bytes(640);self.fc=None
    self.mac=bytearray(256);self.alt=bytearray(256)
    self.tick=tick;self.origin=origin;self.marker=None
    self.pbus=defaultdict(int,{0x18c8:0x11171f03,0x1a38:4,0x1a04:512,0x1920:0x2a760})
    self.ctrl=[defaultdict(int,{0x3e10:0x1013f0f,0x3e14:1,0x3e50:0x4f,0x3e30:0x20f,0x3e00:0x10411021,0x3e08:1,0x3404:0xf1,0x2410:0x227,0x2534:0x3fff0101}),defaultdict(int,{0x300:0xc82a,0x318:0x488})]
    self.f1=[];self.f2=[];self.f5=deque();self.events=[];self.tail=deque(maxlen=15);self.count=Counter()
 def step(self):
    self.tail.append(self.pc);self.count[self.pc]+=1
    super().step()
 def now(self):return self.origin+self.steps//self.tick
 def read(self,i):
    v=super().read(i)
    if i==0xb7:
        k=self.sfr[0xb6]
        if k in [6,7]:return (self.now()>>(8*(k-6)))&255
        return self.mac[k]
    if i==0xe5:return self.alt[self.sfr[0xe4]]
    if i==0xf5:return self.f5.popleft()
    return v
 def event(self,kind,k,v):
    if len(self.events)<5000:self.events.append((self.steps,self.last,kind,k,v))
 def put(self,i,v):
    super().put(i,v);s=self.sfr
    if i in (0x9d,0x8e,0x92,0xeb,0x81):self.event('cpu',i,v)
    if i in (0xb7,0xe5):self.pending=i
    if i in (0xb6,0xe4):
        data=0xb7 if i==0xb6 else 0xe5
        if getattr(self,'pending',None)==data:
            (self.mac if i==0xb6 else self.alt)[v]=s[data]
            self.event('mac' if i==0xb6 else 'selector2',v,s[data]);self.pending=None
    if i==0xf1:self.f1.append(v)
    if i==0xf2:self.f2.append(v)
    if i==0xf4:
        if v==4:self.f1=[];self.f2=[];return
        if v not in (1,2):raise ValueError(('PBUS opcode',v))
        addr=int.from_bytes(self.f1,'little')
        if len(self.f1)!=4:raise ValueError(('address FIFO',self.f1))
        if v==1:
            value=int.from_bytes(self.f2,'little')
            self.pbus[addr]=value
            if addr==0x1c08:
                self.fc=((value>>16)&0x1f0)//16
                assert self.fc<32
                self.pbus[addr]=value&~0x40000000
                for n in range(5):
                    offset=20*self.fc+4*n
                    self.pbus[0x1c30+4*n if n<4 else 0x1c2c]=int.from_bytes(self.fuse[offset:offset+4],'little')
            self.event('PBUS-W',addr,value)
        else:
            self.f5=deque(self.pbus[addr].to_bytes(4,'little'));self.event('PBUS-R',addr,self.pbus[addr])
        self.f1=[];self.f2=[];s[i]=8
    if i==0xa5 and s[0xa4]==1:
        addr=(s[0xa6]*256+s[0xa7])*4
        buf=s[0xae]*256+s[0xaf];bank=v>>6
        if v==0x81:
            # Distinct block-transfer path at D50A. Log an opaque completion only.
            self.event("opaque81",addr,buf);s[0xa4]=0;return
        if v not in (1,2,65,66):raise ValueError(('controller opcode',v))
        if v&1:
            val=int.from_bytes(self.x[buf:buf+4],'big')
            self.ctrl[bank][addr]=val
            self.event('CW'+str(bank),addr,val)
        else:
            val=self.ctrl[bank][addr]
            self.x[buf:buf+4]=val.to_bytes(4,'big')
            self.event('CR'+str(bank),addr,val)
        s[0xa4]=0
if __name__=='__main__':
 c=Chip(fuse=capture())
 try:
    for goal in (0x3e9e,0x7c23,0x845c,0x7451,0x854f,0x3f03,0x3f20,0x9139,0x3f23,0x3f84):
        c.until({goal},400000)
        print(hex(goal),c.steps,hex(c.sfr[129]),hex(c.peak),len(c.events),c.fc)
 finally:
    print('tail',*[hex(i) for i in c.tail]);print('hot',[(hex(i),n)for i,n in c.count.most_common(6)])
    print('last ops',[(hex(p),t,hex(a))for _,p,t,a,v in c.events[-10:]])
