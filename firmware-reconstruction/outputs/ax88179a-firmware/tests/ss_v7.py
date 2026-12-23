"""Offline validation of two actual payloads. No host device I/O."""
from pathlib import Path
import csv,hashlib,json,re,struct,sys
from itertools import product
from replay_core import CPU

import ep0
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'tools'))
from build_ss_v7 import sections,out
from read_ss_v7 import decode,window,BINS,SOURCES,USES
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
sites=[0x721c,0x723f,0x733b,0x4e8c,0x1088a,0x110df,0x1ea8,0x1f12,0x3a24,0xda59,0xdbc6,0x3b78,0x3b9c,0x2159,0x22eb,0x47cd,0x487c,0x48d2,0x4918,0x493b,0x4962,0x498d,0x49ad,0x49d4,0x49fb,0x4a22,0x88d9,0x88fa,0x8a15,0x8a35,0xbb39,0xbb69,0xbb9d,0xbbd5,0xbc54,0x9326,0x1f53,0x210a]
LIMITS.update({k:k+24 for k in sites})
LIMITS.update({0x10929:0x10930,0x109e2:0x109e5,0xc308:0xc30b})
LIMITS.update({0x1079:0x128f,0x1369:0x13b6,0xaf19:0xaf1c,0x33d3:0x33d8,0x3412:0x3417,0x8d81:0x8d92,0x33ee:0x33f3,0x342d:0x3432})
LIMITS.update({0x2cb1:0x2cb5,0x12d3:0x1362,0x3421:0x3424,0x3435:0x3438,0x8fb4:0x8fb7})
LIMITS.update({0x1003:0x102c,0x1036:0x1073})
tagged_sites=[0x33e2,0x4575,0x477b,0x4805,0x486a,0x8d4a,0x8e4a,0x8e77,0x8f59]
LIMITS.update({a-2:a+3 for a in tagged_sites})
EXTRA={23:[0x3568,0x359a,0x35d0,0x352e,0x47aa,0x481b,0x8c93,0x8cf7,0x40eb,0x430a,0x4393,0x36bc,0x3c4a,0x3947,0x391c,0x5225,0x71ed,0x71cf],24:[0x3324,0x3d3c,0x8c01],17:[0x3f3d,0x3f73,0x23e1,0x4608,0x4629,0x4841,0x48fc,0x9276,0x3979]}
for n,sites2 in EXTRA.items():LIMITS.update({k:k+n for k in sites2})
LIMITS.update({k:k+3 for k in (0x9074,0x907a,0x907d,0x90a3,0x90b0,0x31e5,0x3208,0x3248,0x8d96,0x3f8b)})
LIMITS.update({k:k+5 for k in USES})
def crc(data):
    v=0
    for b in data:
        v^=b<<8
        for _ in range(8):v=((v<<1)^(0x1021 if v&32768 else 0))&65535
    return v
def norm(s):
    return re.sub(r'0x[0-9a-f]+',lambda m:hex(int(m[0],16)),s.replace('ADD A,A','ADD A,0xe0').replace('PUSH B','PUSH 0xf0').replace('POP B','POP 0xf0').replace('PSW','0xd0').replace('DPX','0x93').replace('DPH','0x83').replace('DPL','0x82'))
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
    allowed={12,13,18,19}|set(range(0x341,0x363))|{512+x for x in covered}
    diff={i for i,(x,y) in enumerate(zip(b,stock)) if x!=y}
    assert diff<=allowed and code[0xf998:0x10000]==b'\xff'*1640
    assert all(code[a:LIMITS[a]]==v for a,v in blocks.items())
    assert code[0x141:0x163].hex()==info['tag']
    pcs={int(x['pc'],16) for x in rows('instructions')}
    valid=(pcs-covered)|starts
    assert targets<=valid and set(labels.values())<=starts
    for x in rows('edges'):
        p,t=int(x['source'],16),int(x['target'],16)
        if p not in covered:assert t in valid and (t not in covered or t in LIMITS)
    for x in rows('switches'):
        if int(x['call'],16)==0x128b:
            assert code[0x128b:0x128f]==bytes(4) and code[0x1079:0x107d]==bytes.fromhex('e4fffe22')
            continue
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
def tick(c,due=False,now=0):
    if due:c.mem[DIV]=96
    end=c.run(0x3f84,stop=(0x3f8b,0x3f9d),direct={0xb7:now&255,0xa8:129})
    assert end==(0x3f8b if c.mem[0x15] else 0x3f9d)
    assert not c.stack_bytes and c.end_regs[0x82:0x84]==b'\x15\x00' and c.end_acc==c.mem[0x15]
    assert c.writes<=set(range(0x1260,0x13ae))|set(range(0x14a3,0x14c0))|set(range(0xbea,0xbf4))|(set(range(0xdff,0xe03)) if c.writer==-2 else set())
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
def integrated(code):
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
        assert [k for k in transactions[0] if k[0]=='write']==[k for k in transactions[1] if k[0]=='write']
        assert c.mem[0x12dc:0x12e4]==ready.to_bytes(4,'big')+bytes.fromhex('00000001')
        if ready&12==12:assert c.mem[0x12e4:0x12ec]==c.mem[0x12dc:0x12e4]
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
        assert tick(c,True,246)=='H'
        assert tick(c,now=295)=='H'
        assert tick(c,now=296)=='M'
        assert tick(c,now=336)=='M'
        assert tick(c,now=536)=='R'
        assert c.bus.writes()==[(GATE,0),(GATE,1)]
    print('8 integrated startup comparisons incl. timeout and rollover passed')
def fresh(code):
    c=machine(code,'A')
    c.bus.update({0x3e10:0x1013f0f,0x3e14:1,0x3e30:0x208,0x3e00:0x16411020,0x3e08:0,0x3e50:0x48})
    return c
def record(c):
    return decode(bytes(c.mem[0x149d:0x14c1]))
def timing(code):
    for t in range(256):
        c=fresh(code)
        assert tick(c,True,t-20)=='P' and tick(c,True,t)=='H'
        c.mem[0x15]=t&1
        for dt in (0,1,17,44,49):assert tick(c,now=t+dt)=='H'
        assert c.bus.writes()==[(GATE,0)]
        late=t%9
        assert tick(c,now=t+50+late)=='M'
        assert record(c)['hold_ticks']==50+late
        assert tick(c,now=t+89+late)=='M'
        assert tick(c,now=t+90+late)=='M'
        assert tick(c,now=t+290+late)=='R'
        assert record(c)['end_ticks']==240
        assert c.bus.writes()==[(GATE,0),(GATE,1)]
    c=fresh(code)
    tick(c,True,-20);tick(c,True,0)
    for i in range(16383):assert tick(c)=='H'
    assert tick(c)=='M' and record(c)['watchdog_release']
    for i in range(16383):assert tick(c)=='M'
    assert tick(c)=='F' and c.bus.writes()==[(GATE,0),(GATE,1)]
    print('256 timer origins, wrapped deadlines, pending events, late service and real 16384-pass watchdog limits passed')
def guard(code):
    c=fresh(code);n=0
    for count,state,gate,speed in product((0,1,4,7,8,256,257,512,0x7000100,0x1000100,0xffffffff),
        (0,1,5,6,13,0x3fff0101,0x3fff010d,255),(0,1,3,0x10001,0xffffffff),
        (0,1,2,3,4,5,6,7,8,0x100,0x02000000,0x02000003,0x02040004)):
        c.bus=Bus({COUNT:count,STATE:state,GATE:gate,SPEED:speed,0x3e10:0,0x3e14:1})
        c.mem[PH]=80;c.mem[0x12f4]=236;c.mem[BUD]=97;c.mem[0x14b4]=0
        valid=count==256 and state&63==1 and gate==1
        assert tick(c,True)==(('L' if speed else 'H') if valid else 'A')
        assert c.bus.writes()==([(GATE,0)] if valid and not speed else [])
        n+=1
    for cls,cfg,flag,pending in product((0,1,2,3,255),(0,1,2,3,256),(0,1,2,255),(0,1)):
        c=fresh(code);c.mem[PH]=80;c.mem[0x12f4]=236;c.mem[0x772]=cls;c.mem[0x1496:0x1498]=cfg.to_bytes(2,'big')
        c.mem[0xd4]=flag;c.mem[0x15]=pending;c.mem[0x12f4]=236
        assert tick(c,True)==('P' if pending else 'L' if cls or cfg or flag!=1 else 'H')
        if pending or cls or cfg or flag!=1:assert not c.bus.ops
    for cls,entry in enumerate((0x10938,0x10940,0x10948),1):
        for ph in 'APHTLMNRXF':
            c=fresh(code);c.mem[PH]=ord(ph);c.run(entry)
            assert c.mem[0x772]==cls and chr(c.mem[PH])==('L' if ph in 'AP' else ph)
    print(n,'register guards, 200 software guards and 30 speed lock cases passed')
def speeds(code):
    for v in range(256):
        for p,z in [(0x109e2,0x109e5),(0x33af,0x33b2),(0x108f8,0x108fb),(0x92ae,0x92b1),(0xc308,0xc30b)]:
            c=fresh(code)
            c.bus.update({SPEED:0x12340000|v})
            regs={4:0x18,5:0,6:0xb6,0x82:17,0x83:21,0x93:1,0xd0:128}
            if p==0xc308:regs[7]=0
            assert c.run(p,v,stop=(z,),direct=regs)==z
            assert not c.stack_bytes and c.end_carry==1
            assert c.mem[0x14b4]==v&7
            assert c.end_regs[0x82:0x84]==bytes((17,21)) and c.end_regs[0x93]==1
            if p==0x109e2:assert c.end_acc==v&7 and c.end_regs[6:8]==bytes((0xb6,v))
            elif p==0xc308:assert c.end_regs[4:8]==bytes((18,52,0,v))
            else:assert c.end_acc==0 and c.end_regs[6:8]==bytes((0,v&7))
            c.run(0x10929,5)
            assert c.mem[0x14b4]==((v&7) or 5)
    print('1280 speed read hooks passed, including first nonzero latch and displaced register semantics')
def native(code):
    peak=0
    for ie,cy,interrupt in product((0,1,128,255),(0,1),range(5)):
        c=fresh(code);c.mem[PH]=80;c.mem[0x12f4]=236;c.mem[DIV]=96
        c.bind(code,-1,-2,-3)
        regs={i:0x80+i for i in range(8)}
        regs.update({0xa8:ie,0xd0:cy<<7})
        def peripheral(pc,r,a,carry):
            if pc==0x253a:assert r[0xb6]==6 and not r[0xa8]&128
            if pc not in (0x7b76,0x2ce1):return
            addr=(r[0xa6]<<10)|(r[0xa7]<<2)
            assert r[0xa4]==1 and not r[0xa8]&128
            if pc==0x7b76:
                assert r[0xa5]==2
                c.mem[0xc3f:0xc43]=c.bus[addr].to_bytes(4,'big')
                if len(c.bus.ops)==interrupt:c.mem[0x15]=1
            else:
                assert r[0xa5]==1 and c.mem[PH]==ord('H') and addr==GATE
                c.bus[addr]=int.from_bytes(c.mem[0xdff:0xe03],'big')
                c.bus.update({COUNT:0,STATE:5 if c.bus.get(addr) else 1})
            r[0xa4]=0
        c.observer=peripheral
        for dt,ph in [(0,'H'),(49,'H'),(50,'M'),(90,'M'),(150,'M'),(250,'M'),(288,'M'),(290,'R')]:
            regs[0xb7]=(224+dt)&255
            if dt==49:c.mem[0x15]=1
            end=c.run(0x3f84,stop=(0x3f8b,0x3f9d),direct=regs)
            assert end==(0x3f8b if c.mem[0x15] else 0x3f9d)
            assert not c.stack_bytes and c.end_carry==cy
            assert all(c.end_regs[k]==v for k,v in regs.items())
            assert chr(c.mem[PH])==('L' if interrupt else ph)
            assert c.writes<=set(range(0x1260,0x13ae))|set(range(0x14a3,0x14c0))|set(range(0xbea,0xbf4))|set(range(0xc3f,0xc43))|set(range(0xdff,0xe03))
            peak=max(peak,c.max_stack)
        assert c.bus.writes()==([] if interrupt else [(GATE,0),(GATE,1)])
    print('40 native bus and selector sequences passed, max additional modeled stack',peak)
def boundaries(code):
    for p in sites:
        assert base[p:p+5]==bytes.fromhex('900000bfe0') and base[p+15:p+17]==b'\x7b\x81' and base[p+21:p+24]==bytes.fromhex('111079')
        assert base[p+7:p+12]==bytes.fromhex('900000ade0')
        c=fresh(code)
        assert c.run(p,stop=(p+24,))==p+24 and not c.writes and not c.bus.ops
    ep0.code=code
    for typ in range(256):ep0.check(struct.pack('<BBHHH',typ,255-typ,0x1234,0xabcd,0x5678))
    for reg,v in ((0xfd,1),(0xfe,0),(0xff,7),(0xfc,0x84)):
        c=ep0.check(struct.pack('<BBHHH',0xc0,0x2a,reg,1,1))
        assert c.run(0x10843,stop=(0xb4ba,))==0xb4ba and c.mem[0x8a8]==v
    print('38 guarded print slots, 256 setup conversions and R4 version bytes passed')
def page(c,length):
    c.mem[0x8ab]=4
    c.mem[0x8ac:0x8ae]=c.mem[0x1544:0x1546]=length.to_bytes(2,'big')
    c.mem[0xbf]=0
    assert c.run(0xaf18,stop=(0xb4ba,),direct={0x82:0xab,0x83:8})==0xb4ba
    assert c.mem[9]==1 and c.mem[16:18]==length.to_bytes(2,'big')
    addr=int.from_bytes(c.mem[10:12],'big');n=int.from_bytes(c.mem[14:16],'big')
    return addr,bytes(c.mem[addr:addr+n])
def packets(c):
    return window(page(c,36)[1],page(c,0x1a0)[1],page(c,0x1ae)[1])
def opened(code,t):
    c=fresh(code)
    assert tick(c,True,t-70)=='P' and tick(c,True,t-50)=='H'
    c.bus.update({COUNT:1,STATE:5})
    assert tick(c,now=t)=='M'
    return c
def pages(code):
    assert code[0x65e:0x7ee]==bytes(400)
    for limit in range(256):
        c=machine(code);c.mem[0x1162]=limit;c.bus.update({0x260c:0,0x2610:0})
        c.run(0x9103,stop=(0x916b,))
        assert chr(c.mem[PH])==('A' if limit<=12 else 'C')
        c.mem[PH]=82;c.mem[0x1260]=160
        for length in (0x1a0,0x1ae):
            addr,data=page(c,length)
            assert addr==((0x1260 if length==0x1a0 else 0x1300) if limit<=12 else 0x149d)
            assert len(data)==(length%256 if limit<=12 else 36)
    c=opened(code,0)
    for length in (0x1a0,0x1ae):assert page(c,length)[0]==0x149d
    tick(c,now=240)
    for length in (*range(513),0x8000,0xffff):
        addr,data=page(c,length)
        if length in (0x1a0,0x1ae):assert addr in (0x1260,0x1300) and len(data)==length%256
        else:assert addr==0x149d and len(data)==min(length,36)
    print('256 allocation bounds, 515 descriptor lengths, incomplete trace lockout and exact EP0 staging passed')
def brackets(code):
    for branch,key,cls in ((0x3412,'HS_branch',2),(0x33d3,'FS_branch',3)):
        t=241;c=opened(code,t)
        c.bus.update({COUNT:7,STATE:6,0x3e30:0x208,0x3e50:0x4a})
        c.run(0x10929,3 if cls==2 else 1,direct={0xb7:(t+65)&255})
        c.bus.ops.clear()
        assert c.run(branch,stop=(0x34d0,),direct={0xb7:(t+67)&255})==0x34d0
        ref=machine(base);ref.bus.update({COUNT:7,STATE:6,0x3e30:0x208,0x3e50:0x4a})
        ref.stubs={0x1079:lambda r:None}
        ref.run(branch,stop=(0x34d0,))
        assert (c.bus.writes()==(ref.bus.writes() if cls==3 else [(0x3e30,0x208)])) and c.mem[0x772]==ref.mem[0x772]==cls
        def cleanup(r):c.bus.update({COUNT:0,STATE:0})
        c.stubs={0x2313:cleanup}
        assert c.run(0x8d81,stop=(0x8d92,),direct={0xb7:(t+75)&255})==0x8d92
        tick(c,now=t+240)
        d=packets(c)
        assert d['events']=={'first_speed':65,key:67,'first_assignment':67,'cleanup_entry':75,'cleanup_exit':75},d
        assert d['first_class']==cls and d['hs_mask_skipped']==(cls==2)
        assert d['hs_3e30_set_skipped']==(cls==2)
    print('Synthetic FS and HS writes, early class and cleanup event timestamps passed')

def write_bus(c,addr,word,bank,t,ie):
    inputs={0x25+i:b for i,b in enumerate(word.to_bytes(4,'big'))}
    inputs.update({0x29:2,4:addr>>8,5:addr&255,0xb7:t,0xa8:ie,0xa2:0xbd})
    stages=[]
    def observer(pc,r,a,cy):
        if pc==0x253a:assert r[0xb6]==6 and not r[0xa8]&128
        if pc==0x2ce1:
            assert not r[0xa8]&128 and r[0xa5]==bank|1 and r[0xa4]==1
            stages.append(((r[0xa6]<<10)|(r[0xa7]<<2),int.from_bytes(c.mem[0xdff:0xe03],'big')))
            r[0xa4]=0
    c.bind(c.code,-1,-2,-3);c.observer=observer
    assert c.run(0x2c9c,bank,stop=(0x2d02,),direct=inputs)==0x2d02
    assert stages==[(addr,word)] and c.end_regs[0xa8]==ie and not c.stack_bytes
    c.observer=None
    return c.end_regs,c.end_acc,c.end_carry

def journal(code):
    old=(root/'build/ss-v5/isolate.offline.bin').read_bytes()
    assert sha(old)=='20ea1b3747e4d965ea6fc5ee1c6172e8a329738c64d9bb5462249ce55659dc88'
    old=old[512:512+78955]
    n=0
    for ph,addr,bank,ie in product('CAPHMLXRTF',(0x241c,0x2414,0x3404,0x2418,0x3e30,0x341c,0x1800),(0,64),(0,1,128,255)):
        c=machine(code,ph);ref=machine(old,ph)
        word=(0x52f00197+n*65537)&0xffffffff
        reg,a,cy=write_bus(c,addr,word,bank,0x02,ie)
        rp,ap,cp=write_bus(ref,addr,word,bank,0x02,ie)
        assert a==ap and cy==cp and all(reg[j]==rp[j] for j in (*range(8),*range(0x22,0x2c),0x82,0x83,0x93,0xa2,0xa5,0xa6,0xa7,0xa8))
        hit=ph in 'CAPHM' and addr in (GATE,COUNT,0x3e30,0x3404) and bank==0
        assert c.mem[0x1362]==(6 if hit else 0)
        if hit:
            assert c.mem[0x1363:0x1369]==bytes([{GATE:ord(ph),COUNT:0x14,0x3404:4,0x3e30:0}[addr],2])+word.to_bytes(4,'big')
        assert (c.writes-{0xdff,0xe00,0xe01,0xe02})==((set(range(0x1362,0x1369))|{0x14bc}) if hit else set())
        n+=1
    for i in range(256):
        c=machine(code,'M');c.mem[0x1162]=i
        write_bus(c,GATE,0,0,6,0x81)
        assert (c.mem[0x1362]==6)==(i<=12)
    c=opened(code,0);c.mem[PH]=ord('H');c.mem[0x13ae:0x13b2]=b'test'
    for j in range(16):write_bus(c,GATE,0x12345670+j,0,246+j&255,129)
    assert c.mem[0x13ae:0x13b2]==b'test' and c.mem[0x12ff]==1 and c.mem[0x1362]==72
    c.mem[PH]=82;d=packets(c)
    assert d['write_overflow'] and [x['value'] for x in d['gate_writes']]==[f'{0x12345670+j:08x}' for j in range(12)]
    print(n,'native transport comparisons vs SS5, 256 allocation limits, 12 full records and overflow guard passed')

def differential(code):
    prior=(root/'build/ss-v5/isolate.offline.bin').read_bytes()[512:512+78955]
    cases=0
    for d4,ph,cls,count,control in product((0,1),'AMR',(2,3),(0,7,8,256,512,0x07000100),(0,0x208,0x20a,0xffffffff)):
        traces=[]
        for payload in (prior,code):
            c=machine(payload,ph);c.mem[0xd4]=d4;c.mem[0x14ba]=int(ph=='M')
            c.bus.update({COUNT:count,0x3e30:control,0x3e50:0x48})
            assert c.run(0x3412 if cls==2 else 0x33d3,stop=(0x34d0,))==0x34d0
            assert c.mem[0x772]==cls
            traces.append(c.bus.writes())
        expected=traces[0] if cls==3 else traces[0][:-1]
        if cls==2:assert traces[0][-1]==(0x3e30,control|2)
        assert traces[1]==expected,(cls,control,traces)
        assert [(k,v) for k,v in traces[0] if k==COUNT]==([(COUNT,count|0x07000000)] if d4 and cls==3 else [])
        cases+=1
    print(cases,'SS5/SS7 branch pairs. Only HS 3E30 set removed. SS5 mask bypass retained.')

def schedule(code):
    assert BINS==[*range(40,152,8),*range(152,208,4),*range(208,241,8)]
    for shift in range(8):
        t=211;c=opened(code,t);expected=[]
        for k,(a,z) in enumerate(zip(BINS,BINS[1:])):
            if k==6:continue
            i=a+shift%(z-a)
            n=5 if a<88 else 256 if a<104 else 0 if a<184 else 512
            state=6 if a<88 else 1 if n else 0
            if a==56:c.bus.update({0x3e08:0x10000000})
            if a==64:c.bus.update({0x3e00:0x16411022,0x3e50:0x4a})
            if a==104:c.bus.update({GATE:0,0x3e30:0x20a})
            if a==112:c.bus.update({0x3e10:0})
            if a==120:c.bus.update({0x3e10:0x01013f0f})
            if a==184:c.bus.update({GATE:1,0x3e30:0x208})
            if a==208:c.bus.update({0x3e30:0x209})
            c.bus.update({COUNT:n|0xa0000000,STATE:state|0x3fff0100})
            assert tick(c,now=t+i)=='M'
            size=len(c.bus.ops)
            assert tick(c,now=t+z-1)=='M' and len(c.bus.ops)==size
            expected.append([i,n,state,int(bool(n)),{56:2,64:5,104:32,112:24,184:32,208:32}.get(a,0)])
        assert tick(c,now=t+240)=='R'
        d=packets(c)
        assert d['samples']==expected and d['missing']==[88],d
        assert d['bit8_seen'] and d['sampled_bit8'] and d['end_ticks']==240 and d['hold_ticks']==50
        assert d['first_bit9']==dict(tick=184+shift%4,counter_word='a0000200',reg_3e30='00000208',writes_before=0),d
        assert d['last_regs']=={'3e00':'16411022','3e08':'10000000','3e50':'0000004a','3e30':'00000209'}
        assert d['initial_regs']=={'3e00':'16411020','3e08':'00000000','3e50':'00000048','3e30':'00000208'}
    c=opened(code,126);tick(c,now=126+237)
    assert tick(c,now=126+260)=='R' and packets(c)['wrap_stop']
    print('32 adaptive bins, all in-bin offsets, missing data, late register changes, bit 9 snapshot, delayed wrap stop passed')

def transport(c):
    c.bind(c.code,0x7b3c,-2,-3)
    def watch(pc,r,a,cy):
        if pc==0x2ce1:
            assert r[0xa5]==1 and not r[0xa8]&128
            addr=(r[0xa6]<<10)|(r[0xa7]<<2)
            c.bus[addr]=int.from_bytes(c.mem[0xdff:0xe03],'big')
            r[0xa4]=0
    c.observer=watch
def sources(code):
    ss5=(root/'build/ss-v5/isolate.offline.bin').read_bytes()[512:512+78955]
    for site in SOURCES.values():
        addr=int(site,16)
        ops=[]
        for rom in (ss5,code):
            c=machine(rom,'M')
            c.mem[0xbec:0xbf0]=bytes.fromhex('00000002')
            c.bus.update({0x3e30:0x209,COUNT:0x100,STATE:1})
            transport(c)
            assert c.run(addr if addr in (0x8fb4,0x3421) else addr-2,r7=0x30,stop=(addr+3,),direct={0xa8:129,0xb7:177})==addr+3
            ops.append(c.bus.writes())
            assert not c.stack_bytes and c.end_regs[0xa8]==129
        assert ops[0]==ops[1] and len(ops[1])==1 and ops[1][0][0]==0x3e30
        assert c.mem[0x1362]==6 and SOURCES[c.mem[0x1363]]==site and c.mem[0x1364]==177
        assert int.from_bytes(c.mem[0x1365:0x1369],'big')==ops[1][0][1]
    for a,b,cfg in product((0,1),(0,1),(0,1)):
        traces=[]
        for rom in (ss5,code):
            c=machine(rom,'M');c.mem[0x8a9]=cfg
            c.bus.update({0x3e30:0x208,0x3e50:0x48})
            c.run(0x8f2c,0,direct={5:a,3:b})
            traces.append(c.bus.writes())
        assert traces[0]==traces[1]
    print('11 tagged 3E30 calls and eight shared zero-argument branch combinations matched SS5')

def late(code):
    t=128
    for mode in ('no_change','counter_write','late_clear'):
        c=fresh(code);transport(c)
        for i in range(64):
            assert tick(c,now=t-70 if i<32 else t-50)==('A' if i<31 else 'P' if i<63 else 'H')
        c.bus.update({COUNT:1,STATE:5})
        assert tick(c,now=t)=='M'
        c.bus.update({COUNT:0x100,STATE:1})
        c.run(0x10940,direct={0xb7:t+54})
        c.run(0x10929,3,direct={0xb7:t+92})
        assert c.run(0x3412,stop=(0x34d0,),direct={0xb7:t+93,0xa8:129})==0x34d0
        assert c.bus.writes()==[(GATE,0),(GATE,1),(0x3e30,0x208)]
        assert 0x8fb4 not in c.trace and 0x8fb7 in c.trace
        assert tick(c,now=t+155)=='M'
        if mode=='counter_write':
            write_bus(c,COUNT,0x200,0,(t+177)&255,0x81)
            c.bus.update({COUNT:0x200})
            transport(c)
        elif mode=='late_clear':
            c.bus.update({0x3e30:0x20a})
            c.mem[0xbec:0xbf0]=bytes.fromhex('00000002')
            c.run(0x8e75,stop=(0x8e7a,),direct={0xb7:(t+179)&255,0xa8:129})
            c.bus.update({COUNT:0x200})
        assert tick(c,now=t+185)=='M'
        assert tick(c,now=t+233)=='M'
        assert tick(c,now=t+240)=='R'
        d=packets(c)
        assert d['hs_mask_skipped'] and d['hs_3e30_set_skipped'] and d['first_class']==2
        assert [w['value'] for w in d['gate_writes']]==['00000000','00000001']
        assert d['writes'][2]['site']=='3421' and not d['write_overflow']
        assert d['settle_ticks']==20
        if mode=='no_change':assert d['first_bit9'] is None
        else:
            assert d['first_bit9']==dict(tick=185,counter_word='00000200',reg_3e30='00000208',writes_before=4),d
            if mode=='late_clear':assert d['writes'][-1]['site']=='8e77'
            else:assert d['writes'][-1]['register']=='2414'
    print('Full HS path plus no bit 9, injected 2414 write and injected hardware change after late clear distinguished')
def consumers(code):
    stock6=(root/'build/ss-v6/hsprobe.offline.bin').read_bytes()[512:]
    original={int(v['pc'],16):v['instruction'] for v in rows('instructions')}
    readers=sorted(i for i,op in original.items() if op=='MOV DPTR,#0x772' and original.get(i+4)=='MOVX A,@DPTR')
    assert sorted(USES+[0xbd6d,0x8d62])==readers and not any(int(x['target'],16)==0xbd6d for x in rows('edges'))
    for index,p in enumerate(USES):
        for speed,active,assigned,hardware,cy in product((0,1,2,3),(0,1),(0,2),(0,3),(0,1)):
            state={i:0xa0+i for i in range(8)}
            state.update({0x82:0xa5,0x83:0xb5,0x93:1,0xd0:cy<<7,0xa8:129})
            states=[]
            for rom in (stock6,code):
                c=machine(rom)
                c.mem[0x14ba]=active;c.mem[0x772]=speed;c.mem[0x12db]=assigned;c.mem[0x14b4]=hardware
                assert c.run(p,stop=(p+5,),direct=state)==p+5
                states.append((c.end_acc,c.end_regs,c.end_carry,c.stack_bytes))
            assert states[0]==states[1] and not c.bus.ops
            hit=active and assigned and speed==assigned and not hardware
            assert int.from_bytes(c.mem[0x12f7:0x12fb],'little')==((1<<index) if hit else 0)
    print('1664 early class reader comparisons with SS6, including unassigned and hardware speed lockout, passed')
def new_events(code):
    prior=(root/'build/ss-v6/hsprobe.offline.bin').read_bytes()[512:]
    for origin in (0,100,200,255):
        c=opened(code,origin)
        def events(t,trigger):
            vals={0x1000:0x40014,0x3418:0xf,0x341c:trigger,0x253c:0xf0,0x2540:0x70000+t}
            logs=[]
            for m in (machine(prior),c):
                m.bus.update(vals);m.bus.ops.clear()
                assert m.run(0x3f8b,stop=(0x326b,),direct={0xb7:(origin+t)&255,0xa8:129})==0x326b
                logs.append(m.bus.ops[:])
            assert logs[0]==logs[1] and c.bus.writes()==[(0x341c,trigger&15),(0x2540,t&240)]
        def classify(t,w):
            c.bus.update({0x3404:w})
            assert c.run(0x8d92,stop=(0x8dc5,),direct={0xb7:(origin+t)&255,0xa8:129})==0x8dc5
            assert c.mem[0x772]==(2 if w&16 else 3)
        events(48,0xa4);classify(54,0x61f1)
        for p in USES:assert c.run(p,stop=(p+5,))==p+5
        c.run(0x10929,3,direct={0xb7:(origin+91)&255})
        events(168,0xb4);c.bus.update({COUNT:0x200,STATE:1})
        assert tick(c,now=origin+177)=='M'
        events(181,0xc4);classify(186,0x61e1)
        events(193,0xd4);classify(200,0x20)
        assert tick(c,now=origin+240)=='R'
        d=packets(c)
        assert d['early_class_read_pcs']==[f'{p:05x}' for p in USES]
        assert d['events']=={'first_assignment':54,'first_speed':91}
        assert d['first_class']==2 and [(a['tick_mod256'],a['reg3404'],a['speed_class']) for a in d['decisions']]==[(54,'000061f1',2),(186,'000061e1',3)]
        assert d['first_bit9']['tick']==177 and d['boot_clocks']['first_dispatch']==(origin+48)&255
        assert {k:(a['tick_mod256'],int(a['word'],16)) for k,a in d['raw_events'].items()}=={'first_341c':(48,0xa4),'prior_341c':(168,0xb4),'next_341c':(181,0xc4),'prior_1000':(168,0x40014),'prior_2540':(168,0x70000+168)}
    print('Unmasked event reads, unchanged hardware acknowledgements, class decisions, bit 9 event ordering and timestamp wrap passed')
def cold_trace(code):
    captured={int(k,16):int(v,16) for k,v in json.loads((root/'tests/ss_v2_registers.json').read_text()).items()}
    extra={a:0 for a in (0x3444,0x3418,0x341c,0x253c,0x2540,0x1100,0x1088)}
    prior=(root/'build/ss-v6/hsprobe.offline.bin').read_bytes()[512:]
    for length in (0,7,12,13,255):
        logs=[]
        for rom in (prior,code):
            c=machine(rom);c.step_limit=16000;c.mem[0x1162]=length
            c.bus=Bus({**captured,**extra,GATE:0})
            c.stubs={p:lambda r:None for p in (0x458b,0x42b1,0x854,0x1079)}
            c.stubs[0x42b8]=lambda r:r.__setitem__(7,1)
            transport(c);obs=c.observer
            def watch(pc,r,a,cy):
                if pc==0x253a:r[0xb7]=(230+len(c.bus.ops))&255
                obs(pc,r,a,cy)
            c.observer=watch
            c.run(0x9074,1)
            logs.append(c.bus.writes())
        assert logs[0]==logs[1]
        if length>12:
            assert not set(range(0x1260,0x13ae)).intersection(c.writes)
            continue
        assert c.mem[0x12ec]==230 and len(set(c.mem[0x12ec:0x12ef]))==3
        assert c.mem[0x12dc:0x12e4]==c.mem[0x12e4:0x12ec]==bytes.fromhex('01013f0f00000001')
        c.observer=None;c.bind(code,0x7b3c,0x2c9c,-1)
        c.run(0x10940,direct={0xb7:23})
        assert chr(c.mem[PH])=='L'
        d=packets(c)
        assert [int(r['value'],16) for r in d['writes'] if r['register']=='3404']==[v for k,v in logs[-1] if k==0x3404]
        assert not d['write_overflow'] and d['first_class']==2
    print('Five native cold starts vs SS6, fixed page guard, 3404 staging, pre/post reset words and early-lock retrieval passed')
def settle(code):
    for t in range(256):
        c=fresh(code)
        assert tick(c,True,t)=='P'
        for elapsed in (1,10,19):
            assert tick(c,True,t+elapsed)=='P' and not c.bus.writes()
        c.mem[0x15]=1
        assert tick(c,True,t+20)=='P' and not c.bus.writes()
        c.mem[0x15]=0
        assert tick(c,True,t+21)=='H'
        assert c.mem[0x12f4:0x12f6]==bytes([t,(t+21)&255])
        assert tick(c,now=t+70)=='H' and tick(c,now=t+71)=='M'
        assert tick(c,now=t+311)=='R'
        assert packets(c)['settle_ticks']==21 and c.bus.writes()==[(GATE,0),(GATE,1)]
    c=fresh(code);tick(c,True,23)
    for _ in range(63):tick(c,True,23)
    assert chr(c.mem[PH])=='X' and not c.bus.writes()
    c=fresh(code);tick(c,True,23);c.bus.update({SPEED:4})
    assert tick(c,True,44)=='L' and not c.bus.writes()
    c=fresh(code);tick(c,True,23);c.bus.update({COUNT:7})
    assert tick(c,True,44)=='A'
    c.bus.update({COUNT:256})
    assert tick(c,True,45)=='P' and tick(c,True,64)=='P' and not c.bus.writes()
    print('All 256 stabilization origins, event service, delayed release, stale-sample invalidation, speed abort and timer stall passed')
def extra_slots(code):
    for size,sites in EXTRA.items():
        for p in sites:
            z=p+size
            assert base[z-3:z]==bytes.fromhex('111079')
            assert base[p:p+3]==bytes.fromhex('1117ca') or base[p:p+5]==bytes.fromhex('900000ade0')
            c=machine(code)
            assert c.run(p,stop=(z,))==z and not c.writes and not c.bus.ops
    print('30 additional diagnostic skips, original boundaries and continuations passed')
if __name__=='__main__':
    info,=json.loads((out/'manifest.json').read_text())
    code=image(info)
    for test in (extra_slots,cold_trace,new_events,consumers,settle,journal,sources,late,differential,brackets,schedule,boundaries,pages,start,integrated,native,speeds,guard,timing):test(code)
    print('SS7 offline PASS. Hardware timing, link and causality pending.')
