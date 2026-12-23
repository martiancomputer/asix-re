"""Replay 9F through the exact staged image. SFR effects are not modeled."""
import sys,hashlib
from pathlib import Path
fw=Path(sys.argv[1])
sys.path.insert(0,str(fw/'tests'))
from replay_core import CPU
im=(fw/'build/ss-v8/observe.offline.bin').read_bytes()
assert hashlib.sha256(im).hexdigest()=='8a82251943ce774e4a078ede90d1fe00627b49e6b163b2649f8cfbc66fb566f5'
code=im[512:512+78955]
stock=(fw/'build/ax88179a-r4.bin').read_bytes()[512:512+78955]
for a,b in ((0xde6b,0xdee1),(0xf51f,0xf549),(0xf899,0xf8e0)):
    assert stock[a:b]==code[a:b]
for val,idx in [(0x5a5a,0xa5a5),(0x5b5a,0xa5a5),(0x5a5b,0xa5a5),(0x5a5a,0xa4a5),(0x5a5a,0xa5a4)]:
    c=CPU();c.bind(code,0x7b3c,0x2c9c,-1)
    c.mem[0x153f:0x1544]=bytes([0x9f])+val.to_bytes(2,'big')+idx.to_bytes(2,'big')
    assert c.run(0xde6b,stop=(0xf5d8,),direct={0xa8:129})==0xf5d8 and not c.stack_bytes
    assert (0xf899 in c.trace)==(val==0x5a5a and idx==0xa5a5)
    assert c.end_regs[0xa8]==129 and 0xf51f in c.trace and not c.io
    print(hex(val),hex(idx),'ROM routine reached',0xf899 in c.trace,'SFR F3 loads',sum(p in (0xf8b7,*range(0xf8ca,0xf8df,3)) for p in c.trace))
