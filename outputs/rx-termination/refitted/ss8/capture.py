"""Passive port monitor plus standard descriptor 4 reads on a fresh ASIX only."""
import os,sys,time,threading,json
from pathlib import Path
import usb.core,usb.util
sys.path.insert(0,str(Path(sys.argv[1])/'tools'))
from read_ss_v8 import decode,window
base=Path('/sys/bus/usb/devices')
folder=Path(sys.argv[2])
clock=time.monotonic
t0=clock()
mutex=threading.Lock()
def emit(event,**fields):
    with mutex:
        print(json.dumps(dict(t=round(clock()-t0,6),event=event,**fields)),flush=True)
def rd(p):
    try:return p.read_text().strip()
    except OSError:return ''
def sample(bus):
    root=base/f'usb{bus}'
    port=root/f'{bus}-0:1.0/usb{bus}-port1'
    d=base/f'{bus}-1'
    return (rd(port/'state'),rd(d/'devnum'),rd(d/'speed'),rd(d/'bConfigurationValue'),rd(port/'over_current_count'))
def marker(bus,n):
    started=clock();good=0
    for offset in (.12,.5,1.5,4,9,18,35,60):
        time.sleep(max(0,started+offset-clock()))
        p=base/f'{bus}-1'
        if rd(p/'devnum')!=str(n):return
        d=None
        try:
            d=usb.core.find(idVendor=0xb95,idProduct=0x1790,bus=bus,address=n)
            if d is None or d.port_numbers!=(1,) or d.bcdDevice!=512:continue
            b=bytes(d.ctrl_transfer(128,6,0x304,0x409,36,timeout=900))
            try: state=decode(b)
            except ValueError:state={'phase':'unrecognized'}
            emit('descriptor',bus=bus,speed=rd(p/'speed'),state=state,raw=b.hex())
            if state['phase'] in ('R','L') and good<3 and offset>=.5:
                meta=bytes(d.ctrl_transfer(128,6,0x304,0x409,0x1a0,timeout=1600))
                pairs=bytes(d.ctrl_transfer(128,6,0x304,0x409,0x1ae,timeout=1600))
                emit('pages',metadata=meta.hex(),pairs=pairs.hex())
                data=window(b,meta,pairs)
                emit('window',**data)
                good+=1
        except Exception as e:emit('descriptor error',kind=type(e).__name__,errno=getattr(e,'errno',None))
        finally:
            if d is not None:usb.util.dispose_resources(d)
rom=(1,int(sys.argv[3]))
last=None
active=set()
beat=t0
samples=0
emit('armed',duration_seconds=3600,start_monotonic_ns=time.monotonic_ns())
while clock()-t0<3600:
    snap=tuple(sample(i) for i in (1,2))
    samples+=1
    if snap!=last:
        emit('ports',hs=snap[0],ss=snap[1]);last=snap
    for bus,(_,n,speed,cfg,_) in enumerate(snap,1):
        if not n.isdigit() or cfg not in ('1','2','3'):continue
        k=(bus,int(n))
        if k==rom or k in active:continue
        p=base/f'{bus}-1'
        if rd(p/'idVendor')=='0b95' and rd(p/'idProduct')=='1790':
            active.add(k)
            emit('fresh ASIX',bus=bus,speed=speed,configuration=cfg)
            threading.Thread(target=marker,args=k,daemon=True).start()
    if clock()-beat>=15:
        emit('heartbeat',samples=samples);beat=clock()
    time.sleep(.002)
emit('finished',samples=samples)
