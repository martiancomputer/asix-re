"""Run both assembled policies in the flat ISA emulator, mocking only bus transfers."""
from pathlib import Path
from itertools import product
import csv,hashlib,json,sys,re,struct
from replay_core import CPU
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'tools'))
from build_ss_recovery import out,sections
original=(root/'build/reassembled-r4.bin').read_bytes()
manifest=json.loads((out/'manifest.json').read_text())
TOKEN=0x14bf
SPEED=0x772
class Bus(dict):
    def __init__(self,values):
        super().__init__(values)
        self.ops=[]
    def __getitem__(self,k):
        v=super().__getitem__(k);self.ops.append(('IN',k,v));return v
    def __setitem__(self,k,v):
        self.ops.append(('OUT',k,v))
        super().__setitem__(k,v)
def machine(code,token=65,speed=0,counter=256,state=1,hw=0,gate=1):
    c=CPU()
    c.bind(code,0x7b3c,0x2c9c,-1)
    c.expected_bank=0
    c.mem[TOKEN]=token;c.mem[SPEED]=speed
    c.bus=Bus({0x2414:counter,0x2534:0x3fff0100|state,0x1800:hw,0x241c:gate})
    return c
def step(c):
    assert c.run(0x8d4d,stop=(0x8d81,))==0x8d81
    assert set(c.writes)<=set(range(0xbea,0xbf4))|{TOKEN}
    assert all(i in (0x2414,0x2534,0x1800,0x241c) for _,i,_ in c.bus.ops)
def crc(b):
    v=0
    for x in b:
        v ^= x<<8
        for _ in range(8):v=((v<<1)^(0x1021 if v&0x8000 else 0))&65535
    return v
def check_image(r):
    name=r['profile']
    b=(out/(name+'.offline.bin')).read_bytes()
    assert len(b)==len(original)==79872
    assert hashlib.sha256(b).hexdigest()==r['sha256']
    code=b[512:512+78955]
    assert crc(code)==int.from_bytes(b[12:14],'big')
    assert sum(struct.unpack_from('>10H',b))==65535
    parts,lines,_,starts,targets=sections(name)
    allowed={12,13,18,19}|set(range(0x341,0x363))
    for a,v in parts.items():
        assert code[a:a+len(v)]==v
        allowed.update(range(512+a,512+a+len(v)))
    assert all(a==z or i in allowed for i,(a,z) in enumerate(zip(b,original)))
    assert b[0x341:0x363].decode('utf-16le')==r['tag'] and code[0x161]==67
    assert code[0x9139:0x913c]==bytes.fromhex('1190bb')
    assert code[0xf998:0x10000]==b'\xff'*1640
    path=out/f'ghidra-{name}.txt'
    dis=path.read_text()
    assert 'unresolved' not in dis
    gh=[l[5:].split(' ',1) for l in dis.splitlines() if l.startswith('CODE:')]
    def normalized(s):return re.sub(r'0x[0-9a-f]+',lambda m:hex(int(m[0],16)),s)
    assert [(int(a,16),normalized(t)) for a,t in gh]==[(int(l[:5],16),normalized(l[7:])) for l in lines]
    return code
def test(r):
    code=check_image(r)
    name=r['profile']
    # State guards, including the observed stable HS/SS values and unknowns.
    count=0
    for token,prior,counter,state,speed in product((65,67,76,79,82,0,255),(0,1,2,3,255),(0,1,7,8,256,257,512,65535),(0,1,5,6,13,65,255),(0,1,2,3,4,5,7,8,0x02000003,0x02040004)):
        c=machine(code,token,prior,counter,state,speed)
        eligible=(token==65 and prior==0 and counter==256 and state==1 and speed==0)
        step(c)
        expected=(82 if name=='once' else 79) if eligible else token
        assert c.mem[TOKEN]==expected and c.mem[SPEED]==prior
        assert [v for op,k,v in c.bus.ops if op=='OUT']==([0,1] if eligible and name=='once' else [])
        assert all(k==0x241c for op,k,v in c.bus.ops if op=='OUT')
        count+=1
    for t in range(256):
        c=machine(code,t,gate=0x80000004)
        assert c.run(0x9136,stop=(0x913c,))==0x913c
        assert c.mem[TOKEN]==(65 if t==67 else t)
        assert c.bus.ops==[('IN',0x241c,0x80000004),('OUT',0x241c,0x80000005)]
        for j,p in enumerate((0x10938,0x10940,0x10948),1):
            c=machine(code,t);c.run(p)
            assert c.mem[SPEED]==j and c.mem[TOKEN]==(76 if t==65 else t)
            assert c.writes<={SPEED,TOKEN} and not c.bus.ops
    for gate in (0,1,0xa8000001,0xffffffff):
        c=machine(code,gate=gate)
        step(c)
        first=c.bus.ops.copy()
        for _ in range(20):step(c)
        assert c.bus.ops==first
        writes=[v for op,k,v in first if op=='OUT']
        assert writes==([gate&~1,gate|1] if name=='once' else [])
    for entry,exitpc in ((0x343a,0x344b),(0x414d,0x4166),(0x8dad,0x8dc5)):
        c=machine(code)
        assert c.run(entry,stop=(exitpc,))==exitpc and not c.writes and not c.bus.ops
    print(name,count,'guard cases, 256 initial tokens, 768 speed commits, repeated events, branch skips and Ghidra listing passed')
if __name__=='__main__':
    assert __debug__
    for r in manifest:test(r)
    from read_ss_recovery import decode
    for r in manifest:
        ending='O' if r['profile']=='observe' else 'R'
        for token in 'CAL'+ending:
            b=bytes((36,3))+(r['tag'][:-1]+token).encode('utf-16le')
            assert decode(b)['marker']==token
        for bad in (b'',b[:-1],bytes((36,3))+'Network_Interface'.encode('utf-16le'),b[:-2]+b'?\x00'):
            try:decode(bad)
            except ValueError:pass
            else:raise AssertionError('accepted invalid descriptor')
    print('Readout decoder passed eight states and eight negative cases')
