"""Characterize the R4 EP0 read path using synthetic setup packets in RAM only."""
from controller import Usb
from chip import capture
from copy import deepcopy
from validation import speedtest,csvout
c=Usb(fuse=capture());c.until({0x3f84});speedtest(4,c)
print('after speed: mode,ED',hex(c.x[0x17]),c.x[0xed])
c.ep0('0009020000000000')
res=[]
for phase in (0,1,2):
 if phase==1:c.ep0('010b010001000000')
 if phase==2:c.ep0('010b000001000000')
 print('phase',phase,hex(c.x[0x17]),c.x[0xed],c.x[0x740])
 for mapped in (True,False):
    for value,index in [(0x2410,0),(0x300,1),(0x1800,0)]:
        m=deepcopy(c)
        if not mapped:m.x[0x17]=0
        m.events=[];m.count.clear()
        packet=bytes([0xc0,0x81])+value.to_bytes(2,'little')+index.to_bytes(2,'little')+bytes([4,0])
        m.ep0(packet.hex())
        hits=sum(t==f'CR{index}' and k==value for _,_,t,k,v in m.events)
        row=dict(stage=phase,policy='initial' if mapped else 'isolated path',flag17=hex(m.x[0x17]),ed=m.x[0xed],address=hex(value),bank=index,dispatcher=m.count[0x1059f],zero_fill=m.count[0x105b3],bus_reads=hits,staged=m.x[0x8a8:0x8ac].hex() if m.count[0x1059f] else '-')
        print(row)
        res.append(row)
csvout('readback.csv',res)
for r in res:
 assert bool(r['ed'])==(r['stage']==0)
 if r['policy']=='initial':
    assert not r['dispatcher'] and not r['bus_reads']
 elif r['stage']==0:
    assert r['zero_fill']==1 and r['staged']=='00000000' and not r['bus_reads']
 else:
    assert not r['zero_fill'] and r['bus_reads']==1 and r['staged']=={'0x2410':'23020000','0x300':'2ac80000','0x1800':'04000000'}[r['address']]
print('PASS 18 offline EP0 read cases')
