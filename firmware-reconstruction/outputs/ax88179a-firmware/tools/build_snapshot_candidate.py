"""Build an OFFLINE candidate; code-cave mapping and stack headroom need validation."""
import binascii
import hashlib
import json
from pathlib import Path
import struct
from rebuild import R4_SHA256

root = Path(__file__).resolve().parent.parent
original = (root / "build/ax88179a-r4.bin").read_bytes()
assert hashlib.sha256(original).hexdigest() == R4_SHA256
header, length = struct.unpack_from(">II", original, 4)
image = bytearray(original)
hook = 0x74a4
cave = 0xf998
assert original[header+hook:header+hook+4] == bytes.fromhex("ef547ffd")
stub = bytearray.fromhex("c0a8 c2af c0d0 c0e0 c093 c083 c082")

def store(address, instructions):
    stub.extend(b"\x90" + address.to_bytes(3, "big"))
    stub.extend(instructions)
    stub.append(0xf0)

# Index-4 UTF16 code units, preserving all high bytes and descriptor length.
# Marker written last. No undocumented peripheral registers are written.
store(0x149f, bytes.fromhex("7401"))  # format version
store(0x14a3, bytes.fromhex("74be"))  # selector
store(0x14a5, bytes.fromhex("ef"))    # raw R7
store(0x14a7, bytes.fromhex("ef547f"))
store(0x14a9, bytes.fromhex("7401"))  # read snapshot valid, no write verification
store(0x14a1, bytes.fromhex("7453"))  # execution marker S
stub.extend(bytes.fromhex("d082 d083 d093 d0e0 d0d0 d0a8 ef547ffd 22"))
assert original[header+cave:header+cave+len(stub)] == b"\xff"*len(stub)
image[header+hook:header+hook+4] = b"\x12" + cave.to_bytes(3,"big")
image[header+cave:header+cave+len(stub)] = stub
struct.pack_into(">H", image, 12, binascii.crc_hqx(image[header:header+length],0))
struct.pack_into(">H", image, 18, ~sum(struct.unpack_from(">9H",image)) & 65535)
allowed = set(range(header+hook,header+hook+4)) | set(range(header+cave,header+cave+len(stub))) | {12,13,18,19}
assert all(i in allowed for i,(a,b) in enumerate(zip(original,image)) if a!=b)
assert len(image) == len(original)
assert (sum(struct.unpack_from(">10H",image)) & 65535) == 65535
target = root / "build/asix-snapshot-UNVALIDATED.bin"
target.write_bytes(image)
(root / "build/startup-snapshot-stub.bin").write_bytes(stub)
manifest = {
    "image": target.name, "sha256": hashlib.sha256(image).hexdigest(),
    "hook": hex(hook), "candidate_code_address": hex(cave), "stub_bytes": len(stub),
    "status": "OFFLINE ONLY",
    "unverified": ["execution mapping of cave", "nine extra stack bytes including call",
                   "interrupt stack headroom", "runtime descriptor lifetime"],
    "fields": ["version", "execution_marker", "selector", "raw", "modified", "flags"],
}
(root / "build/snapshot-manifest.json").write_text(json.dumps(manifest,indent=2)+"\n")
print(json.dumps(manifest,indent=2))
