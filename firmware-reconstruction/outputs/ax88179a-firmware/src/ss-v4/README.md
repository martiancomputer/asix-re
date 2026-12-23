# SS4 timed transition recorder

The SS3 nonblocking 50-tick hold and R4 packet paths remain in place. Build and replay with `make check-ss-v4`. The Ghidra listing is tied to the image hash. To regenerate it use `make decode-ss-v4` with GHIDRA_HEADLESS set to analyzeHeadless. The USB firmware container is not a complete SPI dump.

After reassertion the foreground scheduler logs the first pass in each observed millisecond from 40 through 125. It never backfills missed ticks. Registers are read in sequence, not atomically. The raw 06 selector was previously measured at approximately one tick per millisecond. A long foreground stall can introduce timing gaps or modulo-256 ambiguity. Firmware cannot observe signals directly on the USB wires.

## Code and storage

* The 1079 formatted serial print function returns zero. SS4 reuses its retired code at 1079–128E and 1369–13B5. Its old inline table at 128F is no longer called. Removing print work and adding register reads can affect timing.
* R4 initializes XRAM 121E–13AD to zero. C8E8 calls D5CD to place four words per type D record at 121E, and A676 consumes this array. The two previously recovered records occupy the first eight words. SS4 allows arming only if 1162 is at most 12, leaving space even for a four-word item at index 12. Only this board's configuration was considered. No fuse or flash configuration changes are made by the recorder.
* The standard 36-byte interface descriptor contains a signature, the SS3 gate and readiness checks, the first observed speed code and the trace status. Once the window finishes, two fixed string-4 requests with lengths 01A0 and 01AE select 160 bytes at 1260 and 174 bytes at 1300. The table length guard is rechecked. Other requests retain normal string handling. The fixed pages are experimental and require live verification.
* Read with `python3 -B tools/read_ss_v4.py --read` in an environment with PyUSB. The capture program reads the header first and saves both raw pages before decoding.

## Reading the results

A samples row contains elapsed ticks, the low ten bits of 2414, the low six bits of 2534, bit zero of 241C and flags. Flag bits 0–2 record a change from the previous full 32-bit read of 3E00, 3E08 and 3E50 respectively. Bit 3 indicates that 3E10 differs from its hold-time value. Bit 4 indicates a zero 3E10 read. Bit 5 indicates that the sequential reads crossed a tick. The raw metadata additionally stores gate and slot validity in bits 6 and 7. Unobserved slots carry no evidence. Initial and final register words survive, intermediate values have change flags only.

Events time the first nonzero 1800 code, first nonzero class assignment, 33D3 and 3412, and entry and exit around 8D81 cleanup. Time is relative to reassertion. The six bracket rows hold tick, low 16 bits of 2414, state and gate. Compare snapshots around 3E50 bit clearing, C2DD, 2313 and the 2414 mask write. A difference bounds the transition to an interval, including any autonomous hardware changes. Time alone does not prove causality. The offline injection at 2313 tests the recorder and is not a hardware finding.
