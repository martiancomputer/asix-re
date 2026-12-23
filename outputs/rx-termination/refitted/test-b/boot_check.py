"""Warm ROM comparison. The only vendor OUT is the ASIX ROM boot request."""
import sys,time,os,json,hashlib,fcntl,subprocess,threading
from pathlib import Path
import usb.core,usb.util
os.umask(0o077)
base=Path(__file__).resolve().parent
work=base.parents[3]
fw=Path(sys.argv[1])
sys.path.insert(0,str(fw/'tools'))
from read_ss_v8 import decode
root=Path('/sys/bus/usb/devices')
banks={0:(0x1800,0x2414,0x241c,0x2534,0x3404,0x3e10,0x3e14,0x3e30,0x3e50,0x3e00,0x3e08,0x3e98,0x253c,0x2410,0x260c,0x2610,0x180c,0x1030,0x1034,0x3414,0x1c84),1:(0x304,0x910,0x914,0x9dc,0xb00,0xb1c)}
keys=[(b,k) for b in banks for k in banks[b]]
expected='f9698ad541d61ff65761fb68284e0d7f80ccb4a09bb04e3cd4812b07787941aa'
def check(ok,msg):
    if not ok:raise RuntimeError(msg)
def rd(p):
    try:return p.read_text().strip()
    except OSError:return ''
def path(d):return root/f'{d.bus}-1'
def device():
    devices=list(usb.core.find(find_all=True,idVendor=0x0b95,idProduct=0x1790))
    if not devices:return None
    check(len(devices)==1,'ambiguous ASIX')
    d,=devices
    check(d.bus in (1,2) and d.port_numbers==(1,) and d.bcdDevice==512,'unexpected adapter')
    return d
def state(d):
    p=path(d)
    check(rd(p/'devnum')==str(d.address),'address changed')
    return dict(bus=d.bus,speed=rd(p/'speed'),config=rd(p/'bConfigurationValue'),version=rd(p/'version'),drivers=[x.resolve().name for x in p.glob('*/driver')],bulk=sorted(rd(x/'wMaxPacketSize') for x in p.glob('*/ep_*') if rd(x/'type')=='Bulk'))
def idle(d):
    check(state(d)['speed']=='480','preserve link')
    for n in path(d).glob('*/net/*'):
        check(rd(n/'carrier')=='0','active cable')
        for args in [('ip','-o','addr','show'),('ip','-4','route','show'),('ip','-6','route','show')]:
            check(not subprocess.check_output([*args,'dev',n.name]),'network active')
def select(d,n):
    idle(d)
    if d.is_kernel_driver_active(0):d.detach_kernel_driver(0)
    d.set_configuration(n)
    time.sleep(2)
    check(state(d)['config']==str(n),'config failed')
def read(d,cmd,v,i,n,typ=192):
    check((typ==128 and cmd==6) or (typ==192 and cmd in (1,0x10,0x21,0x2a,0x81)),'IN allow-list')
    return bytes(d.ctrl_transfer(typ,cmd,v,i,n,timeout=2000))
def value(d,*args):
    try:
        b=read(d,*args)
        return b.hex() if len(b)==args[3] else 'short'
    except usb.core.USBError as e:return 'errno '+str(e.errno)
def marker(d):
    b=read(d,6,0x304,0x409,36,128)
    try:return decode(b)['variant']
    except ValueError:return 'R4 default' if b[2:]=='Network_Interface'.encode('utf-16le') else 'other'
def version(d):return [value(d,42,k,1,1) for k in (253,254,255,252)]
def registers(d,reverse=False):
    values={}
    for bank,k in keys[::-1] if reverse else keys:
        v=value(d,129,k,bank,4)
        values[f'{bank}:{k:04x}']=bytes.fromhex(v)[::-1].hex() if len(v)==8 and not v.startswith('errno') else v
    return values
def snap(d):
    return dict(state=state(d),marker=marker(d),version=version(d),bos=read(d,6,0xf00,0,255,128).hex(),mac_link=value(d,1,2,1,1),pbus18c8=value(d,16,0x18c8,15,4),regs=registers(d))
def digest_spi(d):
    h=hashlib.sha256()
    for a in range(0,524288,256):
        b=read(d,0x21,a>>16,a&65535,256)
        if len(b)!=256:raise ValueError('short SPI IN')
        h.update(b)
    return h.hexdigest()
def monitor(done):
    old=None
    with (folder/'ports.jsonl').open('x') as f:
        while not done.is_set():
            now=[]
            for bus in (1,2):
                hub=root/f'usb{bus}';p=root/f'{bus}-1'
                now.append([rd(hub/f'{bus}-0:1.0/usb{bus}-port1/state'),rd(p/'speed'),rd(p/'bConfigurationValue'),rd(hub/'power/runtime_status')])
            if now!=old:
                print(json.dumps([time.monotonic_ns(),now]),file=f,flush=True);old=now
            time.sleep(.002)
def persist():
    tmp=folder/'snapshot.tmp'
    tmp.write_text(json.dumps(data,indent=2)+'\n');tmp.replace(folder/'test.json')
def test():
    d=device()
    check(d and marker(d)=='observe' and state(d)['config']=='2','expected SS8 Observe')
    idle(d)
    ident=rd(path(d)/'serial')
    check(ident and (root/'usb2/2-0:1.0/usb2-port1/peer').resolve().name=='usb1-port1','unexpected topology')
    data['start']=state(d);data['marker0']=marker(d)
    print('Before',data['start'],data['marker0'],flush=True)
    old=(d.bus,d.address)
    sent=False
    try:
        select(d,1)
        check(version(d)==['01','00','07','84'],'unexpected firmware')
        data['before']=snap(d);persist()
        print('SS8 cfg1',data['before']['version'],data['before']['regs'],flush=True)
        check(marker(d)=='observe','unexpected marker')
        idle(d)
        # Mirror the monitor-mode read in the vendor driver.
        check(len(read(d,1,0x24,1,1))==1,'monitor-mode read failed')
        data['issued_ns']=time.monotonic_ns()
        sent=True
        try:
            result=d.ctrl_transfer(0x40,0x9f,0x5a5a,0xa5a5,b'',timeout=1500)
            check(result==0,'short ROM request')
            data['out_result']='completed'
        except usb.core.USBError as e:
            data['out_result']='errno '+str(e.errno)
            if e.errno not in (5,19,108,71):raise
        data['returned_ns']=time.monotonic_ns();persist()
    finally:
        if not sent and rd(path(d)/'devnum')==str(d.address) and state(d)['config']=='1':select(d,2)
        usb.util.dispose_resources(d)
    end=time.monotonic()+22
    while time.monotonic()<end:
        time.sleep(.075)
        try:new=device()
        except usb.core.USBError:continue
        if new and (new.bus,new.address)!=old and rd(path(new)/'bConfigurationValue'):
            check(rd(path(new)/'serial')==ident,'identity changed')
            data['configured_ns']=time.monotonic_ns();data['new']=state(new)
            print('New device',data['new'],flush=True);persist()
            break
    else:raise RuntimeError('no re-enumeration')
    time.sleep(1.5)
    d=new
    try:
        data['after']=snap(d);persist()
        print('ROM probe',data['after'],flush=True)
        data['repeat']=[]
        for i in range(2):
            time.sleep(.4);data['repeat'].append(registers(d,i==0));persist()
        if state(d)['speed']=='480':
            data['spi_sha256']=digest_spi(d)
            data['spi_matches']=data['spi_sha256']==expected
            print('SPI checked with IN only',data['spi_matches'],data['spi_sha256'],flush=True)
        data['final']=state(d);persist()
    finally:usb.util.dispose_resources(d)
if __name__=='__main__':
    check(sys.argv[2:]==['--test-b'],'explicit ROM selection required')
    with (work/'outputs/asix-108/.auto-d16.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        folder=base/f'warm-{time.monotonic_ns()}';folder.mkdir(mode=0o700)
        data={};done=threading.Event()
        m=threading.Thread(target=monitor,args=(done,),daemon=True);m.start()
        print(folder.name,flush=True)
        try:test()
        finally:done.set();m.join(2);persist()
