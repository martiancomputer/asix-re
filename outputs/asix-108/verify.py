from pathlib import Path
from read import decode
import sys, struct, hashlib, binascii

root = Path(__file__).resolve().parent
base = Path(sys.argv[1]).read_bytes()
image = (root/"diag108-d1-carry.bin").read_bytes()
original = (root/"diag108.bin").read_bytes()
assert hashlib.sha256(original).hexdigest()=="d1597570fca70d60406b6f9826e29417dd83fa3e883e22e5e0fcfbc2b0bbf30e"
assert len(image)==len(original)
assert [i for i in range(len(image)) if image[i]!=original[i]] == [0x13]
assert hashlib.sha256(base).hexdigest()=="aae3ae10bb1193c02ca4215c19c4ca0fa59416666b160785688eab07aa63dac7"
assert len(base)==len(image)==79872
assert struct.unpack_from(">II",image,4)==(512,78955)
p=image[512:512+78955]
assert binascii.crc_hqx(p,0)==int.from_bytes(image[12:14],"big")
def folded_valid(data):
    return sum(struct.unpack_from(">10H",data)) % 65535 == 0

assert folded_valid(base) and folded_valid(image) and not folded_valid(original)
allowed={12,13,18,19}
for start,end in [(0x141,0x163),(0x1002,0x1003),(0x7481,0x74a4),(0x4079,0x4095),(0x414d,0x4166)]:
    allowed.update(range(start+512,end+512))
assert all(a==b or i in allowed for i,(a,b) in enumerate(zip(base,image)))
assert p[0x7481:0x748a]==base[0x769b:0x76a4]
listing=(root/"instructions.txt").read_text()
for line in ("007487 ACALL 0x002531","0074aa ACALL 0x00203b","00414a JB 0xe3,0x00417d","Boundaries verified"):
    assert line in listing
for raw in range(256):
    desc=bytearray(p[0x13f:0x163])
    for i,v in enumerate([83,69,67,raw,raw&127,raw,2,raw&247,123]):
        desc[12+i*2]=v
    assert f"BE raw={raw:02x}" in decode(desc)
print("PASS: bounds, checksums, call targets, 256 decoder cases",image[12:14].hex(),image[18:20].hex())
d2 = (root/"diag108-d2.bin").read_bytes()
assert len(d2)==len(original)
changes={i for i,(a,b) in enumerate(zip(original,d2)) if a!=b}
assert changes == {12,13,18,19,0x35d,0x361}
assert sum(struct.unpack_from(">10H",d2))==65535 and folded_valid(d2)
crc=0
for value in d2[512:512+78955]:
    crc ^= value << 8
    for _ in range(8):
        crc = ((crc << 1) ^ (0x1021 if crc & 0x8000 else 0)) & 65535
assert crc == int.from_bytes(d2[12:14],"big")
desc=bytearray(d2[0x33f:0x363])
assert decode(desc)=="D2 | D108-..."
for raw in range(256):
    for i,v in enumerate([83,69,67,raw,raw&127,raw,2,raw&247,123]):
        desc[12+i*2]=v
    assert decode(desc).startswith("D2 | D108-SEC")
print("D2 PASS: exact change set, both header rules, independent CRC, decoder",hex(crc),d2[18:20].hex())
