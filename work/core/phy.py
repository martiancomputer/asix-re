"""Offline, trace-constrained SS peripheral model. Nothing here opens a device.
The retry envelope is measured; the analog outcomes are EXTERNAL inputs.
"""
from dataclasses import dataclass
from controller import Usb

@dataclass(frozen=True)
class LinkInput:
    # Host and device receiver detection are independent. None means unknown.
    host_poll_us: int | None = None
    device_result: str = 'unknown'  # unknown, miss, or externally confirmed ss
    ss_us: int | None = None
    def __post_init__(self):
        if self.device_result not in ('unknown','miss','ss'):raise ValueError('outcome')
        if self.device_result=='ss' and (self.ss_us is None or self.ss_us<0):
            raise ValueError('external success time required')
        if self.host_poll_us is not None and self.host_poll_us<0:raise ValueError('host start')

class Phy:
    """Logical edges and empirical observations, without an analog simulator."""
    def __init__(self,ctrl,pbus,link=None,period=12621,fallback=89223,visit=400):
        self.reg,self.bank=ctrl
        self.pb=pbus
        self.link=link or LinkInput()
        self.period,self.fallback,self.visit=period,fallback,visit
        if not (0<visit<period and 7*period<fallback<8*period):raise ValueError('retry timings')
        self.reg.update({0x3e10:0x3a02,0x3e14:0,0x241c:0,0x2414:0,0x3e98:0})
        self.start=None;self.status='preparation';self.events=[]
        self.last_us=0;self.qualify=False;self.last_tuple=None
        self.released=False
    def record(self,t,what,*args):self.events.append((t,what,*args))
    def inputs(self):
        return (bool(self.bank[0x300]&0x8000), (self.pb[0x1920]>>9)&3,
                self.reg[0x3e00]&1,self.reg[0x3e08]&1,self.reg[0x3e98]&1)
    def control(self,t,space,a,value):
        """Write path shared by isolated tests and the CPU bus adapter."""
        if t<self.last_us:raise ValueError('time reversal')
        self.advance(t)
        mem={'ctl':self.reg,'alt':self.bank,'pb':self.pb}[space]
        old=mem.get(a,0)
        mem[a]=value
        if space!='ctl':
            if (space,a) in (('alt',0x300),('alt',0x318),('pb',0x1920)):
                self.record(t,space,hex(a),hex(old),hex(value))
            return
        if a==0x2414:
            # Firmware mask writes do not manufacture an autonomous retry.
            self.reg[a]=(value&~0x3ff)|(old&0x3ff)
            return
        if a not in (0x3e00,0x3e08,0x3e98,0x3e30,0x3e50,0x241c):return
        self.record(t,'ctl',hex(a),hex(old),hex(value))
        if a==0x241c:
            if not value&1:
                self.start=None;self.status='disabled';self._state(0,1)
            elif not old&1:
                self.start=t;self.status='detect'
                self.record(t,'request',*self.inputs())
                self.advance(t)
            return
        # Model D29-D35 observations as stages, not invented time constants.
        if a==0x3e00 and not value&1 and old&1:
            self.reg[0x3e10]=0xc0003f0e
        if a==0x3e08:
            if value&1 and not old&1:self.reg[0x3e10]|=0xc0000000
            elif not value&1 and old&1:self.reg[0x3e10]=0x3f0f
        if a==0x3e50:
            # Conditional proxy for E22, inferred from D17-D24.
            self.reg[0x3e14]=(self.reg[0x3e14]&~1)|int(not value&1)
        if a==0x3e30 and not value&2 and old&2:
            self.reg[0x3e10]|=1<<24;self.qualify=True
        if a==0x3e98:
            if value&1:
                self.reg[0x3e10]=0x3f03;self.qualify=False;self.released=False
            elif old&1:
                self.reg[0x3e10]=0x3f0f;self.released=True;self.qualify=True
        if self.reg[0x3e98]&1:self.reg[0x3e10]=0x3f03
    def poll_start(self,t):
        # D32 vs D35 bracket the return of status bit 24 after reset.
        if self.released and self.qualify and not self.reg[0x3e98]&1:
            self.reg[0x3e10]|=1<<24
            self.record(t,'inferred bit 24 return')
    def qualify_stage(self,t):
        # Advance between captured phases. Offline readback itself has no side effects.
        if self.qualify and not self.reg[0x3e98]&1:
            self.reg[0x3e10]|=0x1010000
            self.qualify=False;self.released=False
            self.record(t,'assumed readiness',hex(self.reg[0x3e10]))
    def _state(self,count,state):
        self.reg[0x2414]=(self.reg[0x2414]&~0x3ff)|count
        self.reg[0x2534]=(self.reg[0x2534]&~63)|state
    def advance(self,t):
        if t<self.last_us:raise ValueError('time reversal')
        self.last_us=t
        if self.start is None:return
        u=t-self.start
        if self.link.device_result=='ss' and u>=self.link.ss_us:
            self.status='external-ss';self._state(0,13)
            # Imported endpoint state, not predicted training.
            self.reg[0x1800]=0x02040004
        elif u<self.fallback:
            n=min(u//self.period,7)
            self._state(n+1,5 if u-n*self.period<self.visit or n==7 else 6)
        elif self.link.device_result=='miss':
            self.status='fallback';self._state(0x100,1)
        else:
            self.status='unresolved'
    def host(self,t):
        if self.start is None or self.link.host_poll_us is None:return 'unobserved'
        u=t-self.start
        if self.link.device_result=='ss' and u>=self.link.ss_us:return 'external-ss'
        if self.link.host_poll_us<=u<self.link.host_poll_us+364000:return 'Polling'
        return 'RxDetect'
    def read(self,t,k):
        self.advance(t)
        if self.status=='unresolved' and k in (0x2414,0x2534,0x1800):
            raise RuntimeError('supply a measured or hypothetical receiver outcome')
        return self.reg[k]

class PhyUsb(Usb):
    """Integrate at controller SFR A5 and PBUS FIFO F4. No live backend."""
    def __init__(self,*args,link=None,**kw):
        super().__init__(*args,**kw)
        self.phy=Phy(self.ctrl,self.pbus,link)

    def us(self):return self.steps*1000//self.tick
    def step(self):
        # The model has no calibrated analog time. Use a checkpoint between
        # E21 and E23 for readiness after reset, independent of any read.
        if self.pc==0x3556:self.phy.poll_start(self.us())
        if self.pc==0x357f:self.phy.qualify_stage(self.us())
        super().step()
    def put(self,i,v):
        op=None
        if i==0xa5 and self.sfr[0xa4]==1 and v in (1,2,65,66):
            a=(self.sfr[0xa6]*256+self.sfr[0xa7])*4
            if v==2 and a in (0x2414,0x2534,0x1800):
                self.phy.read(self.us(),a)
            if v&1:
                m=self.ctrl[v>>6];op=('alt' if v==65 else 'ctl',a,m,m.get(a,0))
        elif i==0xf4 and v==1 and int.from_bytes(self.f1,'little')==0x1920:
            op=('pb',0x1920,self.pbus,self.pbus[0x1920])
        super().put(i,v)
        if op:
            space,a,m,old=op
            value=m[a];m[a]=old
            self.phy.control(self.us(),space,a,value)
