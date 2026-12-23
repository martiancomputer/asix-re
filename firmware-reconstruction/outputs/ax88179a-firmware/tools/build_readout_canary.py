"""Build a same-length interface-string canary for a controlled readout experiment."""
import binascii
import hashlib
from pathlib import Path
import struct

from rebuild import R4_SHA256

root = Path(__file__).resolve().parent.parent
original = (root / "build/ax88179a-r4.bin").read_bytes()
assert hashlib.sha256(original).hexdigest() == R4_SHA256
image = bytearray(original)
header, length = struct.unpack_from(">II", image, 4)
old = b"\x24\x03" + "Network_Interface".encode("utf-16le")
new = b"\x24\x03" + "Trace_Interface01".encode("utf-16le")
assert len(old) == len(new) == 36
locations = [i for i in range(len(image)) if image.startswith(old, i)]
assert len(locations) == 1, locations
offset = locations[0]
assert header <= offset and offset + 36 <= header + length
image[offset:offset+36] = new
struct.pack_into(">H", image, 12, binascii.crc_hqx(image[header:header+length], 0))
struct.pack_into(">H", image, 18, ~sum(struct.unpack_from(">9H", image)) & 65535)
allowed = set(range(offset, offset+36)) | {12,13,18,19}
assert all(i in allowed for i, (a,b) in enumerate(zip(original,image)) if a != b)
assert len(image) == len(original)
assert binascii.crc_hqx(image[header:header+length],0) == int.from_bytes(image[12:14],"big")
assert (sum(struct.unpack_from(">10H",image)) & 65535) == 65535
target = root / "build/asix-r4-readout-canary.bin"
target.write_bytes(image)
print("Interface descriptor container offset", hex(offset))
print("payload CRC", image[12:14].hex(), "header checksum", image[18:20].hex())
print("SHA256", hashlib.sha256(image).hexdigest())
print(target)
