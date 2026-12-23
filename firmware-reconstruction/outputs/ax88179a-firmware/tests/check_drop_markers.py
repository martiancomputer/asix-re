"""Test assembled branch probes against the unmodified R4 event paths."""
from pathlib import Path
import json,sys,re,struct
from trace_r4_drop import model,config,root,verify
sys.path.insert(0,str(root/'tools'))
from drop_markers import sites,decode,out
from ss_recovery import crc
def normalized(s):return re.sub(r'0x[0-9a-f]+',lambda m:hex(int(m[0],16)),s)
def main():
    stock=(root/'build/reassembled-r4.bin').read_bytes()[512:512+78955]
    blob=(out/'drop-trace.offline.bin').read_bytes()
    code=blob[512:512+78955]
    assert crc(code)==int.from_bytes(blob[12:14],'big') and sum(struct.unpack_from('>10H',blob))==65535
    gh=(out/'ghidra-drop.txt').read_text()
    assert 'unresolved' not in gh
    dis=[(int(s[5:11],16),normalized(s[12:])) for s in gh.splitlines() if s.startswith('CODE:')]
    listing=[(int(s[:5],16),normalized(s[7:])) for s in (out/'drop-trace.lst').read_text().splitlines()]
    assert sorted(dis)==listing
    for i,(p,callee,stub,_) in enumerate(sites):
        for x in range(256):
            m,_=model();m.code=code
            m.mem[0x149d:0x14c1]=code[0x13f:0x163]
            m.mem[0x14b3+2*i]=x
            assert m.run(p,stop=(callee,))==callee and m.writes=={0x14b3+2*i}
            assert m.mem[0x14b3+2*i]==(x+1)&255 and not m.io
    for a,z in ((0x343a,0x344b),(0x40eb,0x4102),(0x414d,0x4166),(0x8dad,0x8dc5)):
        m,_=model();m.code=code
        assert m.run(a,stop=(z,))==z and not m.writes
    for case in ('config','guard','event','gate','masked'):
        runs=[]
        for b in (stock,code):
            m,log=model();m.code=b
            m.mem[0x149d:0x14c1]=b[0x13f:0x163]
            if case=='config':config(m,2,1,0x48,())
            elif case=='guard':assert config(m,2,1,0xc8,(0x2313,))==0x2313
            elif case=='gate':
                m.mem[0x153f]=0x81;m.mem[0x1540:0x1542]=b'\x24\x1c'
                m.mem[0xaa8:0xaac]=bytes.fromhex('00040004');m.mem[0x8a8]=1
                m.run(0xde6b)
            else:
                m.mem[0x772]=2;m.mem[0x1497]=1;m.mem[0x1675]=1
                m.bus.update({0x3418:0x3b7 if case=='event' else 0x3b3,0x341c:4,0x3404:0x61f1,0x1800:0x02000003,0x3e30:0x208,0x3e50:0x48})
                assert m.run(0x31f5,stop=(0x322b,))==0x322b
                m.run(0x34e3,stop=(0x34f9,0x2342))
                if case=='event':m.run(0x8d92,stop=(0x8dc5,))
            runs.append((log,m.mem[:0x149d],m.mem[0x14c1:]))
        assert runs[0]==runs[1],case
        digits=list(decode(m.mem[0x149d:0x14c1]).values())
        wanted={'config':[0,1,1,0,0,0,1],'guard':[1,0,0,0,0,0,0],'event':[0,0,0,1,1,1,1]}
        assert digits==wanted.get(case,[0]*7),(case,digits)
        print(case,digits)
    print('All',len(dis),'Ghidra instructions, 1792 counter increments, skips and five differential cases passed')
if __name__=='__main__':main()
