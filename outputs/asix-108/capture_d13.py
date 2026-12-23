import time
import usb.core
from pathlib import Path

start=time.monotonic()
last=None
initial=None
finish=None
path=Path(__file__).with_name(f"d13-{time.time_ns()}.log")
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
                if len(b)!=36 or b[2:8:2] not in (b"D13",b"S13"):
                    state=f"{key} {speed}M no D13 marker"
                else:
                    v=b[2::2]
                    h=b[3::2]
                    speeds=",".join(f"{ {1:'33af',2:'92ae',3:'108f8'}.get(x>>3,'?')}={x&7}" for x in h[3:11] if x!=255)
                    state=(f"{key} {speed}M cfg={d.get_active_configuration().bConfigurationValue} "
                           f"4894={v[11]} read3E50={(h[11]-1)%256} read2534={(h[12]-1)%256} call10950={v[12]} "
                           f"3E50={v[3:7].hex()} 2534={v[7:11].hex()} low6={v[10]&63} "
                           f"1000={v[13:17].hex()} 1800=[{speeds}] rawSS={int(v[0]==83)} descriptor={b.hex()}")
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
