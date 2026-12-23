"""Program the verified R4 image using the ASIX v4.1.0 ROM USB protocol."""
import ctypes as c
import hashlib
import os
from pathlib import Path
import sys
import time
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "outputs/ax88179a-firmware/tools"))
from probe import ControlTransfer

root = Path(__file__).resolve().parent.parent
image = (root / "outputs/ax88179a-spi-backup.bin").read_bytes()
baseline = (root / "outputs/ax88179a-spi-backup.bin").read_bytes()
assert hashlib.sha256(image).hexdigest() == "90df46d7566bf4fc878fe85f26ce9018c16e5a9a60acca9051e86e0df68d2bad"
assert hashlib.sha256(baseline).hexdigest() == "90df46d7566bf4fc878fe85f26ce9018c16e5a9a60acca9051e86e0df68d2bad"
lib = c.CDLL(None, use_errno=True)

def connect():
    p = Path("/sys/bus/usb/devices/1-1")
    assert [(p/k).read_text().strip() for k in ("idVendor","idProduct","bcdDevice")] == ["0b95","1790","0200"]
    return os.open("/dev/bus/usb/%03d/%03d" % (int((p/"busnum").read_text()), int((p/"devnum").read_text())), os.O_RDWR)

def transfer(req, val=0, idx=0, data=b"", length=None, timeout=2000):
    reading = length is not None
    n = length if reading else len(data)
    buf = (c.c_ubyte * n)()
    if data:
        c.memmove(buf, data, n)
    t = ControlTransfer(0xc0 if reading else 0x40, req, val, idx, n, timeout, c.addressof(buf))
    r = lib.ioctl(fd, c.c_ulong(0xc0005500 | (c.sizeof(t)<<16)), c.byref(t))
    if r != n:
        raise OSError(c.get_errno(), f"request {req:#x}, offset {val:#x}/{idx:#x}, result {r}")
    return bytes(buf)

def read_all():
    return b"".join(transfer(0x21, i>>16, i&65535, length=256) for i in range(0,524288,256))

fd = connect()
try:
    rom = transfer(0x21, length=256)[:2] == b"\x5a\xa5"
except OSError:
    rom = False
if not rom:
    transfer(0x01, 0x24, 1, length=1)
    try:
        transfer(0x9f, 0x5a5a, 0xa5a5)
    except OSError as error:
        if error.errno not in (19, 108):
            raise
    os.close(fd)
    for attempt in range(15):
        time.sleep(1)
        try:
            fd = connect()
            assert transfer(0x21, length=256)[:2] == b"\x5a\xa5"
            break
        except (OSError, FileNotFoundError, AssertionError):
            if attempt == 14:
                raise
print("Reading ROM SPI backup", flush=True)
before = read_all()
stock = (root / "outputs/ax88179a-firmware/build/ax88179a-r4.bin").read_bytes()
assert hashlib.sha256(stock).hexdigest() == "aae3ae10bb1193c02ca4215c19c4ca0fa59416666b160785688eab07aa63dac7"
canary = (root / "outputs/ax88179a-firmware/build/asix-r4-readout-canary.bin").read_bytes()
assert hashlib.sha256(canary).hexdigest() == "74d63544dc29ed66231a24ce69da2d2aa200d6dc56f87e28badb93940ad9b90c"
snapshot = (root / "outputs/ax88179a-firmware/build/asix-snapshot-UNVALIDATED.bin").read_bytes()
assert hashlib.sha256(snapshot).hexdigest() == "b523b0196999cf0a71d1c3052bd70971f79eccc74734451f42a49345969721c7"
assert before in (baseline, stock + baseline[len(stock):], canary + baseline[len(canary):], snapshot + baseline[len(snapshot):]), "Unexpected pre-erase SPI contents"
backup_path = root / "outputs/asix-spi-before-restore.bin"
with backup_path.open("xb") as f:
    f.write(before)
    f.flush()
    os.fsync(f.fileno())
print("Verified baseline. Erasing flash", flush=True)
transfer(0x22)
transfer(0x25, timeout=131072)
transfer(0x23)
expected = image + before[len(image):]
assert all(x == 255 for x in expected[len(image):])
transfer(0x22)
for i in range(512,len(image),256):
    transfer(0x24, i>>16, i&65535, expected[i:i+256])
    time.sleep(.01)
transfer(0x23)
check = read_all()
assert check[512:] == expected[512:], "Payload readback failed; header has not been written"
print("Payload verified. Programming boot header", flush=True)
transfer(0x22)
for i in (0,256):
    transfer(0x24, 0, i, expected[i:i+256])
    time.sleep(.01)
transfer(0x23)
assert read_all() == expected, "Final SPI verification failed"
print("Full 512 KiB SPI readback verified", flush=True)
try:
    transfer(0x10, 0x18e8, 0xf, (1).to_bytes(4,"little"))
except OSError as error:
    if error.errno not in (19,108):
        raise
os.close(fd)
print("Software reset requested", flush=True)
