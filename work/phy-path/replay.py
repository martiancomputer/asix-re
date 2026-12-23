"""Execute selected actual R4 bytes with the existing offline interpreter. No USB."""
from pathlib import Path
import sys, json, collections, csv
root=Path(__file__).resolve().parents[2]
dest=root/'outputs/phy-path'
sys.path.insert(0,str(root/'work/efuse-review'))
from phy_cpu import CPU,rom
class Bus(dict):
 def __init__(self,initial):
    super().__init__(initial); self.events=[]
 def __getitem__(self,k):
    val=super().__getitem__(k) if k!=0x1800 or -1 not in self else self.get(-1)
    self.events.append(('read',k,val))
    return val
 def __setitem__(self,k,v):
    self.events.append(('write',k,v))
    super().__setitem__(k,v)

def execute(pc,stop,initial={},mem={},r7=0):
    c=CPU()
    b=bytearray(rom)
    # Bypass timestamp creation and timer-copy helpers. Stub deadline reached
    # on a mismatched comparison. Keep register masks and comparison intact.
    for addr,code in [(0x458b,'22'),(0x42b1,'22'),(0x457b,'22'),(0x42b8,'7f0122'),(0x178c,'e422'),(0x1079,'22')]:
        raw=bytes.fromhex(code); b[addr:addr+len(raw)]=raw
    c.bind(b,0x7b3c,0x2c9c,-1)
    c.expected_bank=0
    for k,v in mem.items():c.mem[k]=v
    c.bus=Bus(initial)
    try:c.end=c.run(pc,r7,stop=stop)
    except Exception:
        print([hex(i) for i in c.trace[-16:]],c.bus.events[-3:]);raise
    return c
initial={0x3e00:0x10411021,0x3e08:1,0x3e50:0x4f,0x3e30:0x20f,0x3e10:0x1013f0f,0x3e14:1,0x3404:0xf1,0x1030:0,0x1034:0,0x260c:0,0x2610:0x303,0x241c:0,0x3414:0,0x2410:0x227,0x180c:0,0x1c84:3,0x341c:0,0x2540:0,0x1088:0}
mem={0xd4:1,0x1674:0x61,0x1677:0x81,0x167a:0x5f,0x167b:0x1d,0x167c:0x1f}
if __name__=='__main__':
    c=execute(0x9074,(0x90b3,),initial,mem,1)
    print(hex(c.end),len(c.trace))
    for op,k,v in c.bus.events:print(op,hex(k),hex(v))
