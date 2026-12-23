import time
import usb.core
from pathlib import Path

start=time.monotonic()
last=None
initial=None
finish=None
path=Path(__file__).with_name(f"d11-{time.time_ns()}.log")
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
                if len(b)!=36 or b[2:8:2]!=b"D11":
                    state=f"{key} {speed}M no D11 marker"
                else:
                    v=b[2::2]
                    state=(f"{key} {speed}M cfg={d.get_active_configuration().bConfigurationValue} "
                           f"341cOR={v[3:7].hex()} 3418low={v[7]:02x} excludedLowOR={v[8]:02x} "
                           f"253cOR={v[9]:02x} 2540OR={v[10]:02x} 1000OR={v[11]:02x} "
                           f"1800first={v[12]:02x} latest={v[13]:02x} 0772={v[14]:02x} "
                           f"everSS={v[15]} pre1000OR={v[16]:02x}")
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
