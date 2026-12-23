# Existing writable descriptor as a diagnostic channel

## Verified image record

R4 payload offset 0x13B begins `60 24 14 9D 24 03`. The reset initialization
interpreter at 0xE39 processes this as an extended-length XRAM record. The
length is 0x24 (36 bytes), destination 0x149D, and initial descriptor bytes
are 0x24,0x03. Payload offsets 0x141..0x162 supply 34 UTF-16LE character
bytes for `Network_Interface`. The destination extent is XRAM
0x149D..0x14C0 inclusive. The next table record begins at payload 0x163.

This buffer is existing initialized data. Its characters offer a readout
channel without reserving unknown scratch RAM. Runtime modification must
still prove the GET_DESCRIPTOR handler uses this RAM rather than a copied
or regenerated buffer. The descriptor length/type bytes must remain intact.

## Live USB verification

The read-only standard request bmRequestType=0x80, bRequest=6,
wValue=0x0300, wIndex=0, wLength=255 returned four bytes `04 03 09 04`.
The same request with wValue=0x0304 and wIndex=0x0409 returned 36 bytes:

```
24034e006500740077006f0072006b005f0049006e007400650072006600610063006500
```

This exactly matches the initialized interface-string record. The live
instrument was Python ctypes USBDEVFS_CONTROL with all requests IN.
No firmware or device state writes occurred. `tools/read_interface_trace.py`
implements the same requests with identity and descriptor validation.

## Other RAM candidates

The reset table also initializes XRAM 0x1193..0x11E2 to 80 zero bytes and
0x121E..0x13AD to 400 zero bytes. These are existing allocations and cannot
be assumed free. Raw DPTR searches found no direct 24-bit immediate use of
0x149D or sampled character addresses, which is consistent with indirect
access but cannot establish absence of writers.

## Controlled next experiment

The parent build tool constructs a descriptor-only canary replacing the
17 characters with `Trace_Interface01`, preserving length, string index,
MAC, serial, and product/manufacturer descriptors. After explicit flash
authorization, standard GET_DESCRIPTOR index 4 must return the marker.
Failure to read it requires recovery or inspection of the descriptor
source. Success verifies modified image data reach EP0; it does not yet
verify a runtime RAM write or startup trace hook.

Recovery should restore the unchanged vendor R4 image using the previously
demonstrated ROM-mode programming procedure, then verify the full SPI
readback and the original interface string. The USB recovery request must
remain reachable under the experimental image; direct SPI programming is
the fallback if USB recovery fails, requiring physical access and compatible
hardware. A preserved backup alone cannot prove that fallback available.
