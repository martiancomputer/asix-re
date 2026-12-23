"""Regression checks over the saved SpiClone payload and diagnostic traces only."""
from replay import *
import itertools
listing={int(l[:5],16):l.strip().split('\t')[-1] for l in (out/'ghidra.tsv').read_text().splitlines()}
assert not any('unresolved' in x for x in listing.values())
print('Ghidra sites',len(listing))
assert rom[:3]==bytes.fromhex('020e39') and rom[0x7c57:0x7c59]==bytes.fromhex('80fe')
s=json.loads((root/'outputs/asix-108/startup-results.json').read_text())
idword=int(s['28']['decoded']['id_word'],16)
assert idword==0x11171f03 and s['28']['decoded']['id_read_result']==1
for i in range(256):
 m=Model();m.pbus[0x18c8]=(idword&~255)|i
 assert m.go(0x7c23,0x7c57,0x7c59)==(0x7c57 if i&16 else 0x7c59)
m=Model();m.fail.add(0x18c8)
assert m.go(0x7c23,0x7c57,0x7c59)==0x7c59 and m.mem[0x888:0x88c]==bytes.fromhex('10000003')
print('PASS 256 ID low bytes plus read failure. Early self-loop iff successful PBUS 18C8 read with bit 4 set')
assert m.mem[0x1675]==1 and m.mem[0x1681:0x1683]==bytes.fromhex('0032')
for flags,status in itertools.product(range(256),(0,0x200,None)):
 m=Model();m.mem[0x1675]=flags
 if status==None:m.fail.add(0x1a04)
 else:m.pbus[0x1a04]=status
 park=bool(flags&6 and status==0)
 assert m.go(0x3f03,0x3f19,0x3f20)==(0x3f19 if park else 0x3f20)
 assert bool(m.mem[0xae])==park
 assert bool(m.events)==bool(flags&6)
print('PASS 768 early entry cases, including fail-open. Default 1675=01 bypasses 1A04 test')
for x in [0,0xffffffff,0x12345678]+[1<<i for i in range(32)]:
 m=Model();m.bus[64,0x300]=x;m.pbus[0x1920]=x
 m.go(0x9233)
 assert m.bus[64,0x300]==x&~0x8000 and m.pbus[0x1920]==x&~0x600
 assert [m.bus[0,k] for k in [0x3e30,0x3e50,0x3e08,0x3e00]]==[0x20b,0x4b,1,0x16411021]
 assert m.mem[0x76f]==1 and not m.mem[0x15] and m.bus[0,0x241c]==0
 m.events.clear();m.go(0x9233);assert not m.events
 m.go(0xa324,0x9074)
 assert m.bus[64,0x300]==x|0x8000 and m.pbus[0x1920]==x|0x600
print('PASS 35 vectors for both directions of bank 1:0300 and PBUS 1920. Re-entry guard verified')
for idx,alt,cfg,mode in itertools.product((0,1,2),(0,1,2),(2,3),(0,1,2)):
 m=Model();m.mem[0x740]=mode;m.mem[0x1497]=cfg;m.mem[0x1543]=idx;m.mem[0x1541]=alt
 result=m.go(0x206a,0x217e,0x2181,0x2125,0x20da,0x22e4)
 assert result=={(0,0):0x20da,(1,0):0x2125,(1,1):0x2181 if mode else 0x217e}.get((idx,alt),0x22e4)
print('PASS 54 SET_INTERFACE paths for configurations 2/3')
for first in (0,1):
 for ready in (0,1):
    m=Model();m.mem[0x73c]=first;m.pbus[0x1a20]=0;m.pbus[0x1a38]=ready<<2
    r=m.go(0xa4b6,0xa504,0x12536,0xf65d,0xa509,0xa4e6)
    assert r==((0x12536 if first else 0xf65d) if ready else (0xa4e6 if first else 0xa509))
    assert m.pbus[0x1a20]==2
    print('Ethernet branch',first,ready,hex(r),'PBUS 1A38 reads',sum(e[1]==0x1a38 for e in m.events))
for high in (0,1,None):
 m=Model();m.mem[0xae]=1
 if high is None:m.fail.add(0x1a04)
 else:m.pbus[0x1a04]=high<<9
 assert m.go(0x41a1,0x41b8,0xa324)==(0x41b8 if high==0 else 0xa324)
print('PASS foreground release guard')
with (out/'reentry.csv').open('w') as f:
 w=csv.writer(f);w.writerow(['phase','space','address_hex','model_value_hex'])
 m=Model();m.mem[0xae]=1
 for label,pc,end in [('park',0x9233,None),('hold',0x41a1,0x41b8),('resume',0x41a1,0x2313)]:
    if label=='resume':m.pbus[0x1a04]=0x200
    m.events.clear();result=m.go(pc,*([end] if end else []));assert result==end
    if label=='resume':
        assert m.mem[0xae]==m.mem[0x76f]==0 and m.bus[0,0x241c]==1
        assert m.trace.index(0xa324)<m.trace.index(0x938a)<m.trace.index(0x12862)<m.trace.index(0x4d88)<m.trace.index(0x9074)<m.trace.index(0x9139)
    else:assert not m.bus[0,0x241c]
    for op,k,v in m.events:w.writerow([label,op,f'{k:04x}',f'{v:08x}'])
print('PASS selected park and release slices through actual gate assertion and return to 2313')
for a,b in itertools.product([0,0xffffffff,0x12345678]+[1<<i for i in range(32)],repeat=2):
 m=Model();m.bus[64,0x300]=a;m.bus[64,0x318]=b
 assert m.go(0x8469,0x4d2d)==0x4d2d
 assert [(k,v) for op,k,v in m.events if op=='alt-write']==[(0x318,b&~0x800000),(0x300,a|0x8000),(0x318,b&~0x900000)]
 assert [e for e in m.events if 'selector' in e[0]]==[('secondary-selector',10,95),('primary-selector',78,2),('primary-selector',76,2),('secondary-selector',10,15)]
print('PASS 1225 cold-path mask and selector vectors, 0318.23 clear, 0300.15 set, 0318.20 clear')
for ab,expected in [(0,3),(1,4)]:
 m=Model();m.mem[0xab]=ab;m.go(0x9233)
 assert [v for op,k,v in m.events if op=='secondary-selector' and k==10]==[95,expected]
print('PASS both selector 0A branches')
for word,expect in [(0x11171f03,3),(0x11171f13,0x10)]:
 m=Model();m.pbus[0x18c8]=word;reached=m.go(0x7c23,0x7c57,0x7c98)
 assert reached==(0x7c57 if expect==16 else 0x7c98)
 if reached==0x7c98:
    m.go(0x7c9f,0x7cbb)
    assert m.mem[0xab]==0 and ('primary-selector',0x3c,0x13) in m.events
print('PASS D28 branch and bit-4 counterfactual')
for entry,expected in [(0x7da5,[0x1880,0x186c,0x1864]),(0x13383,[0x1880,0x1864,0x186c,0x1804]),(0x6c77,[0x1880,0x1864,0x186c])]:
 m=Model();m.go(entry)
 assert [k for op,k,v in m.events if op=='pbus-write']==expected
print('PASS cold, pre-USB and Ethernet-related 6C7B paths with modeled PBUS')
