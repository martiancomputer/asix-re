from pathlib import Path
import binascii, hashlib, struct

root = Path(__file__).resolve().parent
base = (root/"diag108-d3.bin").read_bytes()
assert hashlib.sha256(base).hexdigest()=="f2b6b36162eb36360111c13ac596a419c092d96fc2c30a0915bc69e99f46eab8"
img = bytearray(base)
def patch(pc, old, new):
    start = 512 + pc
    before = bytes.fromhex(old)
    assert img[start:start+len(before)] == before
    assert len(new) <= len(before)
    img[start:start+len(before)] = new.ljust(len(before), b"\x00")

# Main-loop back edge reuses the five D3 copies. Publish a modulo-256 counter.
patch(0x429e,"01 3f 84",bytes.fromhex("01 3f 71"))
# Need to return from the copy chain. Split counter across the two regions.
patch(0x408d,"74 54 01 3f 7e 00 00 00",bytes.fromhex("90 00 14 ab 01 3f 7e"))
patch(0x3f7e,"90 00 14 ab f0 00",bytes.fromhex("e0 04 f0"))
# Bypass optional E2 print and use its space for the original conditional calls.
patch(0x40a7,"30 e0 41",bytes.fromhex("30 e0 58"))
patch(0x40eb,"11 17 ca 7b 81 7a 14 79 a6 11 17 8c 60 09 7b 81 7a 14 79 a6 11 10 79",
      bytes.fromhex("31 28 db 90 00 14 ad f0 60 30 31 2d 30 90 00 14 af f0 80 2b"))
patch(0x4122,"31 28 db 60 56 31 2d 30",bytes.fromhex("01 40 eb 80 56"))
# Clear the old BE exports. Slot 9 is the build tag.
patch(0x748a,"90 00 14 af ef f0 90 00 14 b1 ef 54 7f f0",b"")
img[0x34d:0x353]=bytes.fromhex("00 01 00 01 00 01")
img[0x361]=ord("4")
for tag in range(256):
    img[0x353]=tag
    crc=binascii.crc_hqx(img[512:512+78955],0)
    struct.pack_into(">H",img,12,crc)
    total=sum(struct.unpack_from(">9H",img))
    if total<=65535:
        break
struct.pack_into(">H",img,18,65535-total)
assert sum(struct.unpack_from(">10H",img))==65535
(root/"diag108-d4.bin").write_bytes(img)
print(hashlib.sha256(img).hexdigest())
