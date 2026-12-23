import time
import usb.core
from pathlib import Path

start=time.monotonic()
last=None
initial=None
finish=None
path=Path(__file__).with_name(f"d9-{time.time_ns()}.log")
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
                if len(b)!=36 or b[2:6:2]!=b"D9":
                    state=f"{key} {speed}M no D9 marker"
                else:
                    v=b[2::2]
                    state=(f"{key} {speed}M cfg={d.get_active_configuration().bConfigurationValue} "
                           f"3e08low={v[2]:02x} valid={v[3]} "
                           f"3404mid={v[4]:02x}/{v[5]:02x} later16={v[6:8].hex()} "
                           f"gate={v[8]:02x} altCount={v[9]} first={v[10]} "
                           f"1800high={v[11]:02x}/{v[13]:02x} low={v[12]:02x}/{v[15]:02x} "
                           f"0772={v[14]:02x}")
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
