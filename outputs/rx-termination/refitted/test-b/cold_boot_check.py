"""Read-only identification after manual cold boot. No configuration or SPI operations."""
from boot_check import device,state,rd,path,marker,version,read,usb,root
import time,json
def emit(event,**values):print(json.dumps(dict(t=round(time.monotonic()-start,4),event=event,**values)),flush=True)
start=time.monotonic()
d=device()
if not d:raise SystemExit('missing initial reference')
serial=rd(path(d)/'serial')
def observe(d):
    st=state(d)
    if st['config']!='2':return
    mark=marker(d)
    if mark=='R4 default':
        ver=version(d)
        mode='ROM signature' if ver==['errno 32']*4 else 'unknown'
    else:mode=mark
    emit('identified',mode=mode,state=st)
    if mode=='ROM signature':
        regs={}
        for bank,k in ((0,0x1800),(0,0x2414),(0,0x241c),(0,0x2534),(0,0x3404),(1,0x09dc),(1,0x0b1c)):
            regs[f'{bank}:{k:04x}']=read(d,129,k,bank,4)[::-1].hex()
        emit('ROM snapshot',regs=regs)
    return mode
emit('armed',baseline=state(d),marker=marker(d))
usb.util.dispose_resources(d)
last=None;verified=False;beat=start
while time.monotonic()-start<3600:
    current=tuple(rd(root/f'{i}-1'/'devnum') for i in (1,2))
    if current!=last:
        last=current;verified=False;since=time.monotonic();emit('ports',hs=bool(current[0]),ss=bool(current[1]))
    if any(current) and not verified and time.monotonic()-since>2:
        d=None
        try:
            d=device()
            if d and serial and rd(path(d)/'serial')==serial and state(d)['config']=='2':
                verified=bool(observe(d))
            elif d and time.monotonic()-since>6:emit('check identity or configuration');verified=True
        except Exception as e:emit('read failure',reason=str(e));verified=True
        finally:
            if d:usb.util.dispose_resources(d)
    if time.monotonic()-beat>30:emit('heartbeat');beat=time.monotonic()
    time.sleep(.05)
