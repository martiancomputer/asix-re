"""Offline R4 type-D analysis, with raw vendor-IN order assumed."""
import hashlib
from pathlib import Path
import sys

root = Path(__file__).resolve().parents[3]
code = (root / "work/r4-payload.bin").read_bytes()
trace = (root / "outputs/asix-startup-trace.txt").read_text()
if hashlib.sha256(code).hexdigest() != "9738dff048958df09d61d3dfc6cb373ec3ce037e9ea39cf514547811e1abb176":
    raise ValueError("Expected the R4 payload")
for line in ("CALL CODE:00c8e8 -> CODE:00d5cd", "BRANCH CODE:00a728 AJMP 0x00a9b2"):
    if line not in trace:
        raise ValueError(line)
table = {}
pos = 0x2821
while code[pos:pos+2] != bytes(2):
    table[code[pos+2]] = int.from_bytes(code[pos:pos+2], "big")
    pos += 3
print("Generic record types:", sorted(table), "default", code[pos+2:pos+4].hex())
if 13 in table or code[pos+2:pos+4].hex() != "2c53":
    raise ValueError("Unexpected generic dispatch")

def branch(op):
    # R4 low operation switch at A709. Follow ADD/DEC/JZ/JNZ/AJMP.
    if op >= 64:
        return 0xa862
    pc = 0xa70a  # A709 reloads the operation byte from XRAM
    while pc <= 0xa728:
        ins = code[pc]
        if ins == 0x24:
            op = (op + code[pc+1]) & 255
            pc += 2
        elif ins == 0x14:
            op = (op - 1) & 255
            pc += 1
        elif ins in (0x60, 0x70):
            take = (op == 0) == (ins == 0x60)
            pc += 2 + (code[pc+1] if take else 0)
        elif ins == 1:
            return int.from_bytes(code[pc+1:pc+3], "big")
        else:
            raise ValueError(hex(pc))
    return pc

first, second = [Path(name).read_bytes() for name in sys.argv[1:]]
if len(first) != 640 or first != second:
    raise ValueError("Expected two identical 640-byte raw reads")
print("Handled low operations:", [hex(i) for i in range(64) if branch(i) != 0xa9b2])
for index in (5, 6):
    block = first[index*20:index*20+20]
    total = (block[0] & 15) + sum(block[1:4])
    while total > 15:
        total = (total >> 4) + (total & 15)
    if block[0] & 15 != 13 or block[0] >> 4 != 15-total:
        raise ValueError("Unexpected record or checksum")
    print(index, "fields", block[1], block[2], "words",
          *(block[i:i+4].hex() for i in range(0,16,4)),
          "branch if matched", hex(branch(block[1])))
