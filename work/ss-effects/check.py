"""Offline only. Uses original payload bytes and previously captured evidence."""
from effect_replay import *
from itertools import product
from hashlib import sha256
import re
s=root/'outputs/asix-108'
gh={int(x[:5],16):x.rstrip().split('\t')[-1] for x in open(dest/'ghidra.tsv')}
assert all('unresolved' not in i for i in gh.values())
print('Ghidra R4 sites:',len(gh))
# No inferences about ROM contents. Supply the two observed profiles to the same R4 code.
profile=mem|{0x1674:0x7d,0xa5:127,0xa6:127}
regs=initial|{0x3404:0x4f1,0x3414:0x400,0x3418:0x3b7,0x3444:0xfdf0,0x3e50:0x48,
              0x3e30:0x208,0x3e08:0,0x2414:0x100,0x2534:0x3fff0101,0x1800:0x02000003}
block=(0x3404,0x3414,0x3418,0x3444)
def wr(c):return [(k,v) for op,k,v in c.bus.events if op=='write']
def fmt(c):return ' '.join('%04X=%08X'%pair for pair in wr(c))
def path(start,end,bus,ctx=profile):
 c=execute(start,end,bus,ctx)
 assert not set(c.io)&{0x3e10,0x3e14}
 return c
def masked(c):return tuple(c.bus.get(k) for k in block)
for k in [0x33a8,0x33ac,0x33b4,0x3458,0x8fd2,0x8ba1,0x10961,0x1098b,0x90e6,0x109db,0x10a07,0x48c1]:
 print(f'{k:05x}',gh[k])
# Replay all combinations of speed, bit 24 and bit 0. Read speed as an external input.
with open(dest/'dispatch.csv','w') as f:
 w=csv.writer(f);w.writerow(['speed','3e10_bit24','3e14_bit0','0772','writes','3404','3414','3418','3444'])
 for code,h,l in product(range(8),range(2),range(2)):
    bus=regs|{0x1800:0x02000000|code,0x3e10:0x13f0f|(h<<24),0x3e14:l}
    c=path(0x33a8,(0x34d0,),bus)
    assert c.bus.events[0]==('read',0x1800,bus[0x1800])
    assert not set(c.io)&set(block)
    assert c.mem[0x772]=={1:3,3:2,4:1,5:1}.get(code,0)
    assert masked(c)==tuple(regs[k] for k in block)
    assert (0x3458 in c.trace)==(code in (4,5))
    if code in (4,5):assert wr(c)==[(0x3e50,0x4b)]
    w.writerow([code,h,l,c.mem[0x772],fmt(c),*[hex(v) for v in masked(c)]])
print('32 dispatch cases passed; no 34xx write, classes determined by 1800')
for code in [4,5]:
 for x in range(256):
    c=path(0x33a8,(0x34d0,),regs|{0x1800:code,0x3e50:x})
    assert wr(c)==[(0x3e50,x|3)]
print('512 SS dispatch cases passed: 3E50 OR 3')
for flag in range(256):
 c=path(0x8ae8,(),regs,profile|{0x1674:flag})
 assert wr(c)==[(0x3404,0x4f1 if flag&16 else 0x61f1),(0x3444,0xfdf0 if flag&16 else 0)]
print('256 configuration bytes passed: 3444 based on bit 4')
for x in range(4096):
 ctx=profile|{0x167a:x>>8,0x167b:(x>>4)&15,0x167c:x&15}
 c=path(0x8ae8,(),regs,ctx)
 assert c.bus.get(0x3444)==x<<4
print('4096 packed nibble combinations passed')
with open(dest/'event.csv','w') as f:
 w=csv.writer(f);w.writerow(['253c_AND_2540_bit1','3e50_bit0','2534_low6','dispatch','writes'])
 for event,b,state in product(range(2),range(2),range(64)):
    c=path(0x4894,(0x48cc,0x48ea),regs|{0x3e50:0x4a|b,0x2534:0x3fff0100|state,**dict.fromkeys(block,0)},profile|{0x8a0:event<<1})
    branch='restore' if 0x10950 in c.trace else 'bit0' if 0x48c9 in c.trace else 'skip'
    assert branch==('skip' if not event else 'restore' if b and state==1 else 'bit0')
    if branch=='restore':assert masked(c)==(0x461,0x400,0x3b7,0xfdf0)
    w.writerow([event,b,state,branch,fmt(c)])
print('256 event cases passed; only event bit 1 + 3E50.0 + state 1 restores the block at 10950')
# Early and late speed reads are separate code paths. Show default and alternative flag.
with open(dest/'startup-speed.csv','w') as f:
 w=csv.writer(f);w.writerow(['1674','speed','first_speed_index','gate_index','3404','3414','3418','3444','3e50','last_write'])
 for flag,code in product((0x61,0x7d),range(8)):
    c=path(0x9074,(0x90b3,),initial|{-1:code},profile|{0x1674:flag})
    i=next(j for j,(op,k,x) in enumerate(c.bus.events) if op=='read' and k==0x1800)
    gate=next(j for j,(op,k,x) in enumerate(c.bus.events) if op=='write' and k==0x241c)
    assert gate<i and all(j<i for j,(op,k,x) in enumerate(c.bus.events) if k in block and op=='write')
    assert masked(c)==((0x4f1,0x400,0x3b7,0xfdf0) if flag&16 else (0x61f1,0x400,0x3b7,0))
    assert c.bus.get(0x3e50)==(0x4a if code in (4,5) else 0x48)
    w.writerow([hex(flag),code,i,gate,*map(hex,masked(c)),hex(c.bus.get(0x3e50)),wr(c)[-1]])
print('16 startup cases passed; 34xx values precede first speed read')
# Repeat with the high byte in the real successful captures.
for speed in (0x01040004,0x02040004):
    c=path(0x33a8,(0x34d0,),regs|{0x1800:speed})
    assert c.mem[0x772]==1 and wr(c)==[(0x3e50,0x4b)]
for old in (0,1,7,8,0x100,0x200,0x300,0xffffffff):
 c=path(0x9074,(0x90b3,),initial|{-1:3,0x2414:old})
 assert all(k!=0x2414 for _,k,v in c.bus.events) and c.bus.get(0x241c)==1
print('8 seeded 2414 values: startup did not read counter before gate')
# Check hashes and compare telemetry, without loading any programming scripts.
evidence=list(csv.DictReader(open(s/'mask-results.csv')))
groups=collections.Counter()
for r in evidence:
 im=(s/('diag108-'+r['build'].lower()+'.bin')).read_bytes()
 assert sha256(im).hexdigest()==r['sha256']
 v=int(r['gate'],16)
 assert v==0x4f & ~im[512+0x455d] and r['Mbps']=='480'
 assert r['poll_3595']==('unobserved' if v&2 else 'timeout' if v&1 else 'match')
 groups[(v&3,r['poll_3595'])]+=1
print('E22 outcomes by low bits, archived boots',groups)
d19=[json.loads(l) for p in s.glob('campaign-*.jsonl') for l in p.read_text().splitlines() if '"action": "capture"' in l and '"build": 19,' in l]
assert all(r['writes']==['4f014b84','4b064a01','4a034802'] for r in d19) and d19
print('D19 writes 4F->4B->4A->48, confirmed')
for v,addr in [(4,0xa83d),(6,0xa1e9),(7,0x8b9b)]:
 b=(root/f'work/compare/v{v}.bin').read_bytes()
 loc=[x.start() for x in re.finditer(re.escape(bytes.fromhex('7d447c34')),b)]
 assert loc==[addr]
 print(f'v{v} adjacent R5=44,R4=34 literal at {addr:05X} only')
# Check event re-entry and observational history. No USB operations.
for high,low in product(range(2), repeat=2):
 q=path(0x8cce,(0x8d0e,),regs|{0x3e50:0x4b,0x3e14:low,0x3e10:0x13f0f|(high<<24)},profile|{0x8a0:2})
 assert wr(q)==[(0x3e08,0),(0x3e50,0x49)] and (0x8cf7 in q.trace)==(low==0)
 q=path(0x47e5,(0x4832,),regs|{0x3e30:0x20a,0x3e14:low,0x3e10:0x13f0f|(high<<24)},profile|{0x89f:0x20})
 assert wr(q)==[(0x3e08,0),(0x3e30,0x208)] and 0x481b not in q.trace
print('Paired event handlers: 8CEA then 3E14.0 test; 4805 then 3E10.16 test, not bit 24')
for k,cls in [(1,3),(3,2),(4,1),(5,1)]:
 q=path(0x108e5,(),regs|{0x1800:k})
 assert q.mem[0x772]==cls and not wr(q)
 q=path(0x108e5,(),regs|{0x1800:k,0x3e08:1},profile|{0x772:99})
 assert q.mem[0x772]==99 and not wr(q)
print('Secondary speed dispatcher 108E5 confirmed with 3E08 bit 0 gate')
for k in (0,0xf1,0xffffffff):
 for ctl in (0x61,0x7d):
    q=path(0x8ae8,(),regs|{0x3404:k},profile|{0x1674:ctl})
    assert q.bus.get(0x3404)==((k&0xffff98ff)|(0x400 if ctl&16 else 0x6100))
for k in (0x4f,0x4d,0x49,0x4b):
 q=path(0x4894,(0x48cc,),regs|{0x3e50:k},profile|{0x8a0:2})
 assert q.io==[0x3e50,0x3404,0x3404,0x3444,0x3414,0x3418] and q.bus.get(0x3e50)==k&~1
print('10950 restores 34xx and clears 3E50 bit 0 for all four historical odd masks')
for speed,x in product((4,5),(0,0xff,0xffffffff,0x12345678)):
    q=execute(0x33a8,(0x34d0,),regs|{0x1800:speed},profile|{0x162c:0x08},pbus=x)
    assert q.pbus_output==x|0x100 and wr(q)==[(0x3e50,0x4b)]
print('Special 162C=08000000 path additionally sets separate PBUS 1804 bit 8 in 8 tests')
