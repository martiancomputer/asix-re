# SS6 high-speed fallback experiment

SS6 isolates one new behavior relative to SS5. The High Speed fallback call at 3435 takes a dedicated copy of the 12F04 and 8F2C zero-argument path. It retains the 08A7 and 08A8 assignments, stages the mask, bypasses the OR of bit 1 into 3E30 normally issued at 8FB4, and rejoins at 8FB7. Other callers of the shared function still issue their original writes. The SS5 High Speed 2414 mask skip, 50-tick recovery and Ethernet implementation remain. Instrumentation can affect timing.

Build and validate with `make check-ss-v6`. Use `make decode-ss-v6` with GHIDRA_HEADLESS for fresh disassembly. The binary is an ASIX container. Replaying a simulated change to bit 9 validates the recorder only. Real link behavior must be measured after a power cycle.

## Reading the trace

The read-only reader is `tools/read_ss_v6.py --read` with PyUSB. The guarded XRAM range and fixed pages are inherited from SS5. Journal entries are bank-zero staged words at 2CB1 before the transport submits them. The 12 shared records preserve order, raw selector time and a 32-bit value. Gate records include the controller phase. Counter records use tag 14. For register 3E30, eleven calls are tagged with their original instruction sites. Untagged writes are still recorded. Check the overflow bit before interpreting the absence of a write.

The first sampled 2414 bit 9 records the full counter word, associated bin, number of preceding logged writes, and 3E30 read later in the same sampling pass. Check the preceding writes, the sample chronology, 241C and 2534, and the paired 3E10 reference. Temporal proximity alone cannot establish the cause. The low ten bits are retained on other counter samples. Missing bins and short pulses between samples remain possible.

The nominal timer window runs to tick 240. Bins start every 8 ticks from 40 to 151, every 4 ticks from 152 to 207, and every 8 ticks from 208 to 239. The first pass in each bin saves its actual tick. A decrease in elapsed time freezes the trace to avoid overwriting data if the final deadline is missed. Time is modulo 256. Entries before release can alias later times, so use the recorded order and raw ticks as well.

The 160-byte metadata page retains 32 flag positions at offsets 74–105. Offsets 106–114 contain the one-based first bit 9 bin, counter and 3E30 words. Byte 158 carries the HS mask skip in bit 0 and the HS bit-1 bypass in bit 1. Byte 159 flags write overflow. The 174-byte sample page holds pairs at 2–65, times at 66–97, the journal byte length at 98 and records at 99–170. Offsets 171–173 contain the journal byte length at the first bit 9 sample, a pending flag and the last elapsed reading.
