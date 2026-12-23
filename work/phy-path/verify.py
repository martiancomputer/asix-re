"""Offline R4 byte execution and differential checks. No USB access."""
from replay import *
import itertools,hashlib
out=root/'outputs/asix-108'
s=json.loads((out/'startup-results.json').read_text())
d=lambda n:s[str(n)]['decoded']
live=json.loads((dest/'live.json').read_text())[0]
old=[]
for p in out.glob('startup-*.jsonl'):
 for line in p.read_text().splitlines():
    r=json.loads(line)
    if r.get('action')=='registers' and '3444' in r['delta']:old.append(r['delta'])
def fields(r):return tuple(int(r[k],16)for k in ('3404','3444','2610'))
assert len(old)==12 and len(set(map(fields,old)))==1
print('Archived R4 diagnostic register samples',len(old),'distinct triplets',len(set(map(fields,old))))
print('R4 payload SHA256',hashlib.sha256(rom).hexdigest())
c=CPU();c.bind(rom,0x7b3c,0x2c9c,-1);c.mem[0xd4]=1
c.run(0x112e1,stop=(0x113a3,))
cfg={i:c.mem[i] for i in range(0x1662,0x1686)}
assert all(cfg[k]==v for k,v in mem.items() if k!=0xd4)
print('R4 defaults',[(hex(k),hex(cfg[k]))for k in (0x1670,0x1674,0x1677,0x167a,0x167b,0x167c)])
listing={int(line.split()[0],16):line.strip() for line in (dest/'ghidra.tsv').read_text().splitlines()}
pcs=set()
stubs={0x178d,0x42ba} # synthetic return opcodes inside two replaced external calls
def run(flag=0x61,d4=1,bus=initial):
    z=execute(0x9074,(0x90b3,),bus,cfg|{0xd4:d4,0x1674:flag},1)
    assert z.end==0x90b3
    pcs.update(set(z.trace)-stubs)
    return z
def triplet(z):return tuple(z.bus.get(k)for k in (0x3404,0x3444,0x2610))
def writes(z):return [(k,v)for op,k,v in z.bus.events if op=='write']
def gate(z):return [v for k,v in writes(z) if k==0x241c]
ref=run()
assert triplet(ref)==fields(old[0])
history=d(36)['writes']+d(37)['writes']+d(38)['writes'][:3]
assert history==[f'{k:04x}' for k,v in writes(ref)[7:36]]
print('Order from D36–38: all 29 addresses before first speed read agree')
with (dest/'startup.csv').open('w') as f:
 w=csv.writer(f);w.writerow(['index','op','address','simulated_word'])
 for i,(op,k,v)in enumerate(ref.bus.events):w.writerow([i,op,f'{k:04x}',f'{v:08x}'])
matches=[]
with (dest/'flag-sweep.csv').open('w') as f:
 w=csv.writer(f);w.writerow(['1674','3404','3444','2610','241c','matches_live_triplet'])
 for v in range(256):
    z=run(v)
    assert gate(z)==[1]
    expected=(0x4f1 if v&16 else 0x61f1,0xfdf0 if v&16 else 0,(v&12)<<6)
    assert triplet(z)==expected
    hit=triplet(z)==fields(live)
    if hit:matches.append(v)
    w.writerow([f'{v:02x}',*[f'{x:08x}'for x in triplet(z)],1,int(hit)])
assert matches==[v for v in range(256) if v&28==28]
print('256 settings, all asserted 241C. Live matches',len(matches),'nearest to 61:',hex(min(matches,key=lambda v:(v^0x61).bit_count())))
for v in (0x61,0x7d):
 for bits in range(32):
    status=sum(1<<k for i,k in enumerate((10,16,2,3)) if bits&(1<<i))
    z=run(v,bus=initial|{0x3e10:status,0x3e14:bits>>4})
    assert gate(z)==[1]
    if bits==0:assert z.trace.count(0x178c)==8
print('64 readiness patterns, timeout/logging stubs, all asserted 241C')
assert gate(run(d4=0))==[]
print('D4=0 control skips 241C')
for bit in range(32):
    start=1<<bit
    assert gate(run(bus=initial|{0x241c:start}))==[start|1]
print('All 32 single-bit inputs: 241C OR 1')
print('Ghidra coverage (unique PC)',len(pcs&listing.keys()),'of',len(pcs),'missing',list(map(hex,sorted(pcs-listing.keys()))))
assert not pcs-listing.keys()
assert not any('unresolved' in x for x in listing.values())
print('Stub-only return offsets excluded: 178D and 42BA')
for a,b in [(0,0),(0,0x7f),(1,2),(0x7f,0x7f),(0xff,0xff),(0x12,0x34)]:
    q=execute(0x8918,(0x8961,),{}, {0x1678:a,0x1679:b})
    assert q.mem[0xa5:0xa7]==bytes([a,b])
    m=mem|{0xa5:a,0xa6:b,0x1674:0x7d}
    z=execute(0x9074,(0x90b3,),initial,m,1)
    assert z.bus.get(0x260c)==(a+(b<<16) if a*b else 0)
    if a==b==127:assert triplet(z)==fields(live) and z.bus.get(0x260c)==int(live['260c'],16)
    for speed in (1,2,3):
        setup=m|{0x772:speed,0x8a7:0x31,0x153e:0}
        t=execute(0xbb04,(0xbd53,0xbbc7),initial|{0x260c:(b<<16)|a},setup)
        if speed!=1 or not b:assert not t.io
        else:
            assert t.bus.get(0x260c)==(a<<16)|a
            print('U2 A5/A6',hex(a),hex(b),'260C',hex((b<<16)|a),'->',hex(t.bus.get(0x260c)))
print('PASS configuration copy, 260C startup, U2, speed guards')
