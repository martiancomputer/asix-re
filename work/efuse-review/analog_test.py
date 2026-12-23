"""Compare selected routine paths with simulated register space. No USB access."""
from analog_cpu import CPU,base,out,json,hashlib
from pathlib import Path
versions=json.loads((out/'versions.json').read_text())
snap=json.loads((out/'analog-live.json').read_text())
assert snap['before']==snap['after'] and len(snap['wire_order'])==8
regs=(0x304,0x910,0x914,0xb00,0xb1c,0x9dc)
observed={k:int(snap['little_endian_unique'][f'1:{k:04X}'][0],16) for k in regs}
assert all(len(v)==1 for v in snap['little_endian_unique'].values())
raw=(Path.home()/'efuse-capture/config1/efuse-read-1.bin').read_bytes()
factory=b''.join(raw[i+j:i+j+4][::-1] for i in range(0,100,20) for j in range(0,16,4))
params={
4:(0x6a00,0x2a85,0x5d53,0x1197,0x6a68,0x65b6,0x6531,0xb53c,0xb574,0x1677,0xd0,0x7d49,0x7d80,0x8f17,0x8f47),
6:(0xb55a,0x36c1,0x7484,0x1193,0xb984,0x74a9,0x7c51,0xf73f,0xf774,0x1673,0xd3,0x9bdd,0x9c1a,0x3151,0x3180),
7:(0x7b3c,0x2c9c,0x4d2d,0x1193,0x7ad0,0x74cd,0x7451,0x1132e,0x11363,0x1673,0xd4,0x8552,0x858e,0x4683,0x46b0)}
summary=[]
for v,args in params.items():
    reader,writer,control,buf,start0,start1,late,init,end,flag,variant,dc,dcend,again,againend=args
    code=(base/f'work/compare/v{v}.bin').read_bytes()
    assert hashlib.sha256(code).hexdigest()==versions[len(summary)]['sha256']
    def cpu(bus):
        c=CPU();c.bind(code,reader,writer,control)
        c.mem[buf:buf+80]=factory;c.mem[variant]=1;c.bus=dict(bus)
        return c
    c=cpu(observed)
    c.run(start0);c.run(start1)
    print(v,'factory',list(map(hex,c.io)),[hex(c.bus[k]) for k in regs])
    assert tuple(c.io)==regs[:5] and c.bus==observed
    assert c.run(init,stop=(end,))==end
    f=c.mem[flag];assert f&0x8f==0x83
    assert c.run(late,stop=(late+22,))==late+22
    assert c.bus[0xb1c]==0x7245e900
    assert c.run(dc,stop=(dcend,))==dcend
    print('flag',hex(f),'B1C',hex(c.bus[0xb1c]),'9DC',hex(c.bus[0x9dc]))
    assert c.bus[0x9dc]==0x03000080
    c.run(start1)
    assert c.bus[0xb1c]==observed[0xb1c]
    for path,limit,initial in [(dc,dcend,True),(again,againend,False)]:
        for fbyte in range(256):
            for part in (0,1):
                s=cpu(observed);s.mem[flag]=fbyte;s.mem[variant]=part
                assert s.run(path,stop=(limit,))==limit
                enabled=bool(fbyte&128) and (not initial or part!=0)
                assert s.io==([0x9dc] if enabled else [])
                assert s.bus[0x9dc]==(observed[0x9dc]&0xf0ffffff | ((fbyte&15)<<24) if enabled else observed[0x9dc])
    summary.append(dict(version=v,flags=hex(flag),default=hex(f),first9dc=hex(dc),second9dc=hex(again),model9dc=hex(c.bus[0x9dc]),initialB1C=hex(0x7245e900),after_reapply=hex(c.bus[0xb1c]),flag_paths_tested=1024))
(out/'analog-crosscheck.json').write_text(json.dumps(summary,indent=2)+'\n')
# Isolate the startup and re-entry paths in R4. Alter RAM in the emulator only.
assert v==7
for variant_value in [0,1]:
    for gate in range(8):
        s=cpu(observed);s.bus.update({0x300:0,0x318:0})
        s.mem[0xd4]=variant_value
        s.mem[0x11c5]=(gate<<4)|(s.mem[0x11c5]&0x8f)
        s.run(0x845c,stop=(0x846c,))
        assert s.io==(([0x304]+(list(regs[1:5]) if variant_value else [])) if gate==1 else [])+[0x318,0x300,0x318]
        assert s.select==([(4,0)]+([(8,0)] if variant_value else []) if gate==1 else [])
        s.run(0x7451,stop=(0x7467,))
        assert s.bus[0xb1c]==0x7245e900
print('16 package/factory combinations verified')
# A readback with a zero field does not by itself distinguish no write from a zero setting.
for val in (0,0x80,0x03000080,0xff000080,0x12345678,0xffffffff):
    for config in range(256):
        s=cpu({0x9dc:val})
        s.mem[0x1673]=config
        s.run(0x8552,stop=(0x858e,))
        assert s.bus[0x9dc]==((val&0xf0ffffff)|((config&15)<<24) if config&128 else val)
print('1536 R4 field preservation and skip tests passed')
assert code[0x3ea7:0x3eb0]==bytes.fromhex('11845c3112e1117451')
assert code[0x4668:0x4674]==bytes.fromhex('90001677e030e073e030e154')
assert code[0x4d2d:0x4d3b]==bytes.fromhex('900008b5eff0a3edf07f37313296')
s=cpu(observed)
s.run(0x112e1,stop=(0x113a3,))
assert s.mem[0x1673]==0xb3 and s.mem[0x1677]==0x81
assert s.run(0x4668,stop=(0x4674,0x46c8,0x46e3))==0x46c8
print('R4 default 0x81 bypasses optional 4680/4683 path when 4668 is reached')
