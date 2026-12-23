"""Supply synthetic USB events at the controller boundary in memory."""
from chip import Chip,deque
class Usb(Chip):
 def put(self,i,v):
    if i==0xa5 and v==2 and self.sfr[0xa4]==1 and self.sfr[0xa6:0xa8]==bytes.fromhex('04c0'):
        self.ctrl[0][0x1300]=self.setup.popleft()
    super().put(i,v)
 def dispatch(self,values):
    assert self.pc in (0x3f84,0x3f9d)
    self.ctrl[0].update({k:0 for k in (0x1000,0x1854,0x341c,0x2540,0x1080)})
    self.ctrl[0].update(values)
    self.until({0x3f84},500000)
    self.interrupt(3)
    self.until({0x3f9d},500000)
    assert self.sfr[129]==0x50 and not self.interrupts
 def speed(self,speed):
    self.dispatch({0x1000:0x20,0x1854:1,0x1800:speed})
 def ep0(self,setup):
    b=bytes.fromhex(setup);assert len(b)==8
    self.setup=deque(int.from_bytes(b[i:i+4],'little') for i in [0,4])
    self.dispatch({0x1000:1,0x1080:1,0x1084:1,0x1100:0x20000,0x1108:8})
    assert not self.setup
