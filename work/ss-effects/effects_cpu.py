"""Offline 80390 instruction subset for the ASIX R4 eFuse data path. No USB I/O."""
from pathlib import Path
import hashlib,json
base=Path(__file__).resolve().parents[2]
out=base/'outputs/efuse-review'
rom=(base/'work/compare/v7.bin').read_bytes()
assert hashlib.sha256(rom).hexdigest()=='9738dff048958df09d61d3dfc6cb373ec3ce037e9ea39cf514547811e1abb176'
class CPU:
 def bind(self,code,reader,writer,control):
    self.code=code; self.reader=reader;self.writer=writer;self.control=control
 def __init__(self):
    self.mem=bytearray(0x2000)
    self.bus={};self.io=[];self.fifo=[]
 def run(self,pc,r7=0,stop=(),direct=None):
    rom=self.code
    r=bytearray(256);r[7]=r7;a=c=0;stack=[];calls=[]
    if direct is not None:
        for k,v in direct.items():r[k]=v
    self.trace=[];self.writes=set(); self.select=[]
    def dp():return r[0x82]+256*r[0x83]+65536*r[0x93]
    def setdp(v):r[0x82]=v&255;r[0x83]=v>>8&255;r[0x93]=v>>16
    def rel(p):return p+1+int.from_bytes(rom[p:p+1],'big',signed=True)
    for step in range(30000):
        if pc in stop:return pc
        self.trace.append(pc)
        # Abstract only external transactions, plus dispatch lookup (return-address table).
        if pc in (self.reader,self.writer,self.control):
            addr=r[4]*256+r[5]
            if pc==self.control:self.select.append((r[7],r[5]))
            elif pc==self.reader:
                assert r[7]==getattr(self,"expected_bank",0x40)
                r[4:8]=self.bus[addr].to_bytes(4,'big')
            else:
                assert r[7]==getattr(self,"expected_bank",0x40)
                self.bus[addr]=int.from_bytes(r[0x25:0x29],'big')
                self.io.append(addr)
            if not calls:return
            pc=calls.pop();continue
        if pc in (0x18bb,0x7388):
            # Separate PBUS transport. Model its read result and log staged write.
            addr=int.from_bytes(r[4:8],'big')
            assert addr==0x1804
            if pc==0x18bb:
                assert bytes(r[1:4])==bytes.fromhex('b70801')
                self.mem[0x8b7:0x8bb]=self.pbus_input.to_bytes(4,'big')
                r[7]=1
            else:self.pbus_output=int.from_bytes(r[0x26:0x2a],'big')
            pc=calls.pop();continue
        if pc==0xbfa:
            # Ghidra 0BFA..0C35: Keil 32-bit table entries, high PC bank retained.
            t=calls.pop()
            while rom[t:t+2]!=bytes(2) and rom[t+2:t+6]!=bytes(r[4:8]):t+=6
            if rom[t:t+2]==bytes(2):t+=2
            pc=(t&0xff0000)|int.from_bytes(rom[t:t+2],'big')
            a=0;continue
        if pc==0xbd2:
            t=calls.pop()
            while rom[t:t+2]!=bytes(2) and rom[t+2]!=a:t+=3
            if rom[t:t+2]==bytes(2):t+=2
            pc=(t&0xff0000)|int.from_bytes(rom[t:t+2],'big');a=0;continue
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
        elif o==0xe5:
            a=self.fifo.pop(0) if rom[pc]==0xf5 else r[rom[pc]]
            pc+=1
        elif 0xa8<=o<=0xaf:r[o&7]=r[rom[pc]];pc+=1
        elif o==0x15:r[rom[pc]]=(r[rom[pc]]-1)&255;pc+=1
        elif o==0xc5:a,r[rom[pc]]=r[rom[pc]],a;pc+=1
        elif o==0x42:r[rom[pc]]|=a;pc+=1
        elif o==0x45:a|=r[rom[pc]];pc+=1
        elif o==0x44:a|=rom[pc];pc+=1
        elif 0x58<=o<=0x5f:a&=r[o&7]
        elif o in (0x20,0x30):
            assert 0xe0<=rom[pc]<=0xe7
            pc=rel(pc+1) if bool(a&(1<<(rom[pc]-0xe0)))==(o==0x20) else pc+2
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
