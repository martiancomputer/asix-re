"""Read the existing ASIX interface-string channel through standard USB EP0 IN."""

import argparse
import ctypes
import json
import os
from pathlib import Path

from probe import ControlTransfer


def read_string(fd, descriptor, language):
    buffer = (ctypes.c_ubyte * 255)()
    control = ControlTransfer(0x80, 6, descriptor, language, 255, 2000,
                              ctypes.addressof(buffer))
    libc = ctypes.CDLL(None, use_errno=True)
    result = libc.ioctl(fd, ctypes.c_ulong(0xC0005500 | (ctypes.sizeof(control) << 16)),
                        ctypes.byref(control))
    if result < 0:
        raise OSError(ctypes.get_errno(), os.strerror(ctypes.get_errno()))
    data = bytes(buffer[:result])
    if len(data) < 2 or data[1] != 3 or data[0] != len(data) or len(data) % 2:
        raise ValueError(f"Malformed string descriptor: {data.hex()}")
    return data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("port", help="USB sysfs port, for example 1-1")
    args = parser.parse_args()
    if Path(args.port).name != args.port or args.port in (".", ".."):
        parser.error("Specify a USB sysfs port name")
    port = Path("/sys/bus/usb/devices") / args.port
    identity = [(port / key).read_text().strip() for key in
                ("idVendor", "idProduct", "bcdDevice")]
    if identity != ["0b95", "1790", "0200"]:
        parser.error("Expected ASIX 0b95:1790, bcdDevice 2.00")
    node = "/dev/bus/usb/%03d/%03d" % (int((port / "busnum").read_text()),
                                      int((port / "devnum").read_text()))
    fd = os.open(node, os.O_RDWR)
    try:
        descriptor = os.pread(fd, 18, 0)
        if descriptor[8:14] != bytes.fromhex("950b90170002"):
            raise ValueError("USB device identity changed")
        languages = read_string(fd, 0x0300, 0)
        if bytes.fromhex("0904") not in [languages[i:i+2] for i in range(2, len(languages), 2)]:
            raise ValueError("Device does not advertise language 0x0409")
        data = read_string(fd, 0x0304, 0x0409)
        text = data[2:].decode("utf-16-le")
        print(json.dumps({"string_index": 4, "language": "0409", "text": text,
                          "raw": data.hex(), "canary_present": text == "Trace_Interface01"},
                         indent=2))
    finally:
        os.close(fd)


if __name__ == "__main__":
    main()
