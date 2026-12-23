# R4 SS3 timed recovery

Run `make check-ss-v3` to rebuild and run the instruction checks. The checked Ghidra disassembly is bound to the image hash. To refresh it, set GHIDRA_HEADLESS to analyzeHeadless and run `make decode-ss-v3` first. The image is an ASIX USB firmware container, not a whole-chip SPI dump.

The SS2 cold boot guard still requires two qualified samples before issuing any extra gate cycle. SS3 consumes that opportunity once. It clears 241C bit 0, timestamps the operation through B257 (selector 06), samples the low state and readiness, and returns to the original event dispatcher. A later foreground pass reasserts bit 0 when unsigned eight-bit elapsed ticks reach 50. The same mechanism samples counter and state at 40 and 100 ticks after reassertion. No delay loop or permanent configuration change is used by the controller. Twenty-three further diagnostic print sites provide code space. The speed hooks cover 10929, 109E2, C308 and the eligibility read.

The MAC reads on SS2 advanced 900 low-byte ticks in 900.45 ms and 976 two-byte ticks in 976.37 ms. This supports a nominal 1 ms tick. Actual hold time is quantized and subject to foreground latency, clock behavior during startup and bus overhead. Elapsed time is modulo 256 ticks. A stalled timer gets a 16,384-pass watchdog release. The watchdog requires the main loop to run. It cannot recover a hung CPU. No sensor verifies the analog link.

Read the raw 36-byte string descriptor 4 with `python3 -B tools/read_ss_v3.py --read` in an environment with PyUSB. The trace is binary. Byte addresses below are XRAM in hex.

| Address | Recorded field |
|---|---|
| 149F–14A2 | S3 signature |
| 14A3–14A4 | Pre-clear and low gate low bytes |
| 14A5–14A7 | Low state and 16-bit counter |
| 14A8–14AB | High gate low byte, state and 16-bit counter |
| 14AC–14B3 | Full 3E10 and 3E14 during hold, big endian |
| 14B4 | First nonzero low three speed bits seen by the hooks |
| 14B5 | Elapsed ticks checked before reassertion, zero indicates watchdog |
| 14B6–14B7 | Watchdog scratch until final counter sample |
| 14B8–14BA | Middle counter and state |
| 14BB–14BD | Middle tick, final state, final tick once complete |
| 14BE–14C0 | Timer origin, phase and image tag |

H means holding. M means reassertion sampled. N means middle sample saved. R means all snapshots complete. F means post-sampling watchdog. A, P, T, X, L and C retain SS2 meanings. Inspect actual gate bytes even when R appears. State output uses 2534 low six bits. Counter and state are sequential reads. History rows contain relative ticks, low 16 bits of 2414 and state. A zero speed code means no nonzero sample was latched. No marker proves physical SuperSpeed training or packet delivery. Confirm negotiated speed on the host.
