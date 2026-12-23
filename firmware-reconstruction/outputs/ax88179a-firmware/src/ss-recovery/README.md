# AX88179A event-driven startup and recovery prototype

This offline assembly extension is linked against the reconstructed R4 payload. Neither candidate has been installed on a chip. There are no flash, eFuse, or host register writes in the build or tests.

## Build and verify

Run `make check-ss-recovery` at the project root. This first rebuilds stock from text, then assembles the new code, verifies the permitted changes, generates the header and CRC, compares the instructions with saved Ghidra decodes, and runs the instruction tests. Re-run `bash tools/ghidra/check_recovery.sh "<hardware workspace>"` after modifying instructions to regenerate the independent listings with the existing Ghidra installation.

The files in build/ss-recovery are 79,872-byte containers. They are not 512 KiB raw SPI images. The two versions differ in the decision branch, visible descriptor label and checksums. Stock R4 silicon initialization, factory data, controller helpers, interrupts, network processing and other R4 recovery paths are retained. This is an initial implementation, not a complete independent firmware.

## Decision rules

- The boot initializer already copies USB interface descriptor 4 into XRAM 149D..14C0. Its last UTF-16LE character has low byte 14BF. The two builds initialize that byte to C. No new unproven RAM range is used.
- At payload 9136 the new initialization stub converts C to A and tail-calls 4534. The existing set operation at 9139 remains. Re-entering initialization does not rearm an already consumed token unless the descriptor itself is reinitialized.
- The speed setters 10938, 10940 and 10948 share a commit handler. It maintains the original XRAM 0772 assignment, marks an armed token L, and returns with the speed in A and DPTR at 0772. Other stock assignments to 0772 remain in place.
- The decision at 8D4D is reached only through the original event and package guards. A token must be armed, 0772 must be zero, the low 16 bits of 2414 must be 0100, the low byte of 2534 must be 01, and the low byte of 1800 must be zero. Otherwise firmware resumes the stock event handler at 8D81. A nonzero speed including USB 2 prevents a retry. Sampling is sequential. The rule is intentionally conservative and might never match on this silicon.
- On eligibility the observation build saves O and returns. The once build stores R before calling the native clear and set helpers. It uses no injected delay or polling loop. This immediate reassertion differs from a 50 ms host pulse. R means a decision was consumed, not that the pulse succeeded. There is at most one added retry per initialized token in sequential execution. Existing R4 operations outside the replaced branch are independent.
- Readout uses a standard GET_DESCRIPTOR for string 4, language 0409. The decoder at tools/read_ss_recovery.py rejects unrelated strings. No additional vendor request is installed.

## Verification limits

The two versions use 8 fixed intervals with 145 bytes total, including padding. The original retry branch using XRAM 1670 is replaced, and three optional verbose debug paths are bypassed at 343A, 414D and 8DAD. No code is added to F998..FFFF. Entry boundaries and all known direct and recovered switch edges are checked. Calls use stock register helpers. The new logic contains no backward wait loop or direct interrupt mask changes.

The emulator substitutes memory-backed register I/O. It does not prove bus timing, clock or power readiness, interrupt races, actual speed-transition ordering, physical stack margins, descriptor lifetime, or successful enumeration. Firmware that overwrites descriptor 4 can affect the token. The speed check and gate operation are not atomic. A hardware validation sequence should first establish whether the observation marker ever reaches O. Do not infer a failure cause or deploy a pulse candidate from checksum or emulator results alone.
