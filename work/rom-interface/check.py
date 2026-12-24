"""Local R4 instruction replay only. No USB backend."""
import sys,csv
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'core'))
from chip import Chip,stock,root
out=root/'outputs/rom-interface'
gh={int(pc,16):op for pc,n,op in (line.split('\t') for line in (out/'decode.tsv').read_text().splitlines())}
for pc,part in [(0x104ee,'0xaab'),(0x10552,'MOVC'),(0x1055d,'00d90f'),(0xf20e,'00545e'),(0x5467,'0xe4'),(0xf543,'00f899')]:assert part in gh[pc]
class Test(Chip):
 def __init__(self):
    super().__init__();self.sfr[0x9d]=2;self.sfr[0x81]=80;self.sfr[0xa8]=129
    self.alt[:]=bytes(i^0x5a for i in range(256))
    self.pbus[0x18e0]=0x12345678
    self.effects=[]
 def read(self,i):
    if i==0xe5:self.effects.append(('select',self.sfr[0xe4]))
    return super().read(i)
 def put(self,i,v):
    if i in (0xe4,0xe5,0xf3,0xf4):self.effects.append((hex(i),v))
    super().put(i,v)
def replay(direction,selector,high=0,index=1,n=1):
 m=Test();x=m.x
 x[0x153f:0x1546]=bytes([42,high,selector])+index.to_bytes(2,'big')+n.to_bytes(2,'big')
 x[0xaa8:0xaaa]=n.to_bytes(2,'big');x[0xaab:0xaad]=n.to_bytes(2,'big')
 x[0x8a8]=0x69;x[0x1000:0x1003]=b'XYZ'
 m.pc=0x104ee if direction=='IN' else 0xf1e6
 m.until({0x107eb,0x107e8,0x1070b,0xf5d5,0xf5d8},10000)
 assert m.sfr[129]==80 and m.sfr[168]==129 and m.code==stock
 return m
def sig(m):
 return (m.pc,m.x[0x8a8],m.x[0xac],m.x[0xaab:0xaad],m.effects,m.xwrites)
def run():
 rows=[]
 for s in range(256):
    a=replay('IN',s);b=replay('OUT',s)
    assert a.x[0xaab:0xaad]==bytes([0,1])
    if s<251:assert a.x[0x8a8]==s^0x5a and ('select',s) in a.effects
    if s==251:print('FB',a.events[-4:],a.x[0x8a8]);assert any(t=='PBUS-R' and k==0x18e0 for _,_,t,k,v in a.events)
    if s==252:assert a.x[0x8a8]==0x84
    if s>=253:assert a.x[0x8a8]==stock[0x1000+s-253] and 0x10552 in a.visited
    if s==255:assert not b.effects and b.x[0xac]==1
    else:assert b.alt[s]==0x69 and b.effects==[('0xe5',105),('0xe4',s)]
    for d,m in [('IN',a),('OUT',b)]:
        assert sig(m)==sig(replay(d,s,0xa5,0xfe02))
        for n in (0,2,64,256):
            v=replay(d,s,n=n)
            if d=='OUT':assert v.pc==0xf5d5 and not v.effects
            elif not n:assert v.pc==0x1070b
            else:assert sig(v)==sig(m)
    rows.append([hex(s),hex(a.x[0x8a8]),str(a.effects),str(b.effects),','.join(map(hex,sorted(b.xwrites)))])
 with (out/'selectors.csv').open('w') as f:
    w=csv.writer(f);w.writerow(['selector','simulated_in','in_bus','out_bus','out_xram']);w.writerows(rows)
 print('PASS 3072 handler runs, 256 selectors in both directions')
if __name__=='__main__':run()

def transition():
 for enabled in (0,1):
    m=Test();m.sfr[168]=128*enabled+1;m.pc=0xf51f
    m.x[0x1540:0x1544]=bytes.fromhex('5a5aa5a5')
    m.until({0xf5d8})
    assert m.sfr[168]==128*enabled+1 and m.sfr[129]==80
    assert [(k,v) for _,_,t,k,v in m.events if t=='PBUS-W']==[(0x1880,4)]
    assert m.effects==[('0xf3',15)]*15+[('0xf4',1),('0xe5',65),('0xe4',0)]
    assert not m.xwrites
 print('PASS 9F R4 transition, interrupt states and empty payload')
def archive():
 import json,collections
 counts=collections.Counter()
 def visit(j):
    if not isinstance(j,dict):return
    if isinstance(j.get('version'),list):
        counts[(j['state']['config'],j['marker'],' '.join(j['version']))]+=1
    else:
        for v in j.values():visit(v)
 for f in (root/'outputs/rx-termination/refitted/test-b').glob('*/*.json'):visit(json.loads(f.read_text()))
 print(counts)
 with (out/'archived.csv').open('w') as f:
    w=csv.writer(f);w.writerow(['config','marker','FD FE FF FC','records'])
    for k,v in counts.items():w.writerow([*k,v])
if __name__=='__main__':transition();archive()
