"""Select vendor configuration on an idle HS device, use IN requests, restore CDC."""
import os,time,json,fcntl,signal,hashlib,struct,binascii
import usb.core,usb.util
from ss_read import root,regs
out=root/'outputs/rx-termination/refitted'
os.umask(0o077)
def require(x,msg):
    if not x:raise RuntimeError(msg)
def run():
    d,=usb.core.find(find_all=True,idVendor=0xb95,idProduct=0x1790)
    require(d.bus==1 and d.port_numbers==(1,) and d.bcdDevice==0x200,'not the idle HS adapter')
    p=root.__class__('/sys/bus/usb/devices/1-1')
    def state():
        require(int((p/'devnum').read_text())==d.address,'device changed')
        return {'speed':int((p/'speed').read_text()),'config':int((p/'bConfigurationValue').read_text()),'carrier':[f.read_text().strip() for f in p.glob('*/net/*/carrier')],'drivers':sorted(f.resolve().name for f in p.glob('*/driver'))}
    def rd(cmd,val,index,size):
        try:
            b=bytes(d.ctrl_transfer(0xc0,cmd,val,index,size,timeout=1500))
            return b if len(b)==size else 'short'
        except usb.core.USBError as exc:return 'errno '+str(exc.errno)
    def value(b):return b[::-1].hex() if isinstance(b,bytes) else b
    s=state();print('initial',s)
    require(s==dict(speed=480,config=2,carrier=['0'],drivers=['cdc_ncm','cdc_ncm']),'not idle')
    require(d.get_active_configuration().bConfigurationValue==2,'config changed')
    file=out/f'vendor-{time.monotonic_ns()}.json'
    r={'initial':s,'samples':[]}
    try:
        if d.is_kernel_driver_active(0):d.detach_kernel_driver(0)
        d.set_configuration(1)
        time.sleep(2)
        require(state()['config']==1,'configuration failed')
        for j in range(3):
            sample={}
            for bank,k in ([(0,0x2414),(0,0x2534),(0,0x241c)] + (regs[::-1] if j==1 else regs)):
                label=f'{bank}:{k:04x}'
                if label not in sample:sample[label]=value(rd(129,k,bank,4))
            r['samples'].append(sample)
            print(j,sample,flush=True)
            time.sleep(.12)
        r['fw']=[value(rd(0x2a,i,1,1)) for i in (253,254,255,252)]
        r['link']=value(rd(1,2,1,1))
        print('firmware',r['fw'],'link',r['link'],flush=True)
        ref=(root/'outputs/spi-breakout/P25Q40-_ngk211x/stock.bin').read_bytes()
        require(hashlib.sha256(ref).hexdigest()=='90df46d7566bf4fc878fe85f26ce9018c16e5a9a60acca9051e86e0df68d2bad','reference mismatch')
        hdr=rd(0x21,0,0,256)
        if isinstance(hdr,bytes):
            r['spi']={'prefix':hdr[:20].hex(),'header_match':hdr==ref[:256]}
            if hdr==ref[:256]:
                image=bytearray(hdr)
                for addr in range(256,79872,256):
                    block=rd(0x21,addr>>16,addr&65535,256)
                    if not isinstance(block,bytes):
                        r['spi']['failure']=block;break
                    image.extend(block)
                r['spi'].update(bytes_read=len(image),container_match=image==ref[:79872],crc=hex(binascii.crc_hqx(image[512:512+78955],0)))
        else:r['spi']=hdr
        print('SPI',r['spi'],flush=True)
    finally:
        try:
            if state()['config']!=2:
                if d.is_kernel_driver_active(0):d.detach_kernel_driver(0)
                d.set_configuration(2)
                time.sleep(1)
            if not d.is_kernel_driver_active(0):
                d.attach_kernel_driver(0)
                time.sleep(.5)
            r['final']=state()
            print('final',r['final'])
        finally:
            usb.util.dispose_resources(d)
            file.write_text(json.dumps(r,indent=2))
            print(file.name)
with (root/'outputs/efuse-review/.trial.lock').open('a') as lock:
    fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    run()
