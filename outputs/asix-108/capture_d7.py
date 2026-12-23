import time
import usb.core
from pathlib import Path

start=time.monotonic()
last=None
initial=None
finish=None
path=Path(__file__).with_name(f"d7-{time.time_ns()}.log")
print(path)
with path.open("x") as log:
    while time.monotonic()-start<480:
        d=usb.core.find(idVendor=0xb95,idProduct=0x1790)
        state="detached"
        if d:
            try:
                b=bytes(d.ctrl_transfer(128,6,772,1033,255,timeout=800))
                key=(d.bus,d.address)
                if initial is None: initial=key
                speed=Path(f"/sys/bus/usb/devices/{d.bus}-{d.port_number}/speed").read_text().strip()
                if len(b)!=36 or b[2:8:2]!=b"D7S":
                    state=f"{key} {speed}M no D7 marker"
                else:
                    v=b[2::2]
                    state=(f"{key} {speed}M cfg={d.get_active_configuration().bConfigurationValue} loop={v[15]} early={v[3]:02x} "
                           f"raw1800={v[4:8].hex()} altLow16={v[8:10].hex()} "
                           f"everSS={v[10]} 0772={v[11]:02x} "
                           f"SS={v[12]} HS={v[13]} FS={v[14]}")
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
