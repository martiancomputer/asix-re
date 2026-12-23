# Boot-source evidence audit

The local vendor driver v4.1.0 defines `AX88179A_SW_REVERSION` as register
0xFC and `AX88179A_FLASH_MODE` as bit 0x80 in ax88179a_772d.h lines 119-120.
The version routine in ax88179a_772d.c lines 580-598 reads request 0x2A,
value 0xFC, index 1, one byte. The earlier recorded live result 0x84 has
the documented flash-mode bit set. A fresh result after snapshot deployment
is needed before applying that observation to the current diagnostic image.

The original, descriptor-only and snapshot images all have independently
valid payload CRC-16/XMODEM values. The snapshot hook at payload 0x74A4 is
12 00 F9 98, encoding an 80390 flat long call to 0xF998. The header declares
512 bytes followed by a 78,955-byte payload, which includes that address.
The stub occupies payload 0xF998..0xF9E0 inclusive (73 bytes).

These file facts prove image construction but do not prove the bootloader
copies that payload interval into executable memory. The AX88179A V1.00
datasheet names SPI firmware support but provides no bootloader address map
or complete loader algorithm. No local controller firmware source was found.

Ghidra's 80390 model maps SFR 0x93 as DPX. The snapshot saves/restores it and
uses four-byte MOV DPTR immediate encodings. These match the observed extended
encodings in R4 startup. They support the chosen decoding model, with the
exact silicon's stack width, mode control and complete address mapping still
unverified.

Version 1.0.7 and a modified initialized string are evidence of SPI image
consumption. They cannot by themselves distinguish execution of all SPI code
from a loader that uses parts of the image or a fallback path. A documented
flash-mode bit is a stronger discriminator for ROM-only fallback, while
instruction execution needs an independent runtime marker.
