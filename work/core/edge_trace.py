"""R4 exact byte replay. No Phy model or live device. Outputs are observations of code, not predictions of link speed."""
from chip import root,capture
from controller import Usb
from copy import deepcopy
from itertools import product
import csv,json,hashlib,struct
out=root/'outputs/edge-trace'
gh={int(a,16):op for a,n,op in (line.strip().split('\t',2) for line in (out/'decode.tsv').read_text().splitlines())}
for a,s in [(0x455c,'#0x87'),(0x4563,'0045b0'),(0x3587,'#0x2'),(0x3595,'0035ea'),(0x9139,'0090bb'),(0x4770,'008f20'),(0x3458,'008f20'),(0x8fd2,'004d52'),(0x109fb,'#0x50'),(0x109fd,'010a07')]:
 assert s in gh[a],(a,gh[a])
class Trace(Usb):
 def step(self):
    if hasattr(self,'path'):self.path.append(self.pc)
    super().step()
def emit(name,headers,rows):
 with (out/name).open('w') as f:
    w=csv.writer(f);w.writerow(headers.split());w.writerows(rows)
def changes(m):
 return [(a,v) for _,_,t,a,v in m.events if t=='CW0']
base=Trace(fuse=capture())
base.until({0x455b})
assert base.ctrl[0][0x3e50]==0x4f
rows=[];paths={}
for bit24,bit0,low in product(range(2),range(2),range(4)):
 m=deepcopy(base);m.path=[]
 m.ctrl[0].update({0x3e10:(bit24<<24)|0x13f0f,0x3e14:bit0})
 m.until({0x4566})
 assert m.ctrl[0][0x3e50]==0x48
 # Counterfactual only. Substitute a readback in RAM after the stock clear.
 m.ctrl[0][0x3e50]|=low
 m.until({0x3f84})
 w=changes(m)
 assert not any(a in (0x3e10,0x3e14) for a,v in w)
 assert [(a,v) for a,v in w if a in (0x241c,0x3e50)]==[(0x3e50,0x48),(0x241c,1)]
 assert m.count[0x3595]==(0 if low&2 else 2)
 assert m.count[0x359a]==(0 if low&2 or bit0 else 2)
 p=tuple(m.path);paths[bit24,bit0,low]=p
 gate=next(n for n,_,t,k,v in m.events if t=='CW0' and k==0x241c)
 rows.append([bit24,bit0,hex(72+low),m.count[0x3595],m.count[0x359a],gate-base.steps,len(p),hashlib.sha256(struct.pack('<%dI'%len(p),*p)).hexdigest()])
 if (bit24,bit0,low)==(1,1,0):
    boot=m
    emit('access.csv','step op register word',[(n,t,hex(k),hex(v)) for n,_,t,k,v in m.events if t in ('CR0','CW0') and k in (0x3e10,0x3e14,0x3e30,0x3e50,0x3e98,0x241c,0x1800,0x2534,0x2414)])
for b,l in product(range(2),range(4)):
 assert paths[1,b,l]==paths[0,b,l]==paths[0,b,l^1]
emit('startup.csv','bit24 bit0 word50 polls timeout_branches gate_step_delta path_length pc_sha256',rows)
print('startup',len(rows),'distinct paths',len(set(paths.values())),flush=True)
# Each dispatch uses real vector 3, native interrupt return and main loop.
def irq(m,ev,speed,state):
 m.events=[];m.path=[]
 m.dispatch({0x1000:(4 if ev&3 else 0)|(16 if ev&4 else 0)|(32 if ev&8 else 0),
             0x2540:(1024 if ev&1 else 0)|(2 if ev&2 else 0),
             0x341c:4 if ev&4 else 0,0x1854:1 if ev&8 else 0,
             0x1800:speed,0x2534:0x3fff0100|state})
 assert not any(a in (0x3e10,0x3e14) for a,v in changes(m))
 return [' '.join(hex(pc) for pc in m.path if pc in (0x3458,0x4770,0x10955,0x8d89,0x8cea,0x8e82,0x8fd2)),
         ' '.join(hex(v) for a,v in changes(m) if a==0x3e50),
         hex(m.ctrl[0][0x3e50]),m.x[0x772],sum(t=='CR0' and k==0x1800 for _,_,t,k,_ in m.events)]
rows=[]
for ev,speed,state in product(range(16),(0,3,4),(1,5,6,13)):
 m=deepcopy(boot)
 r=irq(m,ev,speed,state);rows.append([ev,speed,state,*r])
 if ev==1:assert r[2]=='0x4b' and r[0].startswith('0x4770')
 if ev==8:assert r[2]==('0x4b' if speed==4 else '0x48')
emit('interrupt.csv','events speed state sites writes50 end50 class speed_reads',rows)
print('interrupts',len(rows))
rows=[]
for state in [1,5,6,13]:
 m=deepcopy(boot)
 for ev in (1,2,4):
    rows.append([state,ev,*irq(m,ev,0,state)])
emit('sequence.csv','state events sites writes50 end50 class speed_reads',rows)
print(rows)
# Compare ordering and the SS-side zero mask. Record class stores as they execute.
rows=[]
def record(self,i,v):
 if i==0x772:self.stores.append((self.steps,self.last,v))
 Usb.xput(self,i,v)
Trace.xput=record
for mask,flags,order in product((0,0x3b7),(0,16),((8,),(4,8),(8,4),(12,),(13,),(1,),(4,1),(1,4))):
 m=deepcopy(boot)
 m.ctrl[0][0x3418]=mask
 m.ctrl[0][0x3404]=(m.ctrl[0][0x3404]&~16)|flags
 for ev in order:
    m.stores=[]
    speed=4 if 8 in order or ev&8 else 0
    row=irq(m,ev,speed,13 if speed else 6)
    ops=[(n,f'{t[1]}{k:04x}={v:x}') for n,_,t,k,v in m.events if t in ('CR0','CW0') and k in (0x3418,0x341c,0x1800,0x3e50,0x241c,0x2534,0x3e10,0x3e14,0x2540)]
    ops.extend((n,f'X0772={v}@{pc:x}') for n,pc,v in m.stores)
    rows.append([hex(mask),flags,','.join(map(str,order)),ev,speed,row[2],row[3],' '.join(op for _,op in sorted(ops))])
 if order==(12,):
    assert m.x[0x772]==(1 if not mask else 2 if flags else 3)
    assert m.ctrl[0][0x3e50]==(0x49 if mask else 0x4b)
emit('ordering.csv','mask bit4 order current speed end50 class operations',rows)
print('ordering',len(rows))
