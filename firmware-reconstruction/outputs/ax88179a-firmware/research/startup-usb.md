# Startup selector and dispatch recovery

Evidence is exported in asix-usb-trace.txt and asix-usb-trace-expanded.txt.
The existing SpiClone project was reused without auto-analysis.

## Corrected function boundary

0x7451 invokes the read helper at 0x74A1 with R7=0xBE, clears bit 7 of the
returned byte, and passes the result in R5 to writer 0x203B at 0x74AA.
It subsequently calls 0x132D5, then tail-jumps from 0x74C1 to 0x203B with
R5=0x41 and R7=0x0E. These are register-selector operations with unknown
peripheral semantics.

The selector 0x25 polling loop belongs to shared writer 0x203B, not solely
to startup 0x7451. When XRAM 0x740 equals 2, it reads selector 0x25 until
bits 0-1 are zero or the R2:R3 counter reaches 0x01F4 (500 iterations).
It then writes R5 to SFR 0xB7 and R7 to SFR 0xB6. Both exit paths perform
the write. It restores PSW and the initial interrupt-enable state.
500 iterations is not a calibrated wall-clock delay.

0xF655 writes 2 to XRAM 0x740. 0xF7A7 returns that byte XOR 2.
0xA4B0 contains paths that clear it. These code facts do not identify
0x740 as a USB speed or attachment flag.

Reset calls 0x7451 before entering its repeated loop, but the USB attach
enable operation has not been identified. Pre-loop execution alone does
not prove pre-attachment execution.

## Dispatcher candidate

Payload 0xE15B starts MOV A,R7, then XRL A,#0x2A at 0xE15C,
JNZ at 0xE15E and AJMP to 0xF5D8 at 0xE160. Parallel comparisons against
0x2B, 0x2C, and 0x2D use the same destination. The earlier direct CJNE
search could not find this sequence.

This establishes a value-dispatch candidate. Its input must still be
traced back to bRequest, and 0xF5D8 must be examined before treating
this as an endpoint-zero vendor command handler.
