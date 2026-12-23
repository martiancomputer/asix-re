import sys
sys.path.insert(0,'tests')
from replay_core import CPU
c=CPU();c.bind(open('build/ss-v2/once.offline.bin','rb').read()[512:],-1,-2,-3)
c.mem[0xd4]=1;c.mem[0x14bf]=80;c.mem[0x14bd]=96;c.mem[0x14bb]=97
def obs(pc,r,a,cy):
 if pc in (0x7b76,0x2ce1):
    addr=(r[0xa6]<<10)|(r[0xa7]<<2)
    print(hex(addr),hex(pc),r[0xa5],c.mem[0xdff:0xe03].hex())
    if pc==0x7b76:c.mem[0xc3f:0xc43]={0x2414:256,0x241c:1,0x2534:0x3fff0101,0x1800:0}[addr].to_bytes(4,'big')
    r[0xa4]=0
c.observer=obs
try:print(c.run(0x3f84,stop=(0x3f9d,0x3f8b),direct={0xa8:0x81}),c.max_stack,c.stack_bytes,c.end_regs[0xa8])
except Exception as e:print(type(e),e,[hex(i) for i in c.trace[-12:]])
