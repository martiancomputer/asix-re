import time
import usb.core
from pathlib import Path

def decode(b):
    sites=(0,0x4561,0x8ce8,0x8d87,0x8e80,0x8f75,0x10953,0x1f7e,0x48c9,0x916e,0x1095e,0x1f8d,0x46e6)
    out=[]
    for j,name in enumerate(('3E50','3404')):
        n=b[32+j]
        out.append(name+f" count={n}"+("+" if n>=4 else ""))
        for k in range(min(n,3)):
            i=8+12*j+4*k
            old,t,y,m=b[i:i+4]
            if not (1+6*j<=t<=6+6*j):
                out.append(f"invalid tag={t}")
                continue
            op='OR' if 7<=t<=10 else 'CLEAR'
            predicted=old|m if op=='OR' else old&~m
            out.append(f"@{sites[t]:04x} {old:02x} {op} {m:02x} expected={predicted:02x} "+('outgoing' if j else 'reread')+f"={y:02x}")
    return ' '.join(out)+f" preOR={b[34]:02x} rawSS={int(b[2]==83)} descriptor={b.hex()}"

start=time.monotonic()
last=None
initial=None
finish=None
path=Path(__file__).with_name(f"d15-{time.time_ns()}.log")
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
                if len(b)!=36 or b[2:8:2] not in (b"D15",b"S15"):
                    state=f"{key} {speed}M no D15 marker"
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
