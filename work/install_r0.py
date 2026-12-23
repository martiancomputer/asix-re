import usb.core
import usb.util
import hashlib
import os
import time
from pathlib import Path

os.umask(0o077)
out = Path("outputs/asix-comparison")
image = (out/"r0-1.0.6.bin").read_bytes()
backup = out/"before-r0.bin"
assert not backup.exists()
assert len(image)==79360 and hashlib.sha256(image).hexdigest()=="c44bed76d156f27c6cf3ccdc3097986a01edabaf704c3b329f909c47c97a0eb2"
expected = image.ljust(524288,b"\xff")

def connect():
    devices=list(usb.core.find(find_all=True,idVendor=0x0b95,idProduct=0x1790))
    d, = devices
    assert d.port_numbers==(1,) and d.bus in (1,2) and d.bcdDevice==512
    return d

def version(d):
    if d.get_active_configuration().bConfigurationValue != 1:
        if d.is_kernel_driver_active(0):
            d.detach_kernel_driver(0)
        d.set_configuration(1)
        time.sleep(2)
    v=bytes(d.ctrl_transfer(192,42,i,1,1)[0] for i in (253,254,255,252))
    print("Runtime",v.hex(),"link",d.ctrl_transfer(192,1,2,1,1)[0])
    return v

def send(cmd,a=0,b=0,data=b""):
    if dev.ctrl_transfer(64,cmd,a,b,data,timeout=131072)!=len(data):
        raise IOError("short write")

def reset(cmd,a,b,data=b""):
    try:
        send(cmd,a,b,data)
    except usb.core.USBError as e:
        if e.errno not in (5,19,108):raise
    usb.util.dispose_resources(dev)
    time.sleep(4)

def read_all():
    return b"".join(bytes(dev.ctrl_transfer(192,33,i>>16,i&65535,256)) for i in range(0,524288,256))

def program(start,end):
    send(34)
    try:
        for i in range(start,end,256):
            send(36,i>>16,i&65535,image[i:i+256])
            time.sleep(.01)
    finally:
        send(35)

dev=connect()
assert dev.address == 9 and dev.bus == 1
before=read_all()
assert hashlib.sha256(before).hexdigest()=="90df46d7566bf4fc878fe85f26ce9018c16e5a9a60acca9051e86e0df68d2bad"
with backup.open("xb") as f:
    f.write(before)
    f.flush()
    os.fsync(f.fileno())
assert backup.read_bytes()==before
print("Backup verified, programming R0")
send(34)
send(37)
send(35)
program(512,len(image))
assert read_all()[512:]==expected[512:]
print("Payload verified")
program(0,512)
assert read_all()==expected
print("Full SPI verified")
reset(16,0x18e8,15,b"\x01\0\0\0")
dev=connect()
v=version(dev)
assert v[:3]==bytes.fromhex("010006") and v[3]&128
