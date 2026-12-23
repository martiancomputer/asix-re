"""Compare the saved 1.0.4 dump and the two vendor containers offline."""
from pathlib import Path
from struct import unpack_from
from binascii import crc_hqx
import sys


def load(path):
    data = Path(path).read_bytes()
    header, length = unpack_from(">II", data, 4)
    payload = data[header:header + length]
    if (data[:2] != b"\x5a\xa5" or header != 512 or len(payload) != length
            or crc_hqx(payload, 0) != int.from_bytes(data[12:14], "big")
            or sum(unpack_from(">10H", data)) & 65535 != 65535):
        raise ValueError("Invalid image")
    return payload


images = [load(p) for p in sys.argv[1:]]
assert [p[4096:4099].hex() for p in images] == ["010004", "010006", "010007"]
for signature, length in [("12012003",18), ("050f160002",22), ("09024600",70),
                          ("09026800",104), ("09026200",98), ("09022e00",46),
                          ("09025600",86), ("09025000",80)]:
    starts = [p.index(bytes.fromhex(signature)) for p in images]
    blocks = [p[i:i+length] for p,i in zip(images, starts)]
    print(signature, list(map(hex, starts)), "changes from 4 to 6",
          [hex(i) for i,(x,y) in enumerate(zip(*blocks[:2])) if x != y])
    assert blocks[1] == blocks[2]
writers = [p[i:i+47] for p,i in zip(images,[0x214a,0x28f0,0x203b])]
assert len({w[:10]+w[11:] for w in writers}) == 1
for p in images:
    assert p.count(bytes.fromhex("6009747bf0a37481f08007746bf0a37480f0")) == 1
print("All checks passed")
