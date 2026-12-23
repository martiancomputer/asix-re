# SS8 late event comparison

Both candidates are offline experiments derived from SS7. No deployment was performed. Use `make check-ss-v8` to rebuild both and check the saved Ghidra listings. Set GHIDRA_HEADLESS and run `make decode-ss-v8` to refresh listings. See build/ss-v8/manifest.json for the exact hashes and patch ranges.

## Question

The SS7 samples already show a transition to state 5 before the late 2540 event. At issue is whether the 3404 operation at 48C9 affects the subsequent bit 9 transition. The first high-speed selection precedes this event by about 80 ticks. Neither image is a demonstrated fix for the initial failure.

## Control and intervention

Both retain the SS7 retry schedule, gate pulse and HS-specific bypasses. On the first entry to the bit 1 path in ticks 150 through 199 of phase M, collect the actual mask read at 3239, the live 3E50 at 48A3 and, only when the native branch reads it, the low six bits of 2534 at 48AF. Record whether execution reaches 10950 or 48C9. Snapshot 2414 low 16, 2534 low six and 241C bit zero before and after the 48C9 site. Reads in a snapshot are sequential. The early 3404 decisions and staged writes remain logged.

Observe executes the original operation. Skip can omit one write only for the direct path with 3E50 bit zero clear, first speed code 3, current class 2, and two matching reads of 000061F1. A changed read reverts to normal handling. The other path, event acknowledgment and subsequent invocations retain the R4 operations. Expect timing effects from instrumentation. Disabling a repeated write can still change hardware behavior, and successful enumeration is unverified.

The original SS7 pre-reset words and 0772 read-site bitmap are replaced with the late probe in the existing two trace pages. The reader is tools/read_ss_v8.py. S8 marks the control and X8 the intervention. The standard header and raw pages must be from the same attachment. A missing event is distinct from a before/after value of zero. Interpreting an intervention requires the skipped field and the matching journal records. Check for counter bit 9 in the before snapshot first. If already present the later write cannot explain its onset in that event. If both captures straddle the transition, compare timing across trials before assigning causality.

## Evidence and limits

The offline suite exercises actual controller instructions against modeled inputs. Tests include early and late boundaries, counter state already present, an injected effect during the write, an event masked off, a changed second read, the alternate path and second-event handling. The injected effect is a test of the recorder only. Full boot behavior, electrical receiver detection and LFPS require hardware evidence. No eFuse operation is added.
