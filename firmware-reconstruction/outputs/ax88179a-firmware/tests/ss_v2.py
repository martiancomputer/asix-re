"""Offline validation of two actual payloads. No host device I/O."""
from pathlib import Path
import csv,hashlib,json,re,struct,sys
from itertools import product
from replay_core import CPU
import ep0
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'tools'))
from build_ss_v2 import sections,out
from read_ss_v2 import decode
assert __debug__, 'assertions required'
stock=(root/'build/reassembled-r4.bin').read_bytes()
sha=lambda b:hashlib.sha256(b).hexdigest()
assert sha(stock)=='aae3ae10bb1193c02ca4215c19c4ca0fa59416666b160785688eab07aa63dac7'
base=stock[512:512+78955]
def rows(table):
    with (root/'research/r4'/(table+'.csv')).open() as f:return list(csv.DictReader(f))
# This allow-list is independent of the assembler input.
LIMITS={0x8ffd:0x9068,0x9103:0x914a,0x3f84:0x3f89,0x46ec:0x470c,
 0x8d4d:0x8d81,0x8e8a:0x8e9b,0x8cb6:0x8cce,0x8d11:0x8d24,
 0x908b:0x90a3,0x33fb:0x340c,0x343a:0x344b,0x8dad:0x8dc5,
 0x10938:0x10940,0x10940:0x10948,0x10948:0x10950,0x3466:0x347e,
 0x3385:0x339d,0x4731:0x4749,0x8f07:0x8f1f,0x8ea6:0x8ebe,0x8ec6:0x8ede}
def crc(data):
    v=0
    for b in data:
        v^=b<<8
        for _ in range(8):v=((v<<1)^(0x1021 if v&32768 else 0))&65535
    return v
def norm(s):
    return re.sub(r'0x[0-9a-f]+',lambda m:hex(int(m[0],16)),s.replace('PSW','0xd0'))
def image(info):
    name=info['profile']
    b=(out/(name+'.offline.bin')).read_bytes()
    assert len(b)==len(stock)==79872
    assert struct.unpack_from('>II',b,4)==(512,78955)
    assert sha(b)==info['sha256']==(out/f'ghidra-{name}.sha256').read_text().strip()
    code=b[512:512+78955]
    assert crc(code)==int.from_bytes(b[12:14],'big')==int(info['crc16'],16)
    assert sum(struct.unpack_from('>10H',b))==65535
    blocks,lines,labels,starts,targets=sections(name)
    assert {a:a+len(v) for a,v in blocks.items()}==LIMITS
    covered={i for a,z in LIMITS.items() for i in range(a,z)}
    allowed={12,13,18,19}|set(range(0x341,0x363,2))|{512+x for x in covered}
    diff={i for i,(x,y) in enumerate(zip(b,stock)) if x!=y}
    assert diff<=allowed and code[0xf998:0x10000]==b'\xff'*1640
    assert all(code[a:LIMITS[a]]==v for a,v in blocks.items())
    assert code[0x141:0x163].decode('utf-16le')==info['tag']
    pcs={int(x['pc'],16) for x in rows('instructions')}
    valid=(pcs-covered)|starts
    assert targets<=valid and set(labels.values())<=starts
    for x in rows('edges'):
        p,t=int(x['source'],16),int(x['target'],16)
        if p not in covered:assert t in valid and (t not in covered or t in LIMITS)
    for x in rows('switches'):
        t=int(x['target'],16)
        assert t in valid and (t not in covered or t in LIMITS)
        assert not covered.intersection(range(int(x['start'],16),int(x['end_exclusive'],16)))
    for x in rows('vectors'):assert int(x['target'],16) in pcs-covered
    for x in rows('descriptors'):
        p=int(x['code'],16)
        if p!=0x13f:assert code[p:p+int(x['length'])]==bytes.fromhex(x['hex'])
    gh=(out/f'ghidra-{name}.txt').read_text()
    assert 'unresolved' not in gh
    dis=[l[5:].split(' ',1) for l in gh.splitlines() if l.startswith('CODE:')]
    assert [(int(p,16),norm(s)) for p,s in dis]==[(int(l[:5],16),norm(l[7:])) for l in lines]
    print(name,sha(b),'CRC',info['crc16'],len(lines),'decoded instructions including padding,',len(diff),'changed bytes,',len(covered),'code bytes allowed')
    return code
BUD,DIV,PH=0x14bb,0x14bd,0x14bf
COUNT,STATE,GATE,SPEED=0x2414,0x2534,0x241c,0x1800
fallback={COUNT:256,STATE:0x3fff0101,GATE:1,SPEED:0}
class Bus(dict):
    def __init__(self,values):
        super().__init__(values); self.ops=[]
    def __getitem__(self,k):
        v=super().__getitem__(k);self.ops.append(('read',k,v));return v
    def __setitem__(self,k,v):
        self.ops.append(('write',k,v));super().__setitem__(k,v)
    def writes(self):return [(k,v) for op,k,v in self.ops if op=='write']
initial=[tuple(int(x[k],16) for k in ('data_pc','xram'))+(int(x['length']),) for x in rows('init')]
def machine(code,phase=None):
    c=CPU();c.bind(code,0x7b3c,0x2c9c,-1);c.expected_bank=0;c.bus=Bus(fallback)
    for p,d,n in initial:c.mem[d:d+n]=code[p:p+n]
    if phase:c.mem[PH]=ord(phase)
    return c
def tick(c,due=False):
    if due:c.mem[DIV]=96
    end=c.run(0x3f84,stop=(0x3f8b,0x3f9d))
    assert end==(0x3f8b if c.mem[0x15] else 0x3f9d)
    assert not c.stack_bytes and c.end_regs[0x82:0x84]==b'\x15\x00' and c.end_acc==c.mem[0x15]
    assert c.writes<={BUD,DIV,PH}|set(range(0xbea,0xbf4))
    return chr(c.mem[PH])
def start(code):
    for a,b,g,d4 in product((0,1,0x80,255),(0,1,0x80,255),(0,1,0x80808080),(0,1)):
        results=[]
        for rom in (base,code):
            c=machine(rom)
            c.bus.update({0x260c:0x51a93bdc,0x2610:0xa57c12f0,GATE:g})
            c.mem[0xa5:0xa7]=bytes((a,b));c.mem[0xd4]=d4
            pc=c.run(0x9103,stop=(0x914a,0x916b))
            assert pc==(0x916b if d4 else 0x914a)
            results.append((c.bus.ops,c.end_regs[7]))
        assert results[0]==results[1]
        assert chr(c.mem[PH])==('A' if d4 else 'C')
        assert c.bus.writes()==([(k,v) for k,v in c.bus.writes() if k in (0x260c,0x2610)]+[(GATE,g|1),(SPEED,0)] if d4 else [])
    # Use actual masked compare routine 35FC. Mock only timer services,
    # expired deadline on first mismatch, and the unmodified debug logger.
    for bits,path1,path2 in product(range(16),(0,2),(0,2)):
        ops=[]
        for rom in (base,code):
            c=machine(rom)
            c.bus.update({0x3e50:path1,0x3e30:path2,0x3e14:1,0x3e10:0x1013f00|bits})
            c.stubs={p:lambda r:None for p in (0x458b,0x42b1,0x854,0x1079)}
            c.stubs[0x42b8]=lambda r:r.__setitem__(7,1)
            c.run(0x8ffd)
            assert c.bus.writes()==[(0x3e98,1),(0x3e98,0)]
            ops.append(c.bus.ops)
        assert ops[0]==ops[1]
        assert chr(c.mem[PH])==('C' if bits&12==12 else 'T')
        c.bus.update({0x260c:0,0x2610:0})
        c.run(0x9103,stop=(0x916b,))
        assert chr(c.mem[PH])==('A' if bits&12==12 else 'T')
    print('96 tuning/bypass and 64 reset/qualification comparisons matched stock bus operations')
def gates(code,once):
    expected=[(GATE,0),(GATE,1)] if once else []
    result='R' if once else 'O'
    n=0
    c=machine(code,'A')
    for count,state,gate,speed in product((0,1,4,7,8,256,257,512,0x7000100,0x1000100,0xffffffff),
           (0,1,5,6,13,0x3fff0101,0x3fff010d,255),(0,1,3,0x10001,0xffffffff),
           (0,1,2,3,4,5,6,7,8,0x100,0x02000000,0x02000003,0x02040004)):
        c.bus=Bus({COUNT:count,STATE:state,GATE:gate,SPEED:speed})
        c.mem[PH]=80;c.mem[BUD]=97
        selected=count==256 and state&63==1 and gate==1
        assert tick(c,True)==(('L' if speed else result) if selected else 'A')
        assert c.bus.writes()==(expected if selected and not speed else [])
        n+=1
    for cls,config,d4,pending in product((0,1,2,3,255),(0,1,2,3,256),(0,1,2,255),(0,1)):
        c=machine(code,'P');c.mem[0x772]=cls;c.mem[0x1496:0x1498]=config.to_bytes(2,'big')
        c.mem[0xd4]=d4;c.mem[0x15]=pending
        assert tick(c,True)==('P' if pending else 'L' if cls or config or d4!=1 else result)
        if pending or cls or config or d4!=1:assert not c.bus.ops
    for codepoint in range(256):
        c=machine(code);c.mem[PH]=codepoint
        tick(c,True)
        if codepoint not in (65,80):assert not c.bus.ops and c.mem[PH]==codepoint
    for flag in range(256):
        c=machine(code,'P')
        c.mem[0x1670]=flag;c.mem[0x1677]=flag
        for a,z in ((0x8d4d,0x8d81),(0x46ec,0x470c)):
            assert c.run(a,stop=(z,))==z and not c.bus.ops
    for address,cls in ((0x10938,1),(0x10940,2),(0x10948,3)):
        for phase in 'CAPTXLRO':
            c=machine(code,phase);c.run(address)
            assert c.mem[0x772]==cls and chr(c.mem[PH])==('L' if phase in 'AP' else phase)
            assert c.writes<={PH,0x772}
    for word in (0,0x61f1):
        c=machine(code,'P');c.bus.update({0x3404:word})
        assert c.run(0x8d92,stop=(0x8dc5,))==0x8dc5
        assert c.mem[0x772]==(2 if word&16 else 3) and tick(c,True)=='L'
    c=machine(code,'A')
    for i in range(64):assert tick(c)==('A' if i<31 else 'P' if i<63 else result)
    for _ in range(250):assert tick(c)==result
    assert c.bus.writes()==expected
    assert decode(bytes(c.mem[0x149d:0x14c1]))['phase']==result
    c=machine(code,'A');c.bus.update({COUNT:7})
    for i in range(2048):assert tick(c)==('A' if i<2047 else 'X')
    assert len(c.bus.ops)==63 and not c.bus.writes()
    for phase in 'APRLXOT':
        c=machine(code,phase);c.bus.update({0x260c:0,0x2610:0})
        c.run(0x9103,stop=(0x916b,))
        assert chr(c.mem[PH])==('L' if phase in 'AP' else phase)
        assert tick(c,True) not in 'AP'
    print(n,'register combinations, 200 software guards, token domain, both old retry sites, speed commits, loop budget and reentry passed')
def integrated(code,once):
    # Real register values came from a settled, high-speed R4 capture.
    # Replay as seeds only. No claim these are the physical power-on values.
    captured={int(k,16):int(v,16) for k,v in json.loads((root/'tests/ss_v2_registers.json').read_text()).items()}
    extra={a:0 for a in (0x3444,0x3418,0x341c,0x253c,0x2540,0x1100,0x1088)}
    for gate,ready in product((0,1),(0x1013f0f,0x1013f0b,0x1013f07,0x1013f03)):
        transactions=[]
        for rom in (base,code):
            c=machine(rom)
            c.step_limit=12000
            c.bus=Bus({**captured,**extra,GATE:gate,0x3e10:ready})
            c.stubs={p:lambda r:None for p in (0x458b,0x42b1,0x854,0x1079)}
            c.stubs[0x42b8]=lambda r:r.__setitem__(7,1)
            assert c.run(0x9074,1) is None
            assert all(pc in c.trace for pc in (0x8ffd,0x3556,0x9103,0x90bb,0x109db,0x90b5))
            transactions.append(c.bus.ops[:])
        assert transactions[0]==transactions[1]
        assert [v for k,v in c.bus.writes() if k==GATE]==[1]
        assert not c.mem[0x772] and not any(c.mem[0x1496:0x1498])
        assert c.bus.get(SPEED)==0
        c.bus.ops.clear()
        if ready&12!=12:
            for _ in range(64):assert tick(c)=='T'
            assert not c.bus.ops
            continue
        for _ in range(32):tick(c)
        assert chr(c.mem[PH])=='P' and not c.bus.writes()
        # A transient counter invalidates the first qualifying sample.
        c.bus.update({COUNT:8});assert tick(c,True)=='A'
        c.bus.update({COUNT:256});assert tick(c,True)=='P'
        assert tick(c,True)==('R' if once else 'O')
        assert c.bus.writes()==([(GATE,0),(GATE,1)] if once else [])
    print('Eight full 9074-to-RET runs matched R4 startup transactions, including both gate levels, timeout lockout and transient rejection')
def native(code,once):
    # Run 7B3C / 2C9C themselves. Only the peripheral completion is synthetic.
    peak=0
    for ie,cy,interrupt_at in product((0,1,128,255),(0,1),range(5)):
        c=machine(code,'P');c.mem[DIV]=96
        c.bind(code,-1,-2,-3)
        regs={i:0x80+i for i in range(8)}
        regs.update({0xa8:ie,0xd0:cy<<7})
        def peripheral(pc,r,a,carry):
            if pc not in (0x7b76,0x2ce1):return
            addr=(r[0xa6]<<10)|(r[0xa7]<<2)
            assert r[0xa4]==1 and not r[0xa8]&128
            if pc==0x7b76:
                assert r[0xa5]==2
                c.mem[0xc3f:0xc43]=c.bus[addr].to_bytes(4,'big')
                if len(c.bus.ops)==interrupt_at:c.mem[0x15]=1
            else:
                assert r[0xa5]==1 and c.mem[PH]==ord('R')
                c.bus[addr]=int.from_bytes(c.mem[0xdff:0xe03],'big')
            r[0xa4]=0
        c.observer=peripheral
        end=c.run(0x3f84,stop=(0x3f8b,0x3f9d),direct=regs)
        assert end==(0x3f8b if interrupt_at else 0x3f9d)
        assert not c.stack_bytes and c.end_carry==cy
        assert all(c.end_regs[k]==v for k,v in regs.items())
        assert [addr for op,addr,v in c.bus.ops[:4]]==[COUNT,STATE,GATE,SPEED]
        assert c.bus.writes()==([(GATE,0),(GATE,1)] if once and not interrupt_at else [])
        assert chr(c.mem[PH])==('L' if interrupt_at else 'R' if once else 'O')
        assert c.writes<={PH,DIV,BUD}|set(range(0xbea,0xbf4))|set(range(0xc3f,0xc43))|set(range(0xdff,0xe03))
        peak=max(peak,c.max_stack)
    print('40 SFR replays including pending flag injected during each guard read. Peak modeled stack increase',peak,'bytes')
def history(code,once):
    # These came from flashless, already-attached runs. No simultaneous
    # pre-attach speed record exists. Explicitly separate each counterfactual.
    records=json.loads((root/'tests/ss_v2_captures.json').read_text())
    total=0
    for n,seq,(finalspeed,gate,finalstate) in records:
        assert (finalspeed,gate,finalstate)==(0x2000003,1,0x3fff0101)
        assert seq[-1]==[256,finalstate]
        for _ in range(n):
            total+=1
            c=machine(code,'A')
            c.bus.update({GATE:gate,SPEED:finalspeed})
            for count,state in seq:
                c.bus.update({COUNT:count,STATE:state})
                assert tick(c,True) in 'AL'
            assert tick(c,True)=='L' and not c.bus.writes()
            # Synthetic unselected start, second final reading held constant.
            c=machine(code,'A')
            for count,state in seq:
                c.bus.update({COUNT:count,STATE:state})
                tick(c,True)
            assert not c.bus.writes() and chr(c.mem[PH])=='P'
            assert tick(c,True)==('R' if once else 'O')
            assert c.bus.writes()==([(GATE,0),(GATE,1)] if once else [])
    assert total==361
    print(total,'transition histories with recorded final HS word inhibited. Separate synthetic speed-zero and repeated-final-state tests passed')
def regress(code):
    ep0.code=code
    for req in range(256):ep0.check(struct.pack('<BBHHH',req,255-req,0x1234,0xabcd,0x5678))
    for reg,v in ((0xfd,1),(0xfe,0),(0xff,7),(0xfc,0x84)):
        c=ep0.check(struct.pack('<BBHHH',0xc0,0x2a,reg,1,1))
        assert c.run(0x10843,stop=(0xb4ba,))==0xb4ba and c.mem[0x8a8]==v
    for p in (0x3385,0x33fb,0x343a,0x3466,0x4731,0x8cb6,0x8d11,0x8e8a,0x8ea6,0x8ec6,0x8f07,0x908b):
        c=machine(code,'P')
        assert c.run(p,stop=(LIMITS[p],))==LIMITS[p] and not c.writes and not c.bus.ops
    c=machine(code)
    assert decode(c.mem[0x149d:0x14c1])['phase']=='C'
    for bad in (base[0x13f:0x163],code[0x13f:0x162],code[0x13f:0x161]+b'?\x00'):
        try:decode(bad)
        except ValueError:continue
        raise AssertionError('accepted invalid descriptor')
    print('256 EP0 setup types, four version bytes, log bypasses and descriptor validation passed')
if __name__=='__main__':
    cases=json.loads((out/'manifest.json').read_text())
    assert [r['profile'] for r in cases]==['observe','once']
    for info in cases:
        code=image(info)
        once=info['profile']=='once'
        start(code);integrated(code,once);gates(code,once);native(code,once);history(code,once);regress(code)
    print('OFFLINE PASS. No physical timing, enumeration or Ethernet traffic measured.')
