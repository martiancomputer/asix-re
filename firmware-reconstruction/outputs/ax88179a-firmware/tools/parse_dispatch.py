"""Parse the inline switch table used at R4 payload offset 0xDE70."""

from pathlib import Path
import argparse


def parse(payload, table=0xDE73):
    helper = bytes.fromhex("d093d083d082f8e4937012740193700da3a393f8740193f5828883e473")
    if payload[0xBD2:0xBD2 + len(helper)] != helper:
        raise ValueError("Unexpected switch helper prefix")
    if payload[0xDE6B:0xDE73] != bytes.fromhex("9000153fe0110bd2"):
        raise ValueError("Unexpected switch input load or call")
    if table not in (0xDE73, 0x1003B):
        raise ValueError("Unsupported table")
    if table == 0x1003B and payload[0x10033:0x1003B] != bytes.fromhex("9000153fe0110bd2"):
        raise ValueError("Unexpected second switch input")
    bank = table & 0xFF0000
    offset = table
    entries = []
    while offset + 4 <= len(payload):
        target = int.from_bytes(payload[offset:offset + 2], "big")
        if target == 0:
            return entries, bank | int.from_bytes(payload[offset + 2:offset + 4], "big")
        key = payload[offset + 2]
        if any(existing == key for _, existing, _ in entries):
            raise ValueError("Duplicate key")
        entries.append((offset, key, bank | target))
        offset += 3
    raise ValueError("Missing table terminator")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("payload", type=Path)
    parser.add_argument("--table", type=lambda s: int(s, 0), default=0xDE73)
    args = parser.parse_args()
    entries, default = parse(args.payload.read_bytes(), args.table)
    for offset, key, target in entries:
        print(f"{offset:06X} key={key:02X} target={target:06X}")
    print(f"default target={default:06X}")
