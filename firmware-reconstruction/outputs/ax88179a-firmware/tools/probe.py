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


def main():
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("port", help="USB sysfs port name, e.g. 1-1")
    args = parser.parse_args()
    if Path(args.port).name != args.port:
        parser.error("Specify a USB port name")
    port = Path("/sys/bus/usb/devices") / args.port
    bus = int((port / "busnum").read_text())
    device = int((port / "devnum").read_text())
    fd = os.open(f"/dev/bus/usb/{bus:03d}/{device:03d}", os.O_RDWR)
    try:
        descriptor = os.pread(fd, 18, 0)
        if descriptor[8:14] != bytes.fromhex("950b90170002"):
            parser.error("Expected 0b95:1790 with bcdDevice 2.00")
        print("USB configuration:", (port / "bConfigurationValue").read_text().strip())
        print("Host speed (Mbit/s):", (port / "speed").read_text().strip())
        checks = [
            (f"Firmware register 0x{register:02x}", 0x2A, register, 1, 1)
            for register in (0xFD, 0xFE, 0xFF, 0xFC)
        ]
        checks.append(("Device link status", 0x01, 0x02, 1, 1))
        checks.extend((f"eFuse block {block}", 0x05, block * 16, 0, 20)
                      for block in range(32))
        failed = False
        for label, request, value, index, length in checks:
            try:
                data = read_usb(fd, request, value, index, length)
                print(f"{label}: {data.hex() if length == 1 else 'populated' if any(data) else 'zero'}")
            except (OSError, ValueError) as error:
                failed = True
                print(f"{label}: {error}")
        return int(failed)
    finally:
        os.close(fd)


if __name__ == "__main__":
    raise SystemExit(main())
