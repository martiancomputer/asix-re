# R4 executable layout and tracing status

The payload is 78,955 bytes, loaded for analysis at code address zero after
removing the 512-byte container header. The file contains a reset LJMP at
zero to 0x0E39. At 0x0E59 an observed four-byte LJMP encodes destination
0x000E87. Three-byte ACALL at 0x40B3 encodes destination 0x002531.
These encodings support the selected Ghidra 80390 flat model. Exact ASIX
core identity and all peripheral mappings remain unverified.

The reset sets SP to 0x50. This establishes an initial stack pointer, with
maximum stack consumption and interrupt nesting still unknown. Startup
interprets an initialization table starting at code offset 0x56 and writes
external-memory locations. No scratch allocation has been established.

The apparent gap 0xF998 through 0xFFFF has 1,640 FF bytes. File content and
absence of direct calls to its start do not establish executable mapping,
indirect references, or bootloader treatment.

Reset-rooted traversal found 1,341 function entry candidates and 36 direct
call references to 0x2531, including duplicate call addresses arising from
overlapping/thunk function bodies. Function ownership is provisional.
Run tools/summarize_paths.py against the instruction-reference export.

Before the reset-root function enters its main loop it calls 0x3E82,
0x4D8F, 0x7C23, 0x845C, 0x112E1 and 0x7451. At 0x74A1 the latter reads selector
0xBE through helper 0x2531. It also polls selector 0x25 directly in a loop
conditioned on XRAM 0x740 equaling 2. These register meanings are unknown.

Calls at 0x40B3 and 0x4143 occur in the reset-root function's repeated loop.
They are not the earliest uses of the helper. Their correspondence to USB
initialization events remains unknown.

0x112E1 initializes XRAM 0x1662 onward, including choosing defaults 0x6B/0x80
or 0x7B/0x81 for 0x1676/0x1677 based on the return of 0x11575. This is direct
evidence that both flag templates have firmware counterparts, with their
hardware effects unverified.

The single integration blocker is a verified trace storage/readout contract.
No RAM reservation and reachable USB read handler have yet been paired.
A byte-pattern search for CJNE A,#0x2A found no occurrence, so dispatcher
recovery must follow setup-packet data flow or jump tables.
