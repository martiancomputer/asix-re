# Dispatch candidate dataflow

The existing SpiClone project was used to inspect 0xF5D8 and its helpers.
Full instruction output is in outputs/asix-ep0-candidates.txt.

## Verified

0xE160, 0xE168, 0xE170 and 0xE178 jump to 0xF5D8 after comparisons
against 0x2A through 0x2D respectively. The shared destination is a common
epilogue, not a dedicated implementation of any one of these values.

At 0xF5D8 the firmware reads XRAM 0x8A7. If zero it tests the two bytes
0xAAA/0xAAB and calls 0x22EB when both are zero, or 0x9326 otherwise.
When 0x8A7 is nonzero it calls 0x42F8 with R7=1 if both bytes are zero,
and R7=0 otherwise. It returns XRAM 0x8A7 in R7.
No USB completion or STALL semantics have yet been assigned to these calls.

0x12B0D reads XRAM 0xAAD into R7. 0x13413 reads that same byte and XORs
it with 0x26. 0x1327B reads 0xAAC and subtracts 2.
0xF7AF sets 0x8A7 to 1. These establish data dependencies, while the
connection to the USB setup-packet layout remains unverified.

## Unresolved integration

The producer of 0xAAA through 0xAAF must be traced to hardware receive
registers or a setup-packet copy before calling 0xAAD bRequest. The
direction and length fields, response buffer and completion controls
remain unknown. Treating these six contiguous bytes as free trace RAM
would conflict with their existing uses.

This analysis does not allocate diagnostic RAM or generate a patched image.
No firmware or device state changes were made.
