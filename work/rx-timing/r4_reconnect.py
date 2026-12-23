"""Bounded R4 matrix. Match the same unit through a USB handover; never retry on SS."""
from r4matrix import *
import r4matrix as m
out=m.out
ref=json.loads((out/'vendor-237107742419949.json').read_text())['samples'][0]
def baseline_ok(values):
    # 2414 is a state observation, never a write target. It can clear on re-enumeration.
    return all(values[k]==v for k,v in ref.items() if k!='0:2414') and values['0:2414'] in ('00000100','00000000','00000200')
def run(profiles, delayed=False):
    req(not delayed or profiles==[("stock",())],"status window is only for stock")
    ident=attr(hs/'serial')
    req(ident and not ss.exists() and attr(hs/'speed')=='480','no HS unit')
    path=out/f'bounded-{now()}.json'
    log={'tests':[],'started':now(),'events':[]}
    def event(action):log['events'].append([now(),action,config()])
    def save():
        temp=path.with_suffix('.tmp')
        temp.write_text(json.dumps(log,indent=1))
        temp.replace(path)
    print(path.name,flush=True)
    def config():return attr(hs/'bConfigurationValue')
    def same():
        return attr(hs/'serial')==ident and attr(hs/'devnum')==str(d.address) and attr(hs/'speed')=='480' and not ss.exists()
    def bind():
        dev,=usb.core.find(find_all=True,idVendor=0xb95,idProduct=0x1790)
        req(dev.bus==1 and dev.port_numbers==(1,) and dev.bcdDevice==512 and attr(hs/'devnum')==str(dev.address) and attr(hs/'serial')==ident,'identity changed')
        req(attr(hs/'bConfigurationValue')=='2' and [attr(p) for p in hs.glob('*/net/*/carrier')]==['0'],'target not idle')
        return dev
    def select():
        req(same(),'device changed')
        if d.is_kernel_driver_active(0):d.detach_kernel_driver(0)
        event('select vendor')
        d.set_configuration(1);event('vendor accepted');time.sleep(2)
        req(same() and attr(hs/'bConfigurationValue')=='1','configuration error')
        fw=bytes(d.ctrl_transfer(0xc0,42,i,1,1,timeout=800)[0] for i in (253,254,255,252))
        log['fw']=fw.hex()
        event('version read')
        req(fw==bytes.fromhex('01000784'),'incorrect firmware')
    def release():
        if same():
            if attr(hs/'bConfigurationValue')!='2':
                if d.is_kernel_driver_active(0):d.detach_kernel_driver(0)
                event('select NCM')
                d.set_configuration(2);event('NCM accepted');time.sleep(1)
            if not d.is_kernel_driver_active(0):d.attach_kernel_driver(0);time.sleep(.3)
        usb.util.dispose_resources(d)
    def read(k):
        v=bytes(d.ctrl_transfer(0xc0,0x81,k[1],k[0],4,timeout=550))
        req(len(v)==4,'short IN')
        return int.from_bytes(v,'little')
    def wr(k,v):
        req(same() and attr(hs/'bConfigurationValue')=='1' and k in base and v in (base[k],alt[k]),'write guard')
        a=now()
        count=d.ctrl_transfer(0x40,0x81,k[1],k[0],v.to_bytes(4,'little'),timeout=800)
        b=now()
        row['writes'].append([a,b,key(k),f'{v:08x}',count])
        req(count==4,'short OUT')
        return b,b-a
    def snap():return {key(k):f'{read(k):08x}' for k in regs}
    def rollback():
        for k in (G,D,B):
            val=read(k)
            if val!=base[k]:
                req(val==alt[k] and k in touched,'unexpected value during restore')
                wr(k,base[k])
            req(read(k)==base[k],'failed restore')
        row['restored']=snap()
        event('rollback readback')
        row['match']=baseline_ok(row['restored'])
        req(all(row['restored'][key(k)]==ref[key(k)] for k in (*base,(0,0x1800),(0,0x2534))),'baseline incomplete')
    def pulse():
        row['before']=snap()
        req(baseline_ok(row['before']),'baseline differs from saved R4 reference')
        for k in changed:
            req(not m.abort and read(k)==base[k],'precondition')
            touched.add(k);wr(k,alt[k])
            req(read(k)==alt[k],'field write did not latch')
        time.sleep(.025)
        row['configured']=snap()
        event('configured readback')
        req(all(v==(f'{alt[k]:08x}' if k in changed else row['before'][key(k)]) for k in regs for v in [row['configured'][key(k)]]),'configuration drift')
        req(not m.abort and same() and attr(hs.parent/'usb2/power/runtime_status')=='active','cancelled or port changed')
        touched.add(G)
        low,cost=wr(G,0)
        req(read(G)==0,'gate failed')
        time.sleep(max(0,(low+50_000_000-min(16_000_000,cost)-now())/1e9))
        start,_=wr(G,1)
        row['hold_ms']=(start-low)/1e6
        row['origin_ns']=start
        # Record timing before submission as well as after completion.
        row['first_read_plan_ms']=40 if delayed else 650
        if delayed:
            time.sleep(max(0,(start+40_000_000-now())/1e9))
            for k in [(0,0x2414),(0,0x2534),(0,0x2414)]:
                if m.abort or not same():break
                begin=now()
                row['reads'].append([begin-start,key(k),None,None])
                result=read(k)
                row['reads'][-1][2:]=[now()-start,f'{result:08x}']
                if (k[1]==0x2534 and result&63 not in (1,5,6)):break
        # Loss of the original HS handle always ends writes to that handle.
        last=None
        row['host']=[]
        while now()-start<650_000_000:
            val=[attr(hs/'speed'),attr(ss/'speed'),attr(hs/'devnum')==str(d.address)]
            if last!=val:row['host'].append([(now()-start)/1e6,*val]);last=val
            if val[1]:break
            time.sleep(.002)
        if same():
            row['settled']=snap()
        else:
            row['handover']=True
    d=None
    try:
        for name,changed in profiles:
            if m.abort or ss.exists():break
            row={'profile':name,'writes':[],'reads':[]}
            log['tests'].append(row); touched=set()
            if d is None:
                d=bind()
                select()
            req(same() and config()=='1','vendor interface changed')
            try:
                pulse()
            except usb.core.USBError as exc:
                row['usb_error']=exc.errno
                row['error_ns']=now()
                if 'origin_ns' not in row:raise
                time.sleep(.35)
            finally:
                if same() and touched:
                    try:rollback()
                    except usb.core.USBError:
                        time.sleep(.5)
                        if same():rollback()
                save()
            row['reconnected']=not same()
            if row['reconnected']:
                usb.util.dispose_resources(d)
                d=None
                save()
                for _ in range(360):
                    if ss.exists() or (attr(hs/'serial')==ident and config()=='2' and any(hs.glob('*/net/*/carrier'))):break
                    if m.abort:break
                    time.sleep(.05)
                if ss.exists():
                    for _ in range(100):
                        if attr(ss/'speed') and attr(ss/'bConfigurationValue'):break
                        time.sleep(.03)
                    row['ss_speed']=attr(ss/'speed')
                    row['ss_same_unit']=attr(ss/'serial')==ident and attr(ss/'idVendor')=='0b95' and attr(ss/'idProduct')=='1790'
                    print('SS port appeared, stopped',row['ss_speed'],row['ss_same_unit'],flush=True)
                    break
                req(attr(hs/'serial')==ident and not m.abort,'no same-device reattachment')
                time.sleep(.7)
                d=bind()
                select()
                row['after_reconnect']=snap()
                rollback()
            req(row.get('match'),'register baseline did not fully recover')
            print(name,row.get('hold_ms'),'ms','usb_error',row.get('usb_error'),'reconnected',row['reconnected'],'restored',row['match'],flush=True)
            save()
            time.sleep(.45)
    finally:
        try:
            if d is not None:release()
        finally:
            log['final']={'hs':attr(hs/'speed'),'ss':attr(ss/'speed'),'config':config(),'drivers':[f.resolve().name for f in hs.glob('*/driver')]}
            print(log['final']);save()
if __name__=='__main__':
    choices={name:fields for name,fields in order}
    names=sys.argv[2:]
    req(sys.argv[1:2] in (['--volatile'],['--stock-window']) and names and len(set(names))==len(names) and set(names)<=choices.keys(),'explicit distinct profiles required')
    os.umask(0o077)
    for sig in (signal.SIGHUP,signal.SIGINT,signal.SIGTERM):signal.signal(sig,stop)
    with (root/'outputs/efuse-review/.trial.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        with open('/dev/bus/usb/002/001','rb',buffering=0) as hub:
            req(hub.read(12)[8:12]==bytes.fromhex('6b1d0300'),'wrong hub')
            run([(name,choices[name]) for name in names],delayed=sys.argv[1]=="--stock-window")
