# AX88179A R4 reconstruction baseline

Run `make ARCHIVE="/path/to/asix-production-tool-v2.2.0.zip"`.
The build validates the vendor image's SHA-256, splits its header, payload,
and padding, and recomputes the payload CRC-16/XMODEM and header checksum.
It emits the binary only if the result matches the original byte for byte.

The 512-byte header precedes a 78,955-byte payload. Ghidra's 80390 flat-mode
decoder follows the reset path at payload offset 0x0E39, and the SuperSpeed
capability descriptor begins at payload offset 0x043B. The exact CPU variant
and ASIX peripheral register semantics remain unverified. The AX88179A V1.00
datasheet documents separate SuperSpeed analog supplies and signal pins, but
does not document firmware controls for the PHY.

This build preserves the original machine code. It does not compile a C
replacement or add a SuperSpeed fix. A source rebuild needs a validated
memory map, startup and interrupt ABI, and code or register behavior for the
unresolved controller initialization paths.
