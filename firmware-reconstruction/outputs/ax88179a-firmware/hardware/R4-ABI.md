# R4 internal interfaces

## Reset and memory

Payload offsets and addresses are hexadecimal. At 00000 the three bytes 02 0E 39 are modeled as the initial 16-bit LJMP to 0E39. Using flat mode at address zero would decode a bogus out-of-image target and consume the first vector. At 0E39..0E45 the writes to SFR EB are AA then 55, followed by 9D=02, 92=01 and 8E=01. SP is set to 50 at 0E56. The long jump at 0E59 is four bytes targeting 0E87. Flat ACALL and AJMP instructions have three bytes. A 24-bit DPTR uses DPX 93, DPH 83 and DPL 82. This model fits the code. The physical core and mode control are not independently identified.

The initializer starts at CODE 0056 and ends at 0826 with zero. All 133 records here have XRAM class 40. Low five bits specify the short length. With bit 5 set, append a second length byte below the five high bits. A big-endian destination follows. The records supply 1,590 unique bytes, with highest written address 16FF. Gaps are not proven free. Firmware later writes additional addresses. The 0800, 1000 and 1400 ranges are not separate physical memories merely because they have different uses.

The init exit 0E5D goes to 3E9E. Its calls include 3E82, 4D8F, 7C23, 845C, 112E1 and 7451. At 3EF5, 854F calls C347, then 8552 applies the conditional 09DC update. A path through 3F20 and C342 calls 9074. The main loop calls 31AF at 3F8B. Six [candidate interrupts](interrupts.csv) have matching return instructions. Their physical causes and nested stack requirements remain open.

## Bus and bank boundaries

- Direct RAM 25..28 holds a staged word, high byte first. Byte 29 carries the transfer setting. 2E06 stages a word from R4..R7 and writes 02 to 29. 0BA8 stores R4..R7 to XRAM in big-endian order. 0B90 reverses that transfer. 0B9C loads R0..R3.
- 7B3C reads the controller, 2C9C writes it. R4:R5 selects the address and R7 selects internal bank 00 or 40. Request 81 maps the low bit of wIndex to that selection. 31AA forces bank 00. The transport uses SFRs A2, A4, A5, A7, AE and AF and stages data at XRAM C3F for reads and DFF for writes. Direct SFR AF and bit address AF are distinct. Bit AF controls interrupt enable. The transport saves PSW and restores interrupt state.
- The selector bus at 2531 uses R7 to select SFR B6, returning B7 through R7. The writer at 203B accepts R5 data and R7 selector. With XRAM 740 equal to 2 it polls selector 25, bounded by 500 iterations. The alternate selector bus uses D90F and 545E with E4/E5.
- The host's MAC request 01 reaches 7EDF then 2531 on a read path and E1E5 then 203B on a write path. This links the primary selector mechanism to MAC access for those cases. It does not turn every selector into a PHY register. Direct SFR B7 and MAC selector B7 also differ.

## USB and SuperSpeed

9074 calls 4E1C, 4541, 8FFD and 90E6. The checks in 3556 test 3E10 bits 10 and 16 and 3E14 bit 0, some conditionally. 8FFD pulses 3E98. 9103 gates the 40-pin path on XRAM D4, 91C1/9203 use 260C, and 10A52/10AB3 use 2610. At 9136 and 9139 the path stages mask 1 then ORs 241C. 8D4D and 4668 contain later retry decisions. The 2414 field observed in prior trials counts up to eight and returns to 0100 at fallback. Known firmware setters OR 07000000, preserving bit 8. Observed low bits of 2534 are 1 in settled fallback, 5 and 6 in retries, and D in working SuperSpeed captures. These are empirical signatures.

The speed switches at 33B7 and 10900 read the low three bits of 1800. Input 1 selects speed class 3, input 3 class 2 and inputs 4 or 5 class 1. Zero is the default class. In R4, class 1 follows a path that sets 3E50 bits 0 and 1. That difference need not have caused the initial speed choice. Class is stored at XRAM 772.

## EP0

The event path through 3545 calls 1098E. A test of controller 1100 bit 17 guards the call to 6FBB at 1099D. The routine checks a condition involving 1108, then reads 1300 twice at 6FED. Four bytes per read enter XRAM 089E and 08A2 via D66A and 0BA8. With the two 32-bit words interpreted in USB little-endian order, replay verifies the following derived bytes.

| XRAM | Value |
|---|---|
| 089D | raw bmRequestType |
| 153C, 153D, 153E | direction, type and recipient masks 80, 60 and 1F |
| 153F | bRequest |
| 1540..1541 | wValue, high byte first |
| 1542..1543 | wIndex, high byte first |
| 1544..1545 | wLength, high byte first |

7215 tests the request type. Standard requests reach CBD3 and class requests BAC8. Vendor requests enter 7266, subject to additional gates including XRAM 1496 and 17. The path via 7353 reaches 10843. Direction selects 10000 for IN and DE07 for OUT. Their tables are at 1003B and DE73. See [the directional request table](../research/r4/requests.csv). The nested comparison E15C is not the top-level version dispatcher.

The IN routine clamps the requested length to 0200. For 2A, 104EE dispatches, code 1000..1002 supplies 01 00 07 for selectors FD..FF, and FC returns 84 through 133DB. The ordinary response pointer is 01:08A8, stored in XRAM 9..B by 1082A and BAB4. The 0C request has a special pointer. B291 stages the selected length at E..F, clears C..D, and reloads the requested length. B4B1 stores the requested length at 10..11. The path through B5AD calls 2FDF. B5C3 and B5D6 read 1084 and 1080 and B628 writes 1080. B655 chooses a status path using 2540 bit 16 or 341C bit 5. The physical meaning of each completion and error bit is not established.

The 81 IN path at 1059F serializes low byte first. The corresponding OUT path at F41E processes four bytes at 08A8 and stages a word for 2C9C. The replay tests exercise both with a modeled bus. No physical side effect is simulated. Request 21 at 10483 uses 8272. A runtime reply that does not have a valid SPI header cannot substitute for an external dump.

## Ethernet

The host vendor driver and firmware agree on MAC access for multiple register selections. Candidate correspondences include BM interrupt mask 41, RX DMA 43, TX DMA 46, path B7 and bulk output B9. Sites 2482..249C, 13148 and 10E08..10E30 show related writes. Use [bus-sites.csv](bus-sites.csv) and [host-literals.csv](host-literals.csv) as indices. A literal adjacent to a helper is weaker evidence than complete path replay.

The configuration 1 host driver uses little-endian 64-bit TX headers. Bits 0..20 hold length, 21..27 carry a seven-bit sum of length bytes, 28..31 carry flags, 32..46 hold MSS in the ordinary path and 48..63 encode VLAN data. Packet boundaries align to eight bytes. OUT endpoints are 03 and optionally 05. RX uses an eight-byte trailer with packet count in bits 0..12, header offset in bits 13..31 and throughput in bits 32..63. Per-packet header bit 11 is RxOk, bits 16..30 encode length and bit 31 signals drop. Host-side IP alignment can add two bytes. Sources are ax88179a_772d.h and ax88179a_772d.c in the local driver v4.1.0, especially functions ax88179a_hw_init, ax88179a_rx_fixup and ax88179a_tx_fixup. This layout describes the vendor USB format, not necessarily the on-chip DMA descriptor.

Configuration 2 is CDC-NCM and configuration 3 CDC-ECM. In the attached HS NCM session interface 0 carried interrupt endpoint 81. Data interface 1 alternate 1 carried IN 82 and OUT 03, with 512-byte packets. The SuperSpeed template uses 1024-byte bulk packets. Observed NCM parameters were NTB16, 32768 incoming maximum, 65536 outgoing maximum, divisor and alignment 8, payload remainder 6 and maximum 56 outgoing datagrams. Linux used 16384/16385 byte receive/transmit limits. Driver choices and advertised maxima must be kept separate. The older packet-loss tests were flashless. Ethernet performance on the restored R4 image has not yet been measured.
