from bridge import Bridge,check
from collections import Counter
import time
b=Bridge()
try:
 check(b.dev.bcdDevice==0x104,'unexpected version')
 b.cmd(1,6)
 b.cmd(12)
 for route in (6,4):
  b.cmd(1,route)
  print('hardware SPI1 MISO', {6:'PA6',4:'PB4'}[route],Counter(b.cmd(2).hex() for _ in range(16)), 'status', b.cmd(3).hex(),'header',b.read(0,20).hex())
 for i in range(3):
  v=b.cmd(11)
  check(len(v)==42,'bad diagnostic length')
  for j,name in enumerate(('PA6','PB4','PA7')):
   print(name,'ID pull up/down',v[3*j:3*j+3].hex(),v[9+3*j:12+3*j].hex(),'header pull up/down',v[18+4*j:22+4*j].hex(),v[30+4*j:34+4*j].hex())
  time.sleep(.06)
finally:b.close()
