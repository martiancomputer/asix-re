"""Single old-scheme preference trial with normal driver binding."""
import os,signal,time,fcntl,sys
from pathlib import Path
base=Path('/sys/bus/usb/devices')
port=base/'usb1/1-0:1.0/usb1-port1'
q=port/'quirks'
def read(p):
    try:return p.read_text().strip()
    except OSError:return ''
def target(p):
    return (read(p/'idVendor'),read(p/'idProduct'))==('0b95','1790')
def drivers(p):
    return sorted(i.resolve().name for i in base.glob(p.name+':*/driver'))
def stop(*a):raise KeyboardInterrupt
p=base/'1-1'
if not target(p) or read(p/'speed')!='480' or drivers(p)!=['cdc_ncm']*2 or (port/'peer').resolve().name!='usb2-port1':sys.exit('Expected the ASIX on the original port with both drivers active.')
if any(read(n/'carrier')=='1' or list(n.glob('upper_*')) for n in p.glob('*/net/*')):sys.exit('Ethernet in use.')
if any(read(base/f'usb{i}/interface_authorized_default')!='1' for i in (1,2)) or read(q)!='00000000':sys.exit('Unexpected initial policy.')
if '--check' in sys.argv:print('Preflight passed');sys.exit()
lock=os.open('/run/asix-old-scheme.lock',os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW,0o600)
fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
signals=(signal.SIGTERM,signal.SIGINT,signal.SIGHUP)
for s in signals:signal.signal(s,stop)
old=read(p/'devnum')
try:
    q.write_text('1\n')
    if read(q)!='00000001':sys.exit('Preference failed')
    print('ARMED. Unplug ASIX for 10 s, reconnect same way within 120 s. Binding allowed.',flush=True)
    end=time.monotonic()+120
    while time.monotonic()<end:
        for n in (p,base/'2-1'):
            if not target(n) or not read(n/'devnum') or (n==p and read(n/'devnum')==old):continue
            if not read(n/'bConfigurationValue'):continue
            time.sleep(2)
            print('Speed',read(n/'speed'),'drivers',drivers(n))
            sys.exit()
        time.sleep(.02)
    print('Timeout')
finally:
    for s in signals:signal.signal(s,signal.SIG_IGN)
    if read(q)=='00000001':q.write_text('0\n')
    print('Final quirks',read(q))
