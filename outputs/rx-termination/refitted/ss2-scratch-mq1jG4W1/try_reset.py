import sys
sys.path.insert(0,'tests')
from replay_core import CPU
for status in (0x1013f0f,0x1013f03):
 c=CPU();c.bus={0x3e10:status,0x3e14:1,0x3e50:0,0x3e30:0};c.expected_bank=0;c.bind(open('build/ss-v2/once.offline.bin','rb').read()[512:],0x7b3c,0x2c9c,-1)
 c.mem[0xd4]=1;c.mem[0x14bf]=67
 c.stubs={0x458b:lambda r:None,0x42b1:lambda r:None,0x42b8:lambda r:r.__setitem__(7,1)}
 try:print(c.run(0x8ffd),c.bus,c.io,c.mem[0x14bf])
 except Exception as e:print(type(e),e,[hex(i) for i in c.trace[-12:]],c.io)
