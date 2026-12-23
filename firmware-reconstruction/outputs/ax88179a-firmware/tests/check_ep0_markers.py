"""Compare the EP0-instrumented payload against the original at branch boundaries."""
from trace_r4_drop import model,config,setup,code as stock,root
from check_drop_markers import normalized,crc,out
from ep0_markers import sites,decode
import hashlib,json,struct
blob=(out/'ep0-trace.offline.bin').read_bytes()
code=blob[512:512+78955]
assert __debug__ and hashlib.sha256(blob).hexdigest()==json.loads((out/'ep0-markers.json').read_text())['sha256']
assert crc(code)==int.from_bytes(blob[12:14],'big') and sum(struct.unpack_from('>10H',blob))==65535
gh=(out/'ghidra-ep0.txt').read_text()
assert 'unresolved' not in gh
dis=sorted((int(l[5:11],16),normalized(l[12:])) for l in gh.splitlines() if l.startswith('CODE:'))
assert dis==[(int(s[:5],16),normalized(s[7:])) for s in (out/'ep0-trace.lst').read_text().splitlines()]
for i,(pc,callee,_,name) in enumerate(sites):
    for v in range(256):
        m,_=model();m.code=code
        m.mem[0x149d:0x14c1]=code[0x13f:0x163]
        m.mem[0x14b3+2*i]=v
        assert m.run(pc,stop=(callee,))==callee and m.writes=={0x14b3+2*i}
        assert decode(m.mem[0x149d:0x14c1])[name]==(v+1-48)&255
        assert not m.io
for case,counter in [('out',0),('in',1),('abort',2),('hs_event',3),('ss_event',3),('timeout',4),('reset',5),('config',6),('ack',None)]:
    results=[]
    for b in (stock,code):
        m,log=model();m.code=b
        m.mem[0x149d:0x14c1]=b[0x13f:0x163]
        m.mem[0x772]=2;m.mem[0x1497]=1
        m.bus.update({0x1100:0x41,0x1084:0x10001})
        if case=='config':config(m,2,1,0x48,())
        elif case=='out':
            setup(m,0x40,0x81,0x241c,0,4)
            m.mem[0x8a8]=1;m.mem[0xaa8:0xaac]=bytes.fromhex('00040004')
            m.run(0xde6b)
        elif case=='in':
            setup(m,0xc0,0x81,0x2414,0,4)
            m.bus.update({0x2414:0x100})
            assert m.run(0x7215,stop=(0xb4cf,))==0xb4cf
        elif case=='reset':
            m.mem[0x89d:0x8a1]=bytes.fromhex('00000004')
            m.mem[0x1675]=1
            assert m.run(0x8d24,stop=(0x2342,))==0x2342
        else:
            m.stubs[0x42b1]=lambda r:None
            m.stubs[0x42b8]=lambda r:r.__setitem__(7,int(case=='timeout'))
            m.stubs[0x854]=lambda r:None
            if case=='abort':m.bus.update({0x1080:0x10001})
            if case=='ack':m.bus.update({0x1080:1})
            if case=='hs_event':m.bus.update({0x341c:0x20})
            if case=='ss_event':
                m.mem[0x772]=1;m.bus.update({0x2540:0x10000})
            end=m.run(0xb5c3,stop=(0xb605,0xb4fa,0xb6b9,0x42f8))
            assert end==dict(abort=0xb605,ack=0xb4fa,hs_event=0xb6b9,ss_event=0xb6b9,timeout=0x42f8)[case]
        results.append((log,m.mem[:0x149d],m.mem[0x14c1:]))
    assert results[0]==results[1],case
    observed=list(decode(m.mem[0x149d:0x14c1]).values())
    expected=[int(i==counter) for i in range(7)]
    assert observed==expected,(case,observed)
    print(case,observed)
print(len(dis),'Ghidra instructions, 1792 counter checks, nine differential cases passed')
