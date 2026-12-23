"""Build local diagnostic 1.0.8-d1 from the pinned ASIX 1.0.7 R4."""
from pathlib import Path
import struct, binascii, hashlib, sys

raw = Path(sys.argv[1]).read_bytes()
assert hashlib.sha256(raw).hexdigest() == "aae3ae10bb1193c02ca4215c19c4ca0fa59416666b160785688eab07aa63dac7"
base, size = struct.unpack_from(">II", raw, 4)
assert (base, size) == (512, 78955)
p = bytearray(raw[base:base+size])
out = Path(__file__).resolve().parent

def patch(start, end, code):
    assert len(code) <= end-start
    p[start:end] = code.ljust(end-start, b"\0")

def ptr(addr):
    return b"\x90" + addr.to_bytes(3, "big")

def slot(index):
    return ptr(0x149f + 2*index)

def copy_byte(source, index):
    return ptr(source) + b"\xe0" + slot(index) + b"\xf0"

# UTF16 U+0100..U+01FF keeps raw zero bytes distinct from a string terminator.
assert p[0x141:0x163] == "Network_Interface".encode("utf-16le")
p[0x141:0x163] = ("D108-..." + "\u0100"*7 + "D1").encode("utf-16le")
assert p[0x1000:0x1003] == bytes([1,0,7])
p[0x1002] = 8
# Replace E53 optional output. Keep both ACALL targets on their original page.
assert p[0x749b:0x74a4].hex() == "e4312efe7fbe112531"
startup = p[0x749b:0x74a4] + slot(8) + bytes.fromhex("ef f0")
startup += slot(9) + bytes.fromhex("ef 54 7f f0")
startup += slot(5) + bytes.fromhex("74 53 f0")
patch(0x7481,0x74a4,startup)
# Replace optional 300_ trace. Original next instruction reloads DPTR and A.
patch(0x4079,0x4095,copy_byte(0x76e,10)+copy_byte(0x740,11)+slot(6)+bytes.fromhex("74 45 f0"))
# Only on the bit-3-clear path. Read the same indirect byte as the old logger.
patch(0x414d,0x4166,slot(12)+bytes.fromhex("e6 f0")+copy_byte(0x1676,13)+slot(7)+bytes.fromhex("74 43 f0"))
image = bytearray(raw)
image[base:base+size] = p
struct.pack_into(">H",image,12,binascii.crc_hqx(p,0))
# Experimental end-around carry. Stock headers never exercised overflow.
total = sum(struct.unpack_from(">9H", image))
while total > 0xffff:
    total = (total & 0xffff) + (total >> 16)
struct.pack_into(">H", image, 18, 0xffff - total)
(out/"diag108-d1-carry.bin").write_bytes(image)
print(hashlib.sha256(image).hexdigest())

# D2 uses the spare descriptor field as a schema revision. Its header
# has no overflow, so both candidate checksum algorithms agree.
image[base+0x15d] = 2
image[base+0x161] = ord("2")
crc = binascii.crc_hqx(image[base:base+size], 0)
struct.pack_into(">H", image, 12, crc)
total = sum(struct.unpack_from(">9H", image))
if total > 65535:
    raise ValueError("D2 requires a carry-free header")
struct.pack_into(">H", image, 18, 65535-total)
(out/"diag108-d2.bin").write_bytes(image)
print("D2", hashlib.sha256(image).hexdigest())
