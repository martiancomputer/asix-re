import time
import usb.core
from pathlib import Path

start=time.monotonic()
last=None
initial=None
finish=None
path=Path(__file__).with_name(f"d8-{time.time_ns()}.log")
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
                if len(b)!=36 or b[2:6:2]!=b"D8":
                    state=f"{key} {speed}M no D8 marker"
                else:
                    v=b[2::2]
                    state=(f"{key} {speed}M cfg={d.get_active_configuration().bConfigurationValue} "
                           f"3e08={v[2:6].hex()} 3404={v[6:10].hex()} "
                           f"history={v[10:13].hex()} everSS={v[13]} "
                           f"0772={v[14]:02x} stagedHigh={v[15]:02x}")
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
