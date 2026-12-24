"""Instruction trace only. SFRs without assigned CPU semantics are storage."""
import sys,csv,hashlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'core'))
from chip import Chip,stock,root,capture
fw=Path(sys.argv[1]);out=root/'outputs/rom-interface/map'
s=(fw/'build/ss-v9/ss9.offline.bin').read_bytes()
assert hashlib.sha256(s).hexdigest()=='9b079129e08458f2afae6581d701ad775eda37f638646ba077e108c5d9363e96'
class Trace(Chip):
 def __init__(self,code):
    super().__init__(code=code,fuse=capture());self.rows=[];self.phase=0;self.top=0;self.targets=[]
 def step(self):
    self.top=max(self.pc,self.top)
    if self.pc in (0x6c7b,0x11812,0x11224,0xf899,0x4d93,0x11639,0x1162d,0xe39,0x1270d,0x7c23,0x845c,0x1200f):self.phase=self.pc
    super().step()
 def event(self,t,k,v):
    if t.startswith('PBUS') and k==0x1880 or t=='selector2' and k in (0,10):
        self.rows.append([self.steps,hex(self.phase),hex(self.last),t,hex(k),hex(v)])
    super().event(t,k,v)
 def put(self,k,v):
    if k in (0x8e,0x91,0x92,0x9d,0xeb):self.rows.append([self.steps,hex(self.phase),hex(self.last),'sfr',hex(k),hex(v)])
    super().put(k,v)
 def read(self,k):
    if k==0xe5:
        self.targets.append(self.sfr[0xe4]);self.rows.append([self.steps,hex(self.phase),hex(self.last),"alt-read",hex(self.sfr[0xe4]),hex(self.alt[self.sfr[0xe4]])])
    return super().read(k)
with (out/'boots.csv').open('w') as f:
 w=csv.writer(f);w.writerow('build seed instruction phase pc operation address value'.split())
 for name,code in [('R4',stock),('SS9',s[512:512+len(stock)])]:
    for seed in [0,0xffffffff,4]:
        m=Trace(code);m.pbus[0x1880]=seed;m.alt[0]=m.alt[10]=seed&255
        m.until({0x3f84})
        w.writerows([[name,hex(seed),*row] for row in m.rows])
        print(name,hex(seed),m.steps,hex(m.top),hex(m.pbus[0x1880]),m.targets,m.x[0xbd8],hex(m.alt[10]))
        assert m.width()==3 and m.top>65535 and m.targets==[0] and m.alt[10]==15
        assert m.pbus[0x1880]==seed&0xfffffc00
        assert m.sfr[0x9d]==2 and m.sfr[0x92]==1
