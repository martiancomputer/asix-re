from controller import *
from chip import capture
m=Usb(fuse=capture());m.until({0x3f84});m.speed(4)
for packet in ['0009020000000000','010b010001000000','010b000001000000','010b010001000000']:
 m.count.clear();m.events=[];s=m.steps
 try:m.ep0(packet)
 finally:
    print(packet,m.steps-s,hex(m.pc),hex(m.peak),m.x[0x153c:0x1546].hex(),m.x[0x1493:0x1498].hex(),m.x[0x740],m.mac[2])
    print([hex(i)for i in (0x3545,0x6fbb,0x7215,0xcbd3,0x4b5b,0x206a,0x217e,0x2181,0x22eb) if m.count[i]],'tail',*[hex(i)for i in m.tail])
