import usb.core
import usb.util
import hashlib
import os
import time
from pathlib import Path

os.umask(0o077)
out = Path("outputs/asix-comparison")
image = (out/"r0-1.0.6.bin").read_bytes()
backup = Path("outputs/asix-108/before-d16.bin")
assert not backup.exists()
assert len(image)==79360 and hashlib.sha256(image).hexdigest()=="c44bed76d156f27c6cf3ccdc3097986a01edabaf704c3b329f909c47c97a0eb2"
previous = image.ljust(524288,b"\xff")
image = Path("outputs/asix-108/diag108.bin").read_bytes()
assert __debug__ and hashlib.sha256(image).hexdigest()=="d1597570fca70d60406b6f9826e29417dd83fa3e883e22e5e0fcfbc2b0bbf30e"
previous = image.ljust(524288,b"\xff")
image = Path("outputs/asix-108/diag108-d2.bin").read_bytes()
assert hashlib.sha256(image).hexdigest()=="c6ea80b4962cf22c2b5769a1b20d5a7660caf9effe3e5471e8933d2cfcbb11f8"
previous = image.ljust(524288,b"\xff")
image = Path("outputs/asix-108/diag108-d3.bin").read_bytes()
assert hashlib.sha256(image).hexdigest()=="f2b6b36162eb36360111c13ac596a419c092d96fc2c30a0915bc69e99f46eab8"
import binascii
previous = image.ljust(524288,b"\xff")
image = Path("outputs/asix-108/diag108-d4.bin").read_bytes()
assert hashlib.sha256(image).hexdigest()=="9f6e7a43ccee1be637830a833d22fab5a13e8a8e822605eecb1d3fbbe948de81"
previous = image.ljust(524288,b"\xff")
image = Path("outputs/asix-108/diag108-d5.bin").read_bytes()
assert hashlib.sha256(image).hexdigest()=="8f9455edd5735514aa944285a19585c73b1b4a1537241f22f71daefad6f614c2"
previous = image.ljust(524288,b"\xff")
image = Path("outputs/asix-108/diag108-d6.bin").read_bytes()
assert hashlib.sha256(image).hexdigest()=="11be672b303b7f278f1f4b5d860c1e81fbfb482d9b3b7e4e1b3655f8ed7b3070"
previous = image.ljust(524288,b"\xff")
image = Path("outputs/asix-108/diag108-d7.bin").read_bytes()
assert hashlib.sha256(image).hexdigest()=="4cf45d300631d66217cdf1bd25810c2db988e7b340588448802cdc2040b66a8a"
previous=image.ljust(524288,b"\xff")
image=Path("outputs/asix-108/diag108-d8.bin").read_bytes()
assert hashlib.sha256(image).hexdigest()=="ff78be4e690766e962f930564ed14db01d49d3eab77664ad196e51efe34c4866"
previous=image.ljust(524288,b"\xff")
image=Path("outputs/asix-108/diag108-d9.bin").read_bytes()
assert hashlib.sha256(image).hexdigest()=="130e6bac6bd177370639c1e65a72d293d9f7742a13d1d2d74585d42007db440e"
previous=image.ljust(524288,b"\xff")
image=Path("outputs/asix-108/diag108-d10.bin").read_bytes()
assert hashlib.sha256(image).hexdigest()=="0abc5b9e980cfedaf499d93f40217fca5264e8b075688982332632677402b400"
previous=image.ljust(524288,b"\xff")
image=Path("outputs/asix-108/diag108-d11.bin").read_bytes()
assert hashlib.sha256(image).hexdigest()=="ccf6f2a2fc3c66e9d8f46197bebdbd2fe3fc94c9aa2a6b2a72e20c2ec7d28d52"
previous=image.ljust(524288,b"\xff")
image=Path("outputs/asix-108/diag108-d12.bin").read_bytes()
assert hashlib.sha256(image).hexdigest()=="dfeeb11b87e87a408ff7816b8f7d849bebacf7e5786489fa83e1dfbc59b2727e"
previous=image.ljust(524288,b"\xff")
image=Path("outputs/asix-108/diag108-d13.bin").read_bytes()
assert hashlib.sha256(image).hexdigest()=="db48676c48765efba900d1eedf09d62c2c98864af626d5ed99ad26c5ccb223cb"
previous=image.ljust(524288,b"\xff")
image=Path("outputs/asix-108/diag108-d14.bin").read_bytes()
assert hashlib.sha256(image).hexdigest()=="671cf3282339b0dba9a6bd6d7ff1248edc465685d89f8b0404c5acae4fe64136"
previous=image.ljust(524288,b"\xff")
image=Path("outputs/asix-108/diag108-d15.bin").read_bytes()
assert hashlib.sha256(image).hexdigest()=="e0746966653ca8c247d6e6e8d0d5df4d1ab21afc945b269b9b387c284979ac07"
previous=image.ljust(524288,b"\xff")
image=Path("outputs/asix-108/diag108-d16.bin").read_bytes()
assert hashlib.sha256(image).hexdigest()=="a1d0d0d896f0ab86d8216fe3a6445775d0ed5eccf001c8107b4e463326f137ef"
assert binascii.crc_hqx(image[512:512+78955],0)==int.from_bytes(image[12:14],"big")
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
assert dev.address == 63 and dev.bus == 1
assert version(dev)==bytes.fromhex("01000884")
reset(159,0x5a5a,0xa5a5)
dev=connect()
before=read_all()
assert before==previous
with backup.open("xb") as f:
    f.write(before)
    f.flush()
    os.fsync(f.fileno())
assert backup.read_bytes()==before
print("Backup verified, programming D16")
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
assert v[:3]==bytes.fromhex("010008") and v[3]&128
