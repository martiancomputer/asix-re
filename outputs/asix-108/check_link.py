"""Read standard BOS capabilities and current speed. No device writes."""
import auto_d16 as u
d=u.device()
assert d
print('link Mbps',u.speed(d),'config',u.cfg(d),'bcdUSB',hex(d.bcdUSB))
def bos(n):return bytes(d.ctrl_transfer(128,6,0x0f00,0,n))
h=bos(5)
assert h[:2]==bytes([5,15])
data=bos(int.from_bytes(h[2:4],'little'))
print('BOS',data.hex())
i=5
while i<len(data):
 n=data[i]
 if n<3 or i+n>len(data):raise ValueError('bad capability length')
 cap=data[i:i+n]
 if cap[1:3]==bytes([16,3]) and n>=10:
    print('wSpeedsSupported',hex(int.from_bytes(cap[4:6],'little')),'SuperSpeed advertised',bool(cap[4]&8))
 i+=n
