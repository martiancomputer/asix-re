"""Offline 80390 instruction subset for the ASIX R4 eFuse data path. No USB I/O."""
from pathlib import Path
import hashlib,json
base=Path(__file__).resolve().parents[2]
out=base/'outputs/efuse-review'
rom=(base/'work/compare/v7.bin').read_bytes()
assert hashlib.sha256(rom).hexdigest()=='9738dff048958df09d61d3dfc6cb373ec3ce037e9ea39cf514547811e1abb176'
class CPU:
 def __init__(self):
    self.mem=bytearray(0x2000)
 def run(self,pc,r7=0,stop=()):
    r=bytearray(256);r[7]=r7;a=c=0;stack=[];calls=[]
    self.trace=[];self.writes=set()
    def dp():return r[0x82]+256*r[0x83]+65536*r[0x93]
    def setdp(v):r[0x82]=v&255;r[0x83]=v>>8&255;r[0x93]=v>>16
    def rel(p):return p+1+int.from_bytes(rom[p:p+1],'big',signed=True)
    for step in range(4000):
        if pc in stop:return pc
        self.trace.append(pc)
        o=rom[pc];pc+=1
        if o in (1,17,33,49):
            if o&16:calls.append(pc+2)
            pc=((o&32)<<11)+int.from_bytes(rom[pc:pc+2],'big')
        elif o==2:pc=int.from_bytes(rom[pc:pc+3],'big')
        elif o==34:
            if not calls:assert not stack;return None
            pc=calls.pop()
        elif o==0x90:setdp(int.from_bytes(rom[pc:pc+3],'big'));pc+=3
        elif o==0xe0:a=self.mem[dp()]
        elif o==0xf0:self.mem[dp()]=a;self.writes.add(dp())
        elif o==0xa3:setdp(dp()+1)
        elif o==0xe4:a=0
        elif o==0xf4:a^=255
        elif o==0x74:a=rom[pc];pc+=1
        elif o==0x75:r[rom[pc]]=rom[pc+1];pc+=2
        elif o==0xe5:a=r[rom[pc]];pc+=1
        elif o==0xf5:r[rom[pc]]=a;pc+=1
        elif 0x78<=o<=0x7f:r[o&7]=rom[pc];pc+=1
        elif 0x88<=o<=0x8f:r[rom[pc]]=r[o&7];pc+=1
        elif 0xe8<=o<=0xef:a=r[o&7]
        elif 0xf8<=o<=0xff:r[o&7]=a
        elif o in (0xc3,0xd3):c=int(o==0xd3)
        elif o==0x04:a=(a+1)&255
        elif o==0x14:a=(a-1)&255
        elif 8<=o<=15:r[o&7]=(r[o&7]+1)&255
        elif o==0xc4:a=(a>>4)|(a<<4&255)
        elif o==0xa4:
            m=a*r[240];a=m&255;r[240]=m>>8;c=0
        elif o==0x33:a,c=(a*2+c)&255,a>>7
        elif o in (0x24,0x25,0x34,0x35,0x94) or 0x28<=o<=0x2f or 0x38<=o<=0x3f or 0x98<=o<=0x9f:
            if o&8:x=r[o&7]
            else:
                x=rom[pc];pc+=1
                if o&1:x=a if x==0xe0 else r[x]
            v=a-x-c if o>=0x90 else a+x+(c if o>=0x30 else 0)
            c=int(v<0 or v>255);a=v&255
        elif o==0x54:a&=rom[pc];pc+=1
        elif o==0x64:a^=rom[pc];pc+=1
        elif 0x68<=o<=0x6f:a^=r[o&7]
        elif 0x48<=o<=0x4f:a|=r[o&7]
        elif o in (0x40,0x50,0x60,0x70,0x80):
            pc=rel(pc) if {0x40:c,0x50:not c,0x60:not a,0x70:a,0x80:1}[o] else pc+1
        elif o==0x10:
            assert rom[pc]==0xe7
            pc=rel(pc+1) if a&128 else pc+2;a&=127
        elif o==0xb4 or 0xb8<=o<=0xbf:
            val=a if o==0xb4 else r[o&7];c=int(val<rom[pc])
            pc=rel(pc+1) if val!=rom[pc] else pc+2
        elif 0xc8<=o<=0xcf:r[o&7],a=a,r[o&7]
        elif 0xd8<=o<=0xdf:
            r[o&7]=(r[o&7]-1)&255;pc=rel(pc) if r[o&7] else pc+1
        elif o==0xc0:stack.append(r[rom[pc]]);pc+=1
        elif o==0xd0:r[rom[pc]]=stack.pop();pc+=1
        else:raise ValueError(f'unsupported {o:02x} at {pc-1:05x}')
    raise ValueError('step limit')
def load(blocks,mode):
    cpu=CPU();cpu.mem[0xbce]=mode
    for buf in blocks:
        cpu.mem[0x1590:0x15a4]=buf
        cpu.run(0xc836,stop=(0xc92b,))
        assert 0xc8e8 in cpu.trace and 0xd624 in cpu.trace
    return cpu
root=Path.home()/'efuse-capture/config1'
d=(root/'efuse-read-1.bin').read_bytes()
assert len(d)==640 and d==(root/'efuse-read-2.bin').read_bytes()
blocks=[d[i*20:i*20+20] for i in (5,6)]
assert [b.hex() for b in blocks]==['4d00000d0000001e000000130000000000000000','4d00000d0000001e000000140000000000000000']
summary={}
for mode in (0,3):
    cpu=load(blocks,mode)
    assert cpu.mem[0x121e:0x123e]==b''.join(b[:16] for b in blocks)
    assert cpu.mem[0x1162]==7 and cpu.mem[0xbd4]==2
    for phase in range(256):
        cpu.run(0xa676,phase)
        assert cpu.trace.count(0xa9b2)==2
        assert cpu.trace.count(0xa728)==(2 if phase==0 else 0)
        assert cpu.trace.count(0xa6b7)==(0 if phase==0 else 2)
        assert cpu.writes<=set(range(0xc2a,0xc3f))
        if phase==0:
            summary['phase_zero']=dict(record_skip_count=cpu.trace.count(0xa728),scratch_writes=[hex(i) for i in sorted(cpu.writes)])
            (out/'phase-zero.trace').write_text(''.join(f'{pc:06x}\n' for pc in cpu.trace))
    print('load mode',mode,'256 phases passed, two skipped entries each; consumer writes confined to scratch')
    bad=CPU();bad.mem[0x1590:0x15a4]=blocks[0];bad.mem[0x1590]^=16
    bad.run(0xc836,stop=(0xc92b,));assert 0xc83c in bad.trace and 0xc8e8 not in bad.trace
# Isolated branch tests on artificial RAM inputs. Stop BEFORE any I/O helper.
targets=(0xa72b,0xa73b,0xa778,0xa7ac,0xa7d3,0xa82a,0xa862,0xa9b2)
ops={}
for k in range(64):
    cpu=CPU();cpu.mem[0x1162]=3;cpu.mem[0x121f]=k
    pc=cpu.run(0xa676,stop=targets)
    if pc!=0xa9b2:ops[hex(k)]=hex(pc)
assert len(ops)==6 and ops['0x10']=='0xa72b'
summary.update(blocks=[b.hex() for b in blocks],recognized_below_0x40=ops,phases_tested_per_mode=256,loader_modes=[0,3])
print(ops)
(out/'results.json').write_text(json.dumps(summary,indent=2)+'\n')
