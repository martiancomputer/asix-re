"""USB IN only. Keep the selected configuration and the kernel driver attached."""
from pathlib import Path
import usb.core,time,os,json
d,=usb.core.find(find_all=True,idVendor=0xb95,idProduct=0x1790)
p=Path('/sys/bus/usb/devices')/(str(d.bus)+'-'+'.'.join(map(str,d.port_numbers)))
def get(p):
 try:return p.read_text().strip()
 except OSError:return None
def read(req,val,idx,size,typ=192):
 try:return bytes(d.ctrl_transfer(typ,req,val,idx,size,timeout=1200)).hex()
 except usb.core.USBError as e:return 'error '+str(e)
def state():
 return dict(speed=get(p/'speed'),config=get(p/'bConfigurationValue'),drivers=sorted([x.resolve().name for x in p.glob('*/driver')]),interfaces=[{k:get(x/k) for k in ('carrier','operstate','mtu')} for x in p.glob('*/net/*')])
out=dict(before=state(),vidpid='0b95:1790',usb=hex(d.bcdUSB),device=hex(d.bcdDevice),configs=d.bNumConfigurations,product=get(p/'product'),bos=read(6,0xf00,0,255,128))
if out['bos'].startswith('05'):
 b=bytes.fromhex(out['bos']);i=5
 while i+3<=len(b) and b[i]>=3:
    if b[i+1:i+3]==bytes([16,3]) and i+6<=len(b):out['speed_mask']=hex(int.from_bytes(b[i+4:i+6],'little'))
    i+=b[i]
s=read(6,0x304,1033,255,128)
out['diagnostic_marker']=s if s.startswith('error') else (bytes.fromhex(s)[2:8:2].decode('ascii','replace') if s.startswith('2403') and bytes.fromhex(s)[2:3] in (b'D',b'S') else 'no D-series marker')
out['samples']=[]
for j in range(2):
 regs={}
 for a in (0x1800,0x3404,0x241c,0x2534,0x253c,0x3e00,0x3e08,0x3e10,0x3e14,0x3e30,0x3e50,0x3e98):
    r=read(129,a,0,4)
    regs[hex(a)]=r if len(r)!=8 else bytes.fromhex(r)[::-1].hex()
    if r.startswith('error'):break
 out['samples'].append(dict(version=[read(42,i,1,1) for i in (253,254,255,252)],mac_link=read(1,2,1,1),pbus18c8=read(16,0x18c8,0,4),controller=regs))
 time.sleep(.4)
out['after']=state()
os.umask(0o077)
f=Path(__file__).with_name(f'flashless-{time.time_ns()}.json')
f.write_text(json.dumps(out,indent=2))
print(f.name,out)
