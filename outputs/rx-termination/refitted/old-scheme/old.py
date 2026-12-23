"""One attachment only. Run with sudo python3 -I -B old.py."""
from pathlib import Path
import os,time,signal,fcntl,sys
usb=Path('/sys/bus/usb')
dev=usb/'devices'
port=dev/'usb1/1-0:1.0/usb1-port1'
quirk=port/'quirks'
defaults=[dev/f'usb{i}/interface_authorized_default' for i in (1,2)]
def rd(p):
    try:return p.read_text().strip()
    except OSError:return ''
def put(p,v):
    p.write_text(str(v)+'\n')
    if rd(p)!=str(v):raise RuntimeError('readback failed on '+p.name)
def target(p):
    return [rd(p/k) for k in ('idVendor','idProduct','bcdDevice')]==['0b95','1790','0200']
def interfaces(p):
    return list(dev.glob(p.name+':*'))
def restore_device(p):
    if not target(p) or rd(p/'serial')!=serial:return
    for i in interfaces(p):
        if rd(i/'authorized')=='0':put(i/'authorized',1)
    for i in sorted(interfaces(p)):
        if not (i/'driver').exists() and rd(i/'authorized')=='1':
            try:(usb/'drivers_probe').write_text(i.name+'\n')
            except OSError as e:print('Reprobe:',e)
def stop(*args):raise KeyboardInterrupt
def main():
    global serial
    p=dev/'1-1'
    serial=rd(p/'serial')
    if not (target(p) and serial and rd(p/'speed')=='480' and (port/'peer').resolve().name=='usb2-port1'):
        sys.exit('Expected the idle ASIX on its original port. No changes.')
    if any(rd(i/'authorized')!='1' for i in interfaces(p)) or any(rd(n/'carrier')=='1' or list(n.glob('upper_*')) for n in p.glob('*/net/*')):
        sys.exit('Interface already disabled or in use. No changes.')
    original=rd(quirk); new=f'{int(original,16)|1:08x}'
    if not all(rd(f)=='1' for f in defaults):sys.exit('Unexpected bus policy. No changes.')
    print('Original port quirks',original,'both interface defaults 1',flush=True)
    if '--check' in sys.argv:return
    if os.geteuid()!=0:sys.exit('Run from an administrator terminal.')
    lock=os.open('/run/asix-old-scheme.lock',os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW,0o600)
    fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    signals=(signal.SIGTERM,signal.SIGINT,signal.SIGHUP)
    for s in signals:signal.signal(s,stop)
    oldnum=rd(p/'devnum')
    changed=[]
    try:
        put(quirk,new)
        for f in defaults:
            changed.append(f);put(f,0)
        if not target(p) or rd(p/'devnum')!=oldnum:raise RuntimeError('Device changed during setup')
        for i in interfaces(p):
            if rd(i/'authorized')=='1':put(i/'authorized',0)
        print('ARMED - unplug ASIX, wait 10 seconds and reconnect in the same socket within 120 seconds. Leave other USB devices alone.',flush=True)
        end=time.monotonic()+120
        while time.monotonic()<end:
            for n in (dev/'1-1',dev/'2-1'):
                if n==p and rd(n/'devnum')==oldnum:continue
                if not target(n) or rd(n/'serial')!=serial:continue
                ii=interfaces(n)
                if not ii or not rd(n/'bConfigurationValue'):continue
                if any((i/'driver').exists() or rd(i/'authorized')!='0' for i in ii):raise RuntimeError('Driver exclusion failed')
                for f in changed[:]:put(f,1);changed.remove(f)
                print('ASIX',rd(n/'speed'),'Mbps, all interfaces blocked. Restoring drivers in 30 seconds.',flush=True)
                time.sleep(30);return
            time.sleep(.02)
        print('Timeout')
    finally:
        for s in signals:signal.signal(s,signal.SIG_IGN)
        for f,v in [(f,1) for f in changed]+[(quirk,original)]:
            try:put(f,v)
            except Exception as e:print('RESTORE ERROR',f,e,flush=True)
        for n in (dev/'1-1',dev/'2-1'):restore_device(n)
        print('Final port quirks',rd(quirk),'interface defaults',[rd(f) for f in defaults],flush=True)
if __name__=='__main__':main()
