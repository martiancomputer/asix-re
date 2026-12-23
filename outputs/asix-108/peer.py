"""Monitor the mapped companion port without claiming or changing the root hub."""
import time,threading
from pathlib import Path
class Peer:
 def __init__(self,event):
    self.event=event
    self.port=(Path('/sys/bus/usb/devices/usb1/1-0:1.0/usb1-port1')/'peer').resolve(strict=True)
    if self.port.name!='usb2-port1':raise RuntimeError('peer changed')
    self.stop=threading.Event()
    self.thread=threading.Thread(target=self.poll,daemon=True)
 def poll(self):
    last=None
    count=0
    while not self.stop.is_set():
        state=tuple((self.port/x).read_text().strip() for x in ('state','disable','power/runtime_status'))
        if state!=last:self.event('peer',state=state)
        last=state
        count+=1
        self.stop.wait(.005)
    self.event('peer samples',count=count)
 def __enter__(self):
    self.thread.start()
    return self
 def __exit__(self,*exc):
    self.stop.set()
    self.thread.join()
