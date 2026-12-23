"""Passive xHCI PORTSC reader. No hardware writes or changes to power policy."""
import sys,time
from pathlib import Path
hub=Path('/sys/bus/usb/devices/usb2').resolve(strict=True)
peer=(hub/'2-0:1.0/usb2-port1/peer').resolve(strict=True)
if peer.name!='usb1-port1' or hub.parent.name!='<controller>':
    raise SystemExit('unexpected companion mapping')
p=Path('/sys/kernel/debug/usb/xhci')/hub.parent.name/'ports/port05/portsc'
def read():return p.read_text().strip().replace('\n',' ')
def emit(*args):print(*args,flush=True)
prev=read()
t0=time.monotonic_ns()
emit('start',t0,prev)
n=0;last=t0;gap=0;tick=t0
duration = 15 if sys.argv[1:] == ["--paired"] else 45
while time.monotonic_ns()-t0 < duration * 1_000_000_000:
    v=read()
    t=time.monotonic_ns();gap=max(t-last,gap);last=t;n+=1
    if v!=prev:
        emit('edge',t,v);prev=v
    if t-tick>=500_000_000:
        emit('tick',t,n,gap,v);tick=t;gap=0
    time.sleep(.0003)
emit('end',time.monotonic_ns(),n)
