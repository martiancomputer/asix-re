"""Offline verification. No USB imports, hardware access, or deployment operations."""
import csv,struct,hashlib,binascii,json,subprocess,tempfile,re
from pathlib import Path
from model import Model,rom
from build import out,here,sha
if not __debug__:raise RuntimeError('Assertions required')
manifest=json.loads((out/'manifest.json').read_text())
def norm(line):
 return re.sub('0x[0-9a-fA-F]+',lambda m:hex(int(m[0],16)),line)
class Boot(Model):
 def boot(self,code,tick=0,params=None,broken=False):
    self.code=code
    self.count=0;self.tick=tick
    self.mem[0x149d:0x14c1]=code[0x13f:0x163]
    if params:
        for k,v in params.items():self.mem[k]=v
    if broken:self.bus[0,0x3e10]=self.bus[0,0x3e14]=0
    self.depth=0
    assert self.go(0x3f1e,0x3f23)==0x3f23 and self.pending==([],[])
    return self
 def hook(self,pc,r,a):
    if pc==0x2531 and r[7] in (6,7):
        assert r[7]==(7,6,7)[self.count%3]
        v=(self.tick+self.count//3)&65535
        r[7]=v&255 if r[7]==6 else v>>8
        self.count+=1
        return True
    return super().hook(pc,r,a)

def controllers(c):
 return [e for e in c.events if e[0].startswith('controller')]
def values(c,k):return [v for op,a,v in controllers(c) if op=='controller-write' and a==k]
def verify(profile):
 m=manifest[profile]
 raw=(out/f'{profile}500.offline.bin').read_bytes()
 assert len(raw)==79872 and raw[:4]==bytes.fromhex('5aa50100')
 assert sha(raw)==m['sha256']==(out/f'{profile}.sha256').read_text().strip()
 assert sum(struct.unpack_from('>10H',raw))==65535
 start,size,crc=struct.unpack_from('>IIH',raw,4)
 assert (start,size)==(512,78955)
 code=raw[start:start+size]
 assert binascii.crc_hqx(code,0)==crc and sha(code)==m['payload_sha256']
 assert code[0x13f:0x141]==b'\x24\x03' and code[0x141:0x163].decode('utf-16le')==m['tag']
 assert code[:0x13f]==rom[:0x13f] and code[0x163:0x827]==rom[0x163:0x827]
 dis={int(line[5:11],16):norm(line[12:]) for line in (out/f'{profile}.ghidra').read_text().splitlines() if line.startswith('CODE:')}
 lst={}; allowed=set(range(0x141,0x163))
 for line in (out/f'{profile}.lst').read_text().splitlines():
    a,b,op=line.split(None,2);a=int(a,16);b=bytes.fromhex(b)
    assert code[a:a+len(b)]==b and dis[a]==norm(op),(line,dis.get(a))
    lst[a]=len(b)
    allowed.update(range(a,a+len(b)))
 assert len(lst)==len(dis)==m['instructions']
 assert all(i in allowed for i,(a,b) in enumerate(zip(rom,code)) if a!=b)
 assert code[0x2531:0x2541]==bytes.fromhex('d310af01c3c0d08fb6afb7d0d092af22')
 print(profile,'Ghidra',len(lst),'instructions, container and descriptor verified')
 for addr,n in m['sections'].items():
    a=int(addr,16)
    if a==0x3f20:continue
    c=Boot();c.code=code
    assert c.go(a,a+n)==a+n and c.trace==[a] and not c.events
 for flags in ({0xd4:0},{0x76f:1},{0x772:1},{0x772:2},{0x772:3}):
    ref=Boot().boot(rom,params=flags)
    z=Boot().boot(code,params=flags)
    assert z.events==ref.events and z.count==0 and 0x9233 not in z.trace
    assert z.mem[0x14bf]==ord('X')
 print(profile,'8 diagnostic skips and 5 bypass cases verified')
 for t in (0,1,254,255,256,65035,65036,65535):
    for broken in (0,1):
        z=Boot().boot(code,t,broken=broken)
        ref=Boot().boot(rom,broken=broken)
        assert z.count==1503 and z.mem[0x14bf]==ord('D')
        assert z.trace.count(0x9074)==z.trace.count(0x9139)==1
        assert values(z,0x3e98)==[1,0] and values(z,0x241c)==[1]
        assert z.trace.count(0x9233)==z.trace.count(0xa324)==int(profile=='park')
        assert not z.mem[0x76f]
        if profile=='delay':assert z.events==ref.events
        else:
            assert z.trace.index(0x9233)<z.trace.index(0xa324)<z.trace.index(0x9074)
            assert z.bus[64,0x300]&0x8000 and z.pbus[0x1920]&0x600==0x600
        assert z.mem[0x14c0]==0 and z.mem[0x149d:0x149f]==b'\x24\x03'
        if t==0 and not broken:
            print(profile,'modeled peak stack excluding ISR and hardware stubs',z.depth,'stock',ref.depth)
            with (out/f'{profile}-events.csv').open('w') as f:
                w=csv.writer(f);w.writerow(['event','address','model_value'])
                for kind,k,v in z.events:w.writerow([kind,hex(k),hex(v)])
 print(profile,'16 full hook-to-3F23 replays passed, including readiness timeout stubs')
for name in manifest:verify(name)
with tempfile.TemporaryDirectory() as d:
 exe=Path(d)/'clock-test'
 subprocess.run(['cc','-std=c11','-Wall','-Wextra','-Werror','-O2',str(here/'clock_test.c'),'-o',str(exe)],check=True)
 result=subprocess.check_output([str(exe),str(out/'delay500.offline.bin'),str(out/'park500.offline.bin')],text=True)
 (out/'clock-tests.csv').write_text(result)
 rows=list(csv.DictReader(result.splitlines()))
 assert len(rows)==64
 print('64 binary timer tests passed, including full 1048576-sample expiry, torn reads, wrap and EA restoration')
