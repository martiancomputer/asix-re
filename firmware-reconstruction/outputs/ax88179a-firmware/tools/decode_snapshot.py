"""Decode an index-4 descriptor hex dump without assigning selector meanings."""
import argparse

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("descriptor_hex")
args = parser.parse_args()
data = bytes.fromhex(args.descriptor_hex)
if len(data) != 36 or data[:2] != bytes((36,3)):
    parser.error("Expected a 36-byte USB string descriptor")
version, marker, selector, raw, modified, flags = data[2:14:2]
if (version,marker,selector,flags) != (1,0x53,0xbe,1):
    parser.error("No completed startup snapshot")
if modified != raw & 0x7f:
    parser.error("Snapshot invariant failed")
print(f"Startup reached; selector={selector:#04x}, raw={raw:#04x}, modified={modified:#04x}")
print("Snapshot precedes the original write; write success is not measured.")
