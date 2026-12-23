# Interface buffer linkage

The existing SpiClone project was used to inspect the string handler and
startup hook boundaries. Output is in asix-string-dataflow.txt.

At 0xAF30..0xAF35 the descriptor-selection path loads R3=1, R2=0x14,
R1=0x9D after comparing the string index against 4 at 0xAF15.
This is consistent with the initialization-table allocation at XRAM
0x149D and the live index-4 marker read. The generic-pointer helper
still needs verification before a runtime trace is stored there.

The main loop at 0x4088..0x408E loads R3=0x81, R2=0x14, R1=0x9D
before another helper call. The different tag prevents treating these
as the same memory space without decoding the generic-pointer helper.

At 0x74A4 the exact original sequence EF 54 7F FD moves R7 to A,
clears bit 7 and moves A to R5. It is four bytes, the same size as a
flat-mode long call. A hook can replay that sequence, but safe code
placement, added stack use and memory-readout lifetime remain open.

patches/startup_snapshot.asm preserves the known replay sequence and
documents unresolved implementation points. It is an unlinked design,
not a deployable instrumented image.
