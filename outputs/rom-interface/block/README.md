# R4 interrupt notification path

The three recovered calls to D44C construct link notifications in XRAM 0742. The caller supplies a generic XRAM pointer and a byte count. D44C saves interrupt state, divides the byte count by four and sets SFR A3. Each iteration packs a little-endian source word into 0898..089B in reverse byte order. AE and AF point to 0898. D50A issues SFR A5 command 81. R4 polls A4 for completion and takes an error path on timeout. The two call sites of D2D2 are 1112A and 11176.

| Site | Bytes | Meaning |
| --- | --- | --- |
| D360 | 16 | CDC speed change, A1 2A, two little-endian rates |
| D3B0 | 8 | CDC network connection, A1 00, link in wValue |
| D42B | 8 | Vendor status, link in bit zero of byte two |

All six configuration/speed descriptor sets have a single interrupt IN endpoint, address 81 with 16-byte maximum packets. The vendor driver receives interrupt data on endpoint 1 and tests link bit zero in byte two. The endpoint destination follows from the protocol and descriptors. No physical FIFO address was verified. The controller opcode, USB endpoint address and vendor control request happen to share the number 81.

The earlier isolated model recorded a computed address of zero from unchanged A6/A7. Realistic emulated configuration leaves those registers at 0440. No instruction in the path programs them. Varying them leaves the generated words unchanged in the CPU model. The model emulates completion, not hardware routing. No recovered caller transfers a host image into CODE.

Run `python3 -B work/rom-interface/notify_path.py "$FW"` from the lab workspace with the private firmware checkout and local fixtures. The synthetic test covers both R4 and SS9, HS and SS input codes and all three configurations. The emulator never accesses USB. The 559 instruction entries include five resolved by the prior clean import of R4. See the [Linux CDC definitions](https://github.com/torvalds/linux/blob/master/include/uapi/linux/usb/cdc.h) and the local ASIX driver v4.1.0 ax_main.h and ax_main.c.
