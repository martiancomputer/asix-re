# SS5 high-speed fallback isolation

SS5 tests the High Speed path that SS4 reached at tick 92. Only on that branch, the displaced R4 call at 342F that submits the 2414 word OR 07000000 is omitted. The two readings around that site are retained. Full Speed still calls the original helper. SS5 leaves the existing 50-tick gate hold, single retry, timer watchdog and USB 2 fallback in place. R4 serial debug printing remains disabled as in SS4.

Build with `make check-ss-v5`. Use `make decode-ss-v5` with GHIDRA_HEADLESS set to analyzeHeadless to regenerate the independent listing. The offline tests include paired runs against the SS4 payload and synthetic gate drops. The ASIX container is not a raw SPI dump.

## What the trace means

The 2CB1 hook sees values staged by the 2C9C register writer before submission. It records up to eight bank-zero 241C values during phases A, P, H and M. Each record contains the phase, raw selector 06 tick and 32-bit value. The overflow flag warns if more writes arrived. The hook runs within the original critical section and restores the outgoing value and destination. An entry proves staging only. A gate readback is needed to confirm the resulting state. No matching write excludes only this instrumented firmware path during the observed interval. Internal controller actions, other transports, failed reads and the effects of timing remain possible.

SS5 records the first nonzero class value, adds low-byte 3E30 samples around the clear and set operations, and saves the initial and last full 3E30 words. Extra snapshots cover 3412 entry, return from 3421, the 3435 call into 12F04 and the 8F2C path around 8FB4. To locate a drop, compare gate, count and state on each side with the write records. An indirect effect cannot be established by ordering alone.

## Fixed diagnostic pages

Use the read-only reader `tools/read_ss_v5.py --read` with PyUSB. It reads string 4 with the same fixed extended lengths as SS4 once phase R is reached. The guarded type-D table allocation is unchanged. The 160-byte page contains 41 flag bytes at offsets 74 through 114, the first and last 3E30 words at 115 and 119, the first class at 123, six extra gate snapshots at 124, four low bytes at 154, the skip flag at 158 and overflow at 159. The 174-byte page contains 41 counter/state pairs at offset 2, individual sample timestamps at 84, the write record byte count at 125 and up to 48 bytes of records from 126.

Periodic samples use the first foreground pass in each four-tick bin from 40 through 200 inclusive. The final bin covers tick 200 alone. Missing bins are reported by their lower bound. The stored timestamp is the actual start tick of the sequential reads. Flags 0, 1, 2 and 5 indicate changes to 3E00, 3E08, 3E50 and 3E30. Bits 3 and 4 indicate a differing and a zero reference respectively. Bits 6 and 7 carry gate and validity. Timing can shift under instrumentation and the timer wraps at 256. The initial gate write can precede the recovery origin by an ambiguous interval. Raw ticks and phase are retained.
