from chip import *
import copy
def image(name):
    if name=='stock':return stock
    return (root/f'outputs/park500/{name}500.offline.bin').read_bytes()[512:512+78955]
def boot(name):
    c=Chip(image(name),capture())
    c.until({0x3f84},1000000)
    print(name,c.steps,hex(c.peak),hex(c.sfr[129]),chr(c.x[0x14bf]),[(hex(i),c.count[i]) for i in (0x9233,0xa324,0x9139,0xb19d,0x48d4)])
    return c
if __name__=='__main__':
 for name in ('park','delay','stock'):
    try:c=boot(name)
    except Exception as e:print(e)
 for vec in (3,0x13,0x23,0x2b,0x43,0x53):
    m=copy.deepcopy(c)
    try:
        m.peak=m.sfr[129];m.interrupt(vec);m.until({0x3f84},20000)
        print(hex(vec),hex(m.peak),hex(m.sfr[129]),hex(m.last),m.interrupts,m.x[0x15],m.ram[8:10].hex(),hex(m.sfr[168]))
    except Exception as e:print('interrupt err',hex(vec),repr(e),[hex(i)for i in m.tail])
 for speed in (0,1,3,4,5):
    m=copy.deepcopy(c)
    m.ctrl[0].update({0x1000:0x20,0x1854:1,0x1800:speed,0x341c:0,0x2540:0})
    m.events=[];m.count.clear();m.steps=0
    try:
        m.interrupt(3);m.until({0x3f9d},100000)
        print('event',speed,m.steps,m.x[0x772],hex(m.sfr[129]),hex(m.ctrl[0][0x3e50]),hex(m.ctrl[0][0x3e30]),[hex(i) for i in (0x33a8,0x3412,0x3451,0x108ad,0x34e3) if m.count[i]])
    except Exception as e:print('event',speed,repr(e),[hex(i)for i in m.tail])
 for alt in (0,1):
    m=copy.deepcopy(c);m.x[0x1497]=2;m.x[0x1543]=1;m.x[0x1541]=alt
    m.events=[];m.count.clear();m.steps=0
    try:
        m.call(0x206a);m.until({0x3f84},300000)
        print('alt',alt,m.steps,m.x[0x740],hex(m.sfr[129]),m.count[0x217e],hex(m.peak),[(hex(k),hex(v))for _,_,t,k,v in m.events if t=='PBUS-W'][:30])
    except Exception as e:print('alt',alt,repr(e),[hex(i)for i in m.tail])
