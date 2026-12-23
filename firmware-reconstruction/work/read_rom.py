import hashlib
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "outputs/ax88179a-firmware/tools"))
from probe import read_usb
import os

p = Path("/sys/bus/usb/devices/1-1")
assert [(p / k).read_text().strip() for k in ("idVendor", "idProduct", "bcdDevice")] == ["0b95", "1790", "0200"]
with open("/dev/bus/usb/%03d/%03d" % (int((p/"busnum").read_text()), int((p/"devnum").read_text())), "r+b", buffering=0) as f:
    def page(i):
        return read_usb(f.fileno(), 0x21, i >> 16, i & 65535, 256)
    header = page(0)
    print("SPI magic:", header[:2].hex(), flush=True)
    if header[:2] != b"\x5a\xa5":
        raise SystemExit("No valid header at offset zero")
    for n in (1, 2):
        with open(Path(sys.argv[1]) / f"rom-{n}.bin", "xb") as out:
            for i in range(0, 524288, 256):
                out.write(page(i))
                if i % 131072 == 0:
                    print(n, "offset", i, flush=True)
