"""Pure offline R4 instruction replay. This code has no device backend."""
from por_cpu import CPU,rom
from pathlib import Path
import json,csv,sys
root=Path(__file__).resolve().parents[2]
out=root/'outputs/por'
class Model(CPU):
 def __init__(self):
    super().__init__()
    self.bind(rom,0x7b3c,0x2c9c,-1)
    self.events=[]
    self.bus={(0,a):v for a,v in {0x3e00:0x16411020,0x3e08:0,0x3e50:0x48,0x3e30:0x208,0x3e10:0x1013f0f,0x3e14:1,0x3e98:0,0x3404:0xf1,0x1030:0,0x1034:0,0x260c:0,0x2610:0,0x241c:0,0x3414:0,0x2410:0x227,0x180c:0,0x1c84:3,0x341c:0,0x2540:0,0x1088:0}.items()}
    self.bus[64,0x300]=0x1234ffff
    self.pbus={0x18c8:0x11171f03,0x1a04:0,0x1920:0x1234ffff,0x1a38:4,0x1880:0xffffffff,0x1804:0xffffffff,0x1878:0xffffffff}
    self.fail=set()
    self.mem[0xd4]=1;self.mem[0x71f]=1;self.mem[0x73c]=1;self.mem[0x73f]=2
    self.run(0x112e1,stop=(0x113a3,))
    self.events.clear()
 def hook(self,pc,r,a):
    def event(k,addr,val):self.events.append((k,addr,val))
    if pc in (0x7b3c,0x2c9c):
        addr=r[4]*256+r[5];bank=r[7]
        assert bank in (0,64)
        if pc==0x7b3c:
            v=self.bus[bank,addr];r[4:8]=v.to_bytes(4,'big')
            event('controller-read' if not bank else 'alt-read',addr,v)
        else:
            v=int.from_bytes(r[0x25:0x29],'big');self.bus[bank,addr]=v
            event('controller-write' if not bank else 'alt-write',addr,v)
    elif pc in (0x18bb,0x6469):
        addr=int.from_bytes(r[4:8] if pc==0x18bb else r[6:8],'big')
        d=r[2]*256+r[1];assert r[3]==1
        if addr in self.fail:r[7]=0;event('pbus-failure',addr,0);return True
        v=self.pbus[addr];b=v.to_bytes(4,'little')
        # 18BB mode 1 reads byte offsets 3,2,1,0. 6469 reads 1,0,3,2.
        self.mem[d:d+4]=bytes(b[k] for k in ((3,2,1,0) if pc==0x18bb else (1,0,3,2)))
        event('pbus-read',addr,v);r[7]=1
    elif pc in (0x7388,0x94f4):
        if pc==0x7388:
            addr=int.from_bytes(r[4:8],'big');assert r[0x2b]==1
            v=int.from_bytes(r[0x26:0x2a],'big')
        else:
            addr=int.from_bytes(r[6:8],'big')
            v=int.from_bytes(bytes(r[k] for k in (0x25,0x24,0x27,0x26)),'little')
        self.pbus[addr]=v;event('pbus-write',addr,v);r[7]=1
    elif pc in (0x545e,0x203b):event('secondary-selector' if pc==0x545e else 'primary-selector',r[7],r[5])
    elif pc==0x2531:event('selector-read',r[7],0);r[7]=0
    elif pc in (0x458b,0x42b1,0x457b,0x1079,0x45da,0x178c,0x178e,0x42b8):
        event('timer/log stub',pc,int.from_bytes(r[4:8],'big'))
        if pc==0x42b8:r[7]=1
    else:return False
    return True
 def go(self,addr,*stops,arg=0,direct=None):
    try:return self.run(addr,arg,stop=stops,direct=direct)
    except Exception:
        print('at',*[hex(k) for k in self.trace[-10:]],file=sys.stderr);raise
if __name__=='__main__':
 c=Model()
 for pc,stops in [(0x9233,()),(0xa324,(0x90b3,))]:
    print('phase',hex(pc),c.go(pc,*stops))
    print(' '.join('%s:%04x=%08x'%e for e in c.events if 'read' not in e[0] and 'stub' not in e[0]))
    c.events.clear()
