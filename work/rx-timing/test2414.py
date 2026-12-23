"""Offline instruction replay of code slices ending in controller register writes."""
import hashlib,json,sys
from pathlib import Path
root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root/'work/efuse-review'))
from analog_cpu import CPU
dest=root/'outputs/rx-termination'
versions=json.loads((root/'outputs/efuse-review/versions.json').read_text())
cases=[
(4,0x6a00,0x2a85,0x4dd3,(0xf67d,0xf6ba)),
(6,0xb55a,0x36c1,0x12a99,(0x3bd9,0x3c16)),
(7,0x7b3c,0x2c9c,0x90bd,(0x33e5,0x3424))]
def direct(code,target):
    return [i for i,b in enumerate(code)
            if ((b&31) in (1,17) and ((b>>5)<<16)+int.from_bytes(code[i+1:i+3],'big')==target)
            or (b in (2,18) and int.from_bytes(code[i+1:i+4],'big')==target)]
def replay(ver,read,write,helper,offsets):
    code=(root/f'work/compare/v{ver}.bin').read_bytes()
    assert hashlib.sha256(code).hexdigest()==versions[[4,6,7].index(ver)]['sha256']
    listing=(dest/f'bit2414-v{ver}.txt').read_text()
    calls=direct(code,helper)
    assert calls==[p+11 for p in offsets]
    for p in offsets:
        assert f'CODE:{p+11:06x} ACALL 0x{helper:06x}' in listing
        assert f'CODE:{helper:06x} MOV R6,#0x24' in listing
        inputs=[*range(512),*(1<<b for b in range(9,32)),0xffffffff]
        for word in inputs:
            c=CPU();c.bind(code,read,write,-1)
            c.expected_bank=0
            c.bus={0x2414:word}
            assert c.run(p,stop=(p+14,))==p+14
            assert c.io==[0x2414]
            assert c.bus[0x2414]==word|0x07000000
        print('v%d call %05x -> %05x, %d inputs, OR 07000000, bit 8 preserved'%(ver,p+11,helper,len(inputs)))
if __name__=='__main__':
    for args in cases:replay(*args)
