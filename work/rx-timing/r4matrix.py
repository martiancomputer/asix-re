"""Four bounded volatile trials on one idle AX88179A R4. No persistent commands."""
import os,sys,time,json,signal,fcntl
from pathlib import Path
import usb.core,usb.util
from ss_read import root,regs
hs=Path('/sys/bus/usb/devices/1-1')
ss=hs.with_name('2-1')
out=root/'outputs/rx-termination/refitted'
G=(0,0x241c);B=(1,0xb1c);D=(1,0x9dc)
base={G:1,B:0x7245e900,D:0x03000080}
alt={G:0,B:0x7245e100,D:0x80}
order=[('stock',()),('b1c',(B,)),('9dc',(D,)),('both',(B,D))]
now=time.monotonic_ns
abort=False
def stop(*_):
    global abort
    abort=True
def req(ok,msg):
    if not ok:raise RuntimeError(msg)
def attr(path):
    try:return path.read_text().strip()
    except FileNotFoundError:return ''
def key(k):return '%d:%04x'%k
def main():
    d,=usb.core.find(find_all=True,idVendor=0xb95,idProduct=0x1790)
    req(d.bus==1 and d.port_numbers==(1,) and d.bcdDevice==512,'wrong device')
    def same():
        return [attr(hs/k) for k in ('idVendor','idProduct','devnum','speed')]==['0b95','1790',str(d.address),'480']
    def config():return attr(hs/'bConfigurationValue')
    def link():
        return [attr(hs/'speed'),attr(ss/'speed'),config(),sorted(p.resolve().name for p in hs.glob('*/driver'))]
    def read(k):
        idx,a=k
        b=bytes(d.ctrl_transfer(0xc0,0x81,a,idx,4,timeout=600))
        req(len(b)==4,'short IN')
        return int.from_bytes(b,'little')
    def snap():
        return {key(k):f'{read(k):08x}' for k in regs}
    req(same() and config()=='2' and not ss.exists(),'unexpected initial state')
    req([attr(p) for p in hs.glob('*/net/*/carrier')]==['0'],'Ethernet must be idle')
    req((hs.parent/'usb1/1-0:1.0/usb1-port1/peer').resolve().name=='usb2-port1','unexpected peer')
    path=out/f'matrix-{now()}.json'
    log=dict(initial=link(),tests=[])
    print(path.name,flush=True)
    def save():
        tmp=path.with_suffix('.partial')
        tmp.write_text(json.dumps(log,indent=1))
        tmp.replace(path)
    def wr(k,v):
        req(k in base and v in (base[k],alt[k]),'write outside allowlist')
        req(same() and config()=='1' and not ss.exists(),'stale handle or SS present')
        t=now()
        n=d.ctrl_transfer(0x40,0x81,k[1],k[0],v.to_bytes(4,'little'),timeout=800)
        end=now()
        row['writes'].append([t,end,key(k),f'{v:08x}',n])
        req(n==4,'short OUT')
        return end
    try:
        if d.is_kernel_driver_active(0):d.detach_kernel_driver(0)
        d.set_configuration(1)
        time.sleep(2)
        req(same() and config()=='1' and not ss.exists(),'configuration error')
        fw=bytes(d.ctrl_transfer(0xc0,42,i,1,1,timeout=800)[0] for i in (253,254,255,252))
        log['version']=fw.hex()
        req(fw==bytes.fromhex('01000784'),'not stock R4')
        baseline=snap()
        log['baseline']=baseline
        req(all(baseline[key(k)]==f'{v:08x}' for k,v in base.items()),'unexpected initial fields')
        req(baseline['0:2534']=='3fff0101' and baseline['0:1800']=='02000003','unexpected starting state')
        save()
        for name,changed in order:
            if abort or ss.exists() or not same():break
            row=dict(profile=name,reads=[],writes=[],restored={})
            log['tests'].append(row)
            pending=[]
            try:
                before=snap()
                req(before==baseline,'baseline drift')
                for k in changed:
                    req(not abort and read(k)==base[k],'cancelled or unexpected precondition')
                    pending.append(k)
                    wr(k,alt[k])
                    req(read(k)==alt[k],'field did not latch')
                time.sleep(.025)
                row['configured']=snap()
                req(all(row['configured'][key(k)]==f'{(alt[k] if k in changed else base[k]):08x}' for k in base),'unstable test setting')
                req(not abort and attr(hs.parent/'usb2/power/runtime_status')=='active','host not ready')
                pending.append(G)
                low=wr(G,0)
                req(read(G)==0,'clear mismatch')
                row['low']=snap()
                time.sleep(max(0,(low+50000000-now())/1e9))
                high=wr(G,1)
                row['hold_ms']=(high-low)/1e6
                while now()-high<120000000 and not abort:
                    for addr in (0x2414,0x2534):
                        start=now()
                        v=read((0,addr))
                        row['reads'].append([start-high,now()-high,addr,v])
                    if ss.exists() or v&63 not in (1,5,6):break
                req(same() and not ss.exists(),'link changed')
                row['at120']=snap()
                req(all(row['at120'][key(k)]==row['configured'][key(k)] for k in base),'fields changed during trial')
                time.sleep(.45)
                row['settled']=snap()
                row['complete']=True
            except Exception as e:
                row['error']=str(e)
                time.sleep(.7)
                raise
            finally:
                for k in reversed(pending):
                    if not same() or ss.exists():break
                    for n in range(3):
                        try:
                            val=read(k)
                            if val!=base[k]:
                                req(val==alt[k],'refusing unexpected overwrite')
                                wr(k,base[k])
                            req(read(k)==base[k],'rollback failed')
                            row['restored'][key(k)]=f'{base[k]:08x}';break
                        except Exception as e:
                            if n==2:row.setdefault('restore_errors',[]).append(str(e))
                            time.sleep(.15)
                if same() and not ss.exists():row['after']=snap()
                save()
                print(name,'writes',[(r[2],r[3]) for r in row['writes']],'samples',len(row['reads']),'matched',row.get('after')==baseline,'host',link()[:2],flush=True)
            req(row.get('after')==baseline and not row.get('restore_errors'),'review before next pulse')
            time.sleep(.45)
    finally:
        try:
            if same() and not ss.exists():
                if config()!='2':
                    if d.is_kernel_driver_active(0):d.detach_kernel_driver(0)
                    d.set_configuration(2);time.sleep(1)
                if not d.is_kernel_driver_active(0):d.attach_kernel_driver(0);time.sleep(.4)
            else:
                time.sleep(1)
        finally:
            log['final']=link();save();print(log['final'])
            usb.util.dispose_resources(d)
if __name__=='__main__':
    req(sys.argv[1:]==['--four-volatile'],'explicit selection required')
    os.umask(0o077)
    for sig in (signal.SIGHUP,signal.SIGINT,signal.SIGTERM):signal.signal(sig,stop)
    with (root/'outputs/efuse-review/.trial.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        with open('/dev/bus/usb/002/001','rb',buffering=0) as hub:
            req(hub.read(12)[8:12]==bytes.fromhex('6b1d0300'),'wrong hub')
            main()
