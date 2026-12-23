# R4 inline dispatch table

The checked parser is tools/parse_dispatch.py. It verifies helper bytes at
0xBD2 and the table input load/call at 0xDE6B before parsing entries.
The helper pops the return address into its 24-bit code pointer and scans
triples containing a big-endian 16-bit destination and an 8-bit key. A
zero destination terminates the table and precedes a default destination.
The input key is kept in R0 and compared with table byte 2 using XRL.

The table starts at 0xDE73. Relevant entries are key 0x2A at 0xDEB5 with
destination 0xF1E6, key 0x31 at 0xDEB8 with destination 0xF214, and key
0x9F at 0xDED3 with destination 0xF51F. Keys 0x2B, 0x2C, 0x2D are absent.
The default at 0xDEDF is 0xF5D5. The source of the dispatch key is
MOV DPTR,#0x153F; MOVX A,@DPTR at 0xDE6B.

This separates the top-level 0x2A handling from the nested comparison at
0xE15C. Those comparison values alone cannot identify bRequest.

## Setup preprocessing evidence

At 0x7094 DPTR is loaded with 0x1544, R6 is stored, and a helper stores
the subsequent byte. At 0x709E R6 is masked with 0x80 and stored at
0x153C. At 0x70A6 it is masked with 0x1F and stored at 0x153E. The
helper at 0x742B stores A, reads XRAM 0x89D, and returns. Its returned
byte is masked with 0x60 and stored at 0x153D. These are the standard
bmRequestType direction/type/recipient masks, but the producer of the
input bytes must be traced to hardware before assigning the complete
setup layout as verified.

At 0xDE07, XRAM 0x8A7 is cleared and 0xAA8/0xAA9 are initialized to
zero via helper 0xB2A3. That helper reads 0x1544 into R7, 0x1545 into
A. Helper 0x130C9 swaps A/R7 and stores both at 0xAAA/0xAAB. Those
bytes therefore copy 0x1544/0x1545, with the high-address byte last.

0xF1E6 requires the 16-bit value at 0xAA8/0xAA9 to equal 1 or jumps
to default 0xF5D5. It calls 0xF60F, which reads 0x1540 and 0x1541
leaving the latter in A, then transfers A to R7. The handler tests
R7 against 0xFF. The 0xFF case calls 0xF7E0 with DPTR=0x8A8 and
joins 0xF5D8. The other case calls 0xF698 then 0x545E and joins
0xF5D8. Direction checks and the peripheral producer are still open.

## Corrected read/write distinction and IN table

The table at 0xDE73 dispatches the write-side 0x2A path to 0xF1E6.
This path obtains the data byte from XRAM 0x8A8 through helper 0xF698,
then calls writer 0x545E. The latter masks interrupts, writes R5 to
SFR 0xE5 and R7 to SFR 0xE4, and restores PSW and EA. The special
register 0xFF case stores data bit 0 in XRAM 0xAC. It cannot serve
as the version-read handler.

A second switch loads XRAM 0x153F at 0x10033 and calls 0xBD2 at
0x10038. Table 0x1003B uses the same triple format, with the code-bank
high byte 0x01 preserved by the helper. The parser accepts
--table 0x1003b and validates the second call-site bytes.

Relevant IN entries are 0x2A -> 0x104EE, 0x21 -> 0x10483,
0x31 -> 0x10565 and 0x40 -> 0x1057F. The default is 0x107E8.
Before this switch, setup bytes 0x1544/0x1545 are clamped to 0x0200
and stored at 0xAAB/0xAAC.

## Exact IN 0x2A version path

- 0x104EE loads 0xAAB and 0xAAC and jumps to 0x1070B if both are zero.
- 0x104FC calls 0xF60F, which reads 0x1540 then 0x1541 into A.
- 0x104FF loads DPTR=0xAAA and stores A, then compares the byte with 0xFB.
- After the 0xFB special case, helper 0x12D05 reloads 0xAAA into R7.
- Comparisons against 0xFC, 0xFD, 0xFE and 0xFF select special handling.
- 0xFD selects CODE 0x1000, 0xFE selects CODE 0x1001, and 0xFF selects
  CODE 0x1002. CLR A followed by MOVC A,@A+DPTR reads the version byte.
- At 0x10552 MOVC reads the byte. At 0x10553 DPTR is set to XRAM 0x8A8,
  and MOVX at 0x10557 stores the returned byte.
- The remaining register values call 0xD90F, then helper 0x12AA6 and
  continue to a shared response path. Those peripheral semantics are unknown.

Payload bytes 0x1000..0x1002 are 01 00 07 in R4. Their use by the
0xFD/FE/FF branches matches the independently observed USB vendor-IN
version-register read behavior. This links dispatch key 0x2A and the
preprocessed setup fields to a known device request rather than relying
only on the numeric comparison.

All offsets refer to the payload extracted from the verified R4 image.
No device commands were issued by this analysis.
