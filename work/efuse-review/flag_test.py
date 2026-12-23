"""Offline instruction tests. No USB modules or physical I/O."""
from flag_cpu import *
import json
raw=(Path.home()/'efuse-capture/config1/efuse-read-1.bin').read_bytes()
records=[raw[20*i:20*i+20] for i in range(32)]
live=json.loads((out/'flags-live.json').read_text())
assert live['efuse_matches']==[list(range(32))]*2 and live['snapshots'][0]==live['snapshots'][1]
obs=live['snapshots'][0]
# The firmware sets read byte mode 1 for the first five blocks and mode 0 for normal USB reads.
assert rom[0x3d2c:0x3d33]==bytes.fromhex('90000cf47401f0')
assert rom[0xd904:0xd90d]==bytes.fromhex('e490000cf4f011d67a')
assert rom[0xd782:0xd78b]==bytes.fromhex('90000cf4e0f52ae422')
assert rom[0xd715:0xd71d]==bytes.fromhex('11d76b11d77f7f30')
assert rom[0xd5b9:0xd5c3]==bytes.fromhex('2493f582e4341111d66a')
factory=b''.join(p[i:i+4][::-1] for p in records[:5] for i in range(0,16,4))
c=CPU()
c.mem[0x15ac:0x15fc]=factory
c.run(0x7d53,stop=(0x7d7a,))
assert c.mem[0x1193:0x11e3]==factory
assert ((c.mem[0x11c5]>>4)&7)==1
print('Factory mapping verified; gate',hex(c.mem[0x11c5]))
# Exercise masked operations using all-zero, all-one and real register inputs.
regs=(0x304,0x910,0x914,0xb00,0xb1c)
actual={k:int(obs[f'index1_{k:04x}'],16) for k in regs}
def simulate(src):
    m=CPU();m.mem[0x1193:0x11e3]=src;m.bus=dict(actual)
    m.run(0x7ad0);m.run(0x74cd)
    return m
def calc(initial):
    m=CPU();m.mem[0x1193:0x11e3]=factory;m.bus={k:initial for k in regs}
    m.run(0x7ad0);m.run(0x74cd)
    assert tuple(m.io)==regs
    return m.bus
lo,hi=calc(0),calc(0xffffffff)
m=simulate(factory)
masks={k:~(lo[k]^hi[k])&0xffffffff for k in regs}
result={}
for k in regs:
    result[hex(k)]={'mask':f'{masks[k]:08x}','predicted':f'{lo[k]:08x}','live':f'{actual[k]:08x}','actual_masked':f'{actual[k]&masks[k]:08x}'}
print(result)
assert m.bus==actual
assert all(lo[k]==actual[k]&masks[k] for k in regs)
without=bytearray(factory);without[0x32]=0
assert not simulate(without).io
# Confirm the factory byte order from the actual 0x190B word-transfer loop.
for mode in [0,1]:
    for k in range(0,80,4):
        tmp=CPU()
        wire=list(records[k//16][k%16:k%16+4])
        tmp.fifo=wire.copy()
        tmp.run(0x190b,stop=(0x1968,),direct={0x26:1,0x27:0x15,0x28:0xac,0x2a:mode})
        assert not tmp.fifo and list(tmp.mem[0x15ac:0x15b0])==(wire[::-1] if mode else wire)
print('All 20 factory words checked in both byte-order paths')
for idx in (0,1,2,4):
    changed=bytearray(factory);changed[16*idx:16*(idx+1)]=bytes(16)
    assert simulate(changed).bus==actual
# Reconstruct direct defaults and generic copy paths from the actual instructions
for variant in (0,1):
    c=CPU();c.mem[0xd4]=variant
    c.run(0x112e1,stop=(0x113a3,))
    assert c.mem[0x1670]==0 and c.mem[0x1677]==128+variant
    print('D4',variant,'defaults',c.mem[0x1670],hex(c.mem[0x1677]))
    for i,at in [(7,0x1650),(8,0x16dd)]:
        c.mem[0x1590:0x15a4]=records[i]
        c.run(0x2807)
        payload=records[i][1:19] if i==7 else records[i][1:19].split(bytes(1))[0]
        assert c.mem[at:at+len(payload)]==payload
        if i==7:assert c.writes.intersection(range(0x1650,0x1686))==set(range(0x1650,0x1662))
        assert not {0x1670,0x1677}&c.writes
        print('record',i,'config destinations', [hex(j) for j in sorted(c.writes) if j>=0x1650])
    for typ,dst in [(5,0x1662),(15,0x1674)]:
        c.mem[0x1590:0x15a4]=bytes([typ])+bytes(range(1,20))
        c.run(0x2807,stop=(0x2c34,))
        assert c.mem[dst:dst+18]==bytes(range(1,19))
        print('synthetic type',typ,'start',hex(dst),'end',hex(dst+17))
for f in range(256):
    c=CPU()
    c.mem[0x1670]=c.mem[0x1677]=f
    for state in range(6):
        c.mem[0x772]=state
        path=c.run(0x8d4d,stop=(0x8d6a,0x8d81))
        assert (path==0x8d6a)==bool((f&128 and state==3) or (f&64 and state==2))
    assert (c.run(0x46ec,stop=(0x46f4,0x470c))==0x46f4)==(not f&1)
    assert (c.run(0x9080,stop=(0x9088,0x90a3))==0x9088)==bool(f&128)
print('1536 state/flag combinations and 512 other flag branches passed')
(out/'fields.json').write_text(json.dumps(result,indent=2)+'\n')
# Perturb every factory bit in offline RAM only. For each flip track register
# output changes or loss of the conditional path. Raw indices are in USB order.
deps={};gate=[]
for j in range(80):
    for bit in range(8):
        alt=bytearray(factory);alt[j]^=1<<bit
        cpu=simulate(alt)
        pos=(j%16)^3
        label=f'block{j//16}.byte{pos}.bit{bit}'
        if not cpu.io:gate.append(label);continue
        for k in regs:
            changed=cpu.bus[k]^actual[k]
            if changed:deps[label]=[hex(k),hex(changed)]
assert len(gate)==3 and len(deps)==22
assert all(k.startswith('block3.') for k in gate+list(deps))
# Compare one adjacent type-5 field under R4 defaults. This does not read ROM XRAM.
cpu=CPU();cpu.mem[0xd4]=1;cpu.run(0x112e1,stop=(0x113a3,))
cpu.bus={0x9dc:int(obs['index1_09dc'],16)}
cpu.run(0x8552,stop=(0x858e,))
assert cpu.bus[0x9dc]>>24&15==3
print('Factory flip tests:',len(deps),'data bits and',gate)
print('0x09DC R4 model',hex(cpu.bus[0x9dc]),'live',obs['index1_09dc'])
(out/'factory-bit-map.json').write_text(json.dumps(dict(gate=gate,fields=deps,model_9dc=hex(cpu.bus[0x9dc]),flashless_9dc=obs['index1_09dc']),indent=2)+'\n')
# Replay together from the normal 0xC836 dispatch, including checksum and copy.
c=CPU()
assert int(obs['pbus_18c8'],16)&3==3
assert rom[0x7c79:0x7c7f]==bytes.fromhex('7c9100000003')
c.mem[0xd4]=1
c.run(0x112e1,stop=(0x113a3,))
before=c.mem[0x1662:0x1686]
assert not any(any(r) for r in records[9:])
for i in range(5,9):
    c.mem[0x1590:0x15a4]=records[i]
    c.run(0xc836,stop=(0xc92b,))
    assert (0xd5cd if i<7 else 0x2807) in c.trace
    assert not ({0x1670,0x1677}&c.writes)
    assert c.mem[0x1662:0x1686]==before
assert c.mem[0x1670]==0 and c.mem[0x1677]==0x81
print('All four populated normal records together preserved both 18-byte defaults')
# Replay both directions of the alternate-bank address selector from 105BC to reader.
for index,expected in [(0,0),(1,0x40)]:
    c=CPU();c.mem[0x1540:0x1544]=bytes([9,16,0,index])
    assert c.run(0x105bc,stop=(0x105d4,))==0x105d4
    assert (0x105cd in c.trace)==bool(index)
print('USB read address-bank selector verified')
