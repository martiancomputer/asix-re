"""Validate and reconstruct the vendor R4 image from its original sections."""

import argparse
import binascii
import hashlib
from pathlib import Path
import struct
import zipfile


R4_SHA256 = "aae3ae10bb1193c02ca4215c19c4ca0fa59416666b160785688eab07aa63dac7"


def rebuild(image):
    if hashlib.sha256(image).hexdigest() != R4_SHA256:
        raise ValueError("Input must match the verified vendor R4 image")
    header_size, payload_size = struct.unpack_from(">II", image, 4)
    header = bytearray(image[:header_size])
    payload_end = header_size + payload_size
    payload = image[header_size:payload_end]
    padding = image[payload_end:]

    struct.pack_into(">H", header, 12, binascii.crc_hqx(payload, 0))
    header_checksum = ~sum(struct.unpack_from(">9H", header)) & 0xFFFF
    struct.pack_into(">H", header, 18, header_checksum)
    reconstructed = bytes(header) + payload + padding
    if reconstructed != image:
        raise ValueError("Reconstructed header or payload differs from vendor image")
    return reconstructed


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path, help="ASIX production tool v2.2.0 ZIP")
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    with zipfile.ZipFile(args.archive) as archive:
        image = archive.read("AX88179A_772D_Firmware_Image_v1.0.7_R4/ax88179a_772d.bin")
    result = rebuild(image)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_bytes(result)
    print(f"Byte-identical R4 reconstruction ({len(result)} bytes): {args.output}")


if __name__ == "__main__":
    main()
