"""Verify R4 instruction boundaries and trace call sites before patching."""
import hashlib
from pathlib import Path
import struct
import sys

from rebuild import R4_SHA256, rebuild


def check(image):
    if hashlib.sha256(image).hexdigest() != R4_SHA256:
        raise ValueError("Expected exact vendor R4 image")
    rebuild(image)
    header_size, payload_size = struct.unpack_from(">II", image, 4)
    code = image[header_size:header_size + payload_size]

    def expect(offset, hex_bytes):
        expected = bytes.fromhex(hex_bytes)
        if code[offset:offset + len(expected)] != expected:
            raise ValueError(f"Unexpected instructions at {offset:#x}")

    # SETB C; JBC EA; CLR C; PUSH PSW; MOV B6,R7; MOV R7,B7;
    # POP PSW; MOV EA,C; RET.
    expect(0x2531, "d3 10 af 01 c3 c0 d0 8f b6 af b7 d0 d0 92 af 22")
    for call, branch, sequence in (
        (0x40b3, 0x40b7, "7f b1 11 25 31 ef 30 e7 2c"),
        (0x4143, 0x414a, "7f 89 11 25 31 78 0f ef f6 20 e3 30"),
    ):
        expect(call - 2, sequence)
        target = ((call + 3) & 0xF80000) | ((code[call] >> 5) << 16)
        target |= int.from_bytes(code[call + 1:call + 3], "big")
        if target != 0x2531:
            raise ValueError(f"Unexpected call destination {target:#x}")
        displacement = int.from_bytes(code[branch + 2:branch + 3], "big", signed=True)
        print(f"Call {call:#06x}, branch {branch:#06x}, taken {branch + 3 + displacement:#06x}")


if __name__ == "__main__":
    check(Path(sys.argv[1]).read_bytes())
