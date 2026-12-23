import time
import usb.core
from pathlib import Path

from decode_d16 import decode

start=time.monotonic()
last=None
initial=None
finish=None
path=Path(__file__).with_name(f"d16-{time.time_ns()}.log")
print(path)
with path.open("x") as log:
    while time.monotonic()-start<3600:
        d=usb.core.find(idVendor=0xb95,idProduct=0x1790)
        state="detached"
        if d:
            try:
                b=bytes(d.ctrl_transfer(128,6,772,1033,255,timeout=800))
                key=(d.bus,d.address)
                if initial is None: initial=key
                speed=Path(f"/sys/bus/usb/devices/{d.bus}-{d.port_number}/speed").read_text().strip()
                if len(b)!=36 or b[2:8:2] not in (b"D16",b"S16"):
                    state=f"{key} {speed}M no D16 marker"
                else:
                    state=f"{key} {speed}M cfg={d.get_active_configuration().bConfigurationValue} "+decode(b)
                if key!=initial and finish is None:finish=time.monotonic()+12
            except (OSError,usb.core.USBError) as e:
                state=str(e)
        if state!=last:
            line=f"{time.monotonic()-start:.3f} {state}"
            print(line,file=log,flush=True)
            if last is None or state=="detached" or last=="detached":print(line,flush=True)
            last=state
        if finish and time.monotonic()>finish:break
        time.sleep(.1)
