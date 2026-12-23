"""Read AX88179A diagnostics using the vendor driver v4.1.0 read requests."""

import ctypes
import os
from pathlib import Path


class ControlTransfer(ctypes.Structure):
    _fields_ = [
        ("request_type", ctypes.c_uint8),
        ("request", ctypes.c_uint8),
        ("value", ctypes.c_uint16),
        ("index", ctypes.c_uint16),
        ("length", ctypes.c_uint16),
        ("timeout_ms", ctypes.c_uint32),
        ("data", ctypes.c_void_p),
    ]


def read_usb(fd, request, value, index, length):
    buffer = (ctypes.c_ubyte * length)()
    transfer = ControlTransfer(
        0xC0, request, value, index, length, 1000, ctypes.addressof(buffer)
    )
    usbdevfs_control = 0xC0005500 | (ctypes.sizeof(ControlTransfer) << 16)
    libc = ctypes.CDLL(None, use_errno=True)
    count = libc.ioctl(fd, ctypes.c_ulong(usbdevfs_control), ctypes.byref(transfer))
    if count < 0:
        raise OSError(ctypes.get_errno(), os.strerror(ctypes.get_errno()))
    if count != length:
        raise ValueError(f"Expected {length} bytes, received {count}")
    return bytes(buffer)


import time

port = Path("/sys/bus/usb/devices/1-1")
def identity():
    return [(port / k).read_text().strip() for k in
            ("idVendor", "idProduct", "bcdDevice", "busnum", "devnum")]

device = identity()
if device[:3] != ["0b95", "1790", "0200"]:
    raise SystemExit("Unexpected device on 1-1")
cfg = port / "bConfigurationValue"
original = cfg.read_text().strip()
if original not in ("1", "2"):
    raise SystemExit("Unexpected USB configuration")
if any(p.read_text().strip() == "1" for p in port.glob("*/net/*/carrier")):
    raise SystemExit("Disconnect Ethernet cable first")
print("Original configuration", original, "speed", (port/"speed").read_text().strip())
try:
    if original != "1":
        cfg.write_text("1")
        time.sleep(3)
    if identity() != device or cfg.read_text().strip() != "1":
        raise SystemExit("Device or configuration changed")
    fd = os.open("/dev/bus/usb/%03d/%03d" % tuple(map(int, device[3:])), os.O_RDWR)
    try:
        if os.pread(fd,18,0)[8:14].hex() != "950b90170002":
            raise SystemExit("USB identity mismatch")
        def query(req, value, index=1, size=1):
            try:
                return read_usb(fd,req,value,index,size)
            except (OSError, ValueError) as error:
                print(hex(req), hex(value), error)
                return b""
        for reg in (0xfd,0xfe,0xff,0xfc):
            print(hex(reg), query(0x2a,reg).hex() or "failed")
        print("Link status",query(1,2).hex() or "failed")
        print("SPI header prefix",query(0x21,0,0,256)[:20].hex() or "failed")
    finally:
        os.close(fd)
finally:
    if original != "1" and port.exists() and identity() == device:
        cfg.write_text(original)
        print("Restored configuration",cfg.read_text().strip())
