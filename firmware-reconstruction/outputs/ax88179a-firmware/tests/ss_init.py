"""Exercise emitted firmware instructions with the existing isolated bus emulator."""
import sys,struct,json,hashlib
from pathlib import Path
fw=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(fw/'tools'))
from build_ss_init import dest,profiles,stock,hashof,base_hash
from replay_core import CPU
def crc16(b):
    n=0
    for x in b:
        n^=x<<8
        for _ in range(8):n=((n<<1)^(0x1021 if n&0x8000 else 0))&65535
    return n
def cpu(code,bank,values):
    c=CPU()
    c.bind(code,0x7b3c,0x2c9c,-1)
    c.expected_bank=bank
    c.bus=dict(values)
    return c
def main():
    if not __debug__:raise ValueError('tests require asserts')
    src=stock.read_bytes()
    assert hashof(src)==base_hash
    manifest=json.loads((dest/'manifest.json').read_text())
    assert {r['profile'] for r in manifest}==set(profiles)
    iterations=0
    allowed={'control':{},'tag':{},'b1c':{0x7456:0xe1},'9dc':{0x13361:0},'both':{0x7456:0xe1,0x13361:0}}
    for r in manifest:
        name=r['profile']
        b=(dest/(name+'.bin')).read_bytes()
        assert len(b)==len(src)==79872 and hashof(b)==r['sha256']
        assert b[:12]==src[:12] and b[14:18]==src[14:18] and b[20:0x341]==src[20:0x341]
        assert b[0x341:0x363].decode('utf-16le')==r['interface_string']
        assert {i-512:y for i,(x,y) in enumerate(zip(src,b)) if i>=0x363 and x!=y}==allowed[name]
        assert name!='control' or b==src
        assert sum(struct.unpack_from('>10H',b))==65535
        code=b[512:512+78955]
        assert crc16(code)==int.from_bytes(b[12:14],'big')
        assert [i for i in range(len(code)) if code.startswith(bytes.fromhex('31335b'),i)]==[0x469c,0x8576]
        for raw in (0,0x7245e100,0x7245e900,0xffffffff):
            c=cpu(code,64,{0xb1c:raw})
            assert c.run(0x7451,stop=(0x7467,))==0x7467
            assert c.io==[0xb1c] and c.bus[0xb1c]==(0x7245e100 if name in ('b1c','both') else 0x7245e900)
            iterations+=1
        for entry,stop in [(0x8552,0x858e),(0x4683,0x46b0)]:
            for package in (0,1):
                for f in range(256):
                    for old in [0x80,0x03000080,0xffffffff,0x12345678]:
                        c=cpu(code,64,{0x9dc:old})
                        c.mem[0xd4]=package;c.mem[0x1673]=f
                        assert c.run(entry,stop=(stop,))==stop
                        enabled=bool(f&128) and (entry==0x4683 or package!=0)
                        field=0 if name in ('9dc','both') else f&15
                        expected=((old&0xf0ffffff)|(field<<24)) if enabled else old
                        assert c.io==([0x9dc] if enabled else []) and c.bus=={0x9dc:expected}
                        assert c.mem[0x1673]==f
                        iterations+=1
        for old in (0,1,2,0x80000004,0xffffffff):
            c=cpu(code,0,{0x241c:old})
            assert c.run(0x9136,stop=(0x913c,))==0x913c
            assert c.io==[0x241c] and c.bus[0x241c]==old|1
            iterations+=1
        print(name,'container, independent CRC, boundaries and register transactions passed')
    print('Instruction sequences replayed:',iterations)
    gh=(dest/'ghidra-both.txt').read_text()
    starts=[int(l.split()[0],16) for l in (dest/'both.lst').read_text().splitlines()]
    assert 'unresolved' not in gh
    assert starts==[int(l[5:11],16) for l in gh.splitlines() if l.startswith('CODE:')]
    for s in ['007454 MOV 0x27,#0xe1','013360 ANL A,#0x0','009139 ACALL 0x0090bb','008557 JNB 0xe7,0x00858e','004688 JNB 0xe7,0x0046b0','009108 JZ 0x00914a']:
        assert s in gh,s
    print('Ghidra verified',len(starts),'instruction boundaries in the combined variant')
if __name__=='__main__':main()
