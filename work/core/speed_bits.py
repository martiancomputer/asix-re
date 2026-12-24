"""Offline R4 and D12 bus trace. The alternative register semantics are hypotheses."""
from cleanup_chain import Audit,enter,root,capture,stock,deepcopy,write as _
from pathlib import Path
import csv,binascii
out=root/'outputs/speed-bits'
gh={int(a,16):s for a,n,s in (line.split('\t') for line in (out/'decode.tsv').read_text().splitlines())}
for a,s in [(0xc308,'0031aa'),(0xc30c,'R4,A'),(0xc333,'002c9c'),(0x2cdf,'0xa5,A'),(0x7b74,'0xa5,A'),(0x9143,'0091bb'),(0x9166,'0091bb')]:assert s in gh[a]
class Bus(Audit):
 def event(self,t,k,v):
    if k==0x1800 and t in ['CW0','CR0']:
        self.history.append((self.steps,self.last,t,v,self.sfr[0xa2]&3,self.sfr[0xa5]))
    super().event(t,k,v)
def save(name,fields,rows):
 with (out/name).open('w') as f:
    w=csv.writer(f);w.writerow(fields.split());w.writerows(rows)
payload=(root/'outputs/asix-108/diag108-d12.bin').read_bytes()
d12=payload[512:512+len(stock)]
assert binascii.crc_hqx(d12,0)==int.from_bytes(payload[12:14],'big')
rows=[];pairs=[];start=[]
for name,code in [('R4',stock),('D12',d12)]:
 b=Bus(code=code,fuse=capture());b.history=[]
 b.until({0x3f84})
 for n,pc,t,v,a2,a5 in b.history:start.append([name,n,hex(pc),t,hex(v),a2,a5])
 enter(b);b.history=[]
 assert name!='D12' or b.x[0x149f]==ord('D')
 for old in range(8):
    m=deepcopy(b);m.ctrl[0][0x1800]=0xab040000|old;m.until({0x8d8f})
    r,w=m.history
    assert (r[2],w[2])==('CR0','CW0') and w[3]==r[3]&0xffffff
    if name=='D12':assert (m.x[0x149f]==83)==(old in (4,5))
    pairs.append([name,hex(r[3]),hex(w[3]),w[0]-r[0],w[4],w[5]])
 for speed in (4,5):
    for pc in (0xc308,0xc30b,0xc333,0x8d8f):
     for mode in ('ordinary','driven','refresh'):
        m=deepcopy(b);m.until({pc})
        m.ctrl[0][0x1800]=0x40000|speed
        m.until({0x8d8f})
        r,w=m.history
        if mode=='driven':m.ctrl[0][0x1800]|=speed
        m.until({0x3f9d})
        first=m.ctrl[0][0x1800]&7
        def irq():
            m.dispatch({0x1000:32,0x1854:1})
            return m.x[0x772]
        cls=irq()
        marker=lambda: int(m.x[0x149f]==83) if name=='D12' else '-'
        sticky=marker()
        if mode=='refresh':m.ctrl[0][0x1800]=0x40000|speed
        cls2=irq()
        lost=pc in (0xc30b,0xc333) and mode!='driven'
        assert cls==(0 if lost else 1) and cls2==(0 if lost and mode!='refresh' else 1)
        if name=='D12':assert sticky==int(not lost) and marker()==int(cls2==1)
        rows.append([name,speed,hex(pc),mode,r[3]&7,w[3]&7,first,cls,sticky,cls2,marker()])
save('arrival.csv','image speed before_pc hypothesis sampled sent next_low3 class1 marker1 class2 marker2',rows)
save('pairs.csv','image input emitted instructions A2low A5',pairs)
save('startup.csv','image step pc op word A2low A5',start)
print('PASS',len(pairs),'static pairs',len(rows),'arrival tests')
# D12 final image is the last boot snapshot above, stopped at handler entry.
assert b.code==d12
import re
logs=[l for p in (root/'outputs/asix-108').glob('d12-*.log') for l in p.read_text().splitlines()]
actual=set(re.findall(r'1000=([0-9a-f]+) 1800=([0-9a-f]+) rawSS=(\d)','\n'.join(logs)))
print('observed',actual)
def observed(m):
 def slots(i):return m.x[0x149f+2*i:0x149f+2*(i+3):2].hex()
 return slots(11),slots(14),str(int(m.x[0x149f]==83))
matches=[]
for irq in [False,True]:
 for early in ['none','between','before','after']:
    m=deepcopy(b)
    if early=='before':m.ctrl[0][0x1800]=0x40004
    m.until({0xc30b})
    if early=='between':m.ctrl[0][0x1800]=0x40004
    m.until({0x8d8f})
    if early=='after':m.ctrl[0][0x1800]=0x40004
    m.until({0x3f9d})
    if irq:m.dispatch({0x1000:32,0x1854:1})
    m.dispatch({0x1000:32,0x1854:1,0x1800:3,0x2534:0x3fff0101})
    vals=observed(m)
    matches.append([irq,early,*vals,vals in actual])
print(matches)
save('d12.csv','additional_speed_irq indication i1000 speed1800 marker full_match',matches)
# Replay the logged source sequence. 2540 OR = 2 does not locate that bit in time.
z=Bus(code=d12,fuse=capture());z.history=[];z.until({0x3f84})
rows=[]
for order in [(0,2),(2,0),(2,2)]:
 q=deepcopy(z)
 for ev in order:q.dispatch({0x1000:4,0x2540:ev,0x2534:0x3fff0101,0x1800:0})
 for speed in [0,3,4]:
    c=deepcopy(q);c.ctrl[0].update({0x1000:0x30,0x1854:1,0x341c:4,0x2540:0,0x1080:0,0x1800:speed})
    c.until({0x3f84});c.interrupt(3);c.until({0xc30b,0x3f9d})
    for early in (False,True):
        m=deepcopy(c)
        if early:m.ctrl[0][0x1800]=0x40004
        m.until({0x3f9d})
        vals=observed(m)
        rows.append([str(order),speed,early,hex(c.pc),*vals,vals in actual,hex(m.ctrl[0][0x1800]),m.x[0x772]])
save('source-order.csv','events speed_at_30 between pc i1000 speed1800 marker match final1800 class',rows)
print(*rows[:6],sep='\n')
