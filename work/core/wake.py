from controller import Usb
from chip import capture
class Sleep(Usb):
 def __init__(self,**kw):
    super().__init__(**kw)
    self.park_time=None;self.freeze=False
 def now(self):
    if self.freeze and self.park_time is not None:return self.park_time
    return super().now()
 def xput(self,i,v):
    super().xput(i,v)
    if i==0x76f and v==1:self.park_time=self.now()
def run():
 c=Sleep(fuse=capture());c.until({0x3f03});c.x[0x1675]|=2;c.pbus[0x1a04]=0
 import copy
 for mode in [True,False]:
    m=copy.deepcopy(c);m.freeze=mode
    try:
        m.until({0x3f84});print(mode,m.steps,m.now(),m.park_time,m.x[0xae],m.x[0x76f],m.count[0x9233],m.count[0x9139])
        m.pbus[0x1a04]=0x200
        stop=m.steps+120000
        while m.pc!=0x9139 and m.steps<stop:m.step()
        print('result',m.steps,hex(m.pc),m.count[0x4189],m.count[0x41a8],m.count[0xa324],m.now())
    finally:print([hex(x) for x in m.tail])
if __name__=='__main__':run()
