# SS9 offline event reconciliation

This is an unflashed derivative of R4. It has no measured link outcome. The CPU tests use synthetic controller events and existing local captures. The flashless internal ROM has not been verified identical to R4.

## Change boundaries

- The normal startup path suppresses the unconditional zero store at 9143. The alternate path through 9166 stays intact. Calls at 2D1C, 2D23, 2D34, 2D72 and 2DAC no longer discard status for the three event banks. The original masked interrupt dispatcher processes it. The separate endpoint clear at 2D40 stays intact. These shared initialization helpers can also execute during reinitialization.
- C333 checks the outgoing address. Nonzero assignments use the original writer. A zero assignment reads 1800 again, skips the store if the upper byte is already zero, and otherwise uses the refreshed lower 24 bits. The final read and necessary store are still separate operations. A concurrent change during that shorter interval remains possible.
- Main-loop hooks at 3F71, 3F84 and 3F8B implement a four-pass software budget. Startup and relevant signaled batches arm it. Polled batches cannot rearm themselves. The final interface string character at XRAM 14BF counts down from 4 to 0. This character can change during enumeration. The budget counts passes, with no millisecond guarantee.
- Reconciliation requires D4 set, AE clear, 2534 low six bits equal to 0D and two matching 1800 codes of 4 or 5. A mismatch in 0772, selector 02 or 3E50 low bits invokes the R4 8F20, 10938 and 108AD helpers. The normal speed handler still operates independently. The fallback routine does not manufacture a speed or pulse the PHY.
- Reused conditional diagnostic print sites retain bypass jumps. This sacrifices some debug messages. No code is placed in erased padding. No new vector, flash writer or eFuse operation was added.

## Offline reproduction

From the existing hardware research workspace, set FW to the modular firmware checkout. The emulator uses the pre-existing private factory data and the saved event matrix and captures. Run the following commands with Python assertions enabled.

    python3 -B "$FW/tools/build_ss_v9.py"
    bash work/ss-v9/decode.sh "$FW/build/ss-v9"
    python3 -B work/ss-v9/test.py "$FW/build/ss-v9" matrix startup refresh controls stress archive

Supply the private R4 listing and container bytes, instruction and control-flow tables, and local capture fixtures. Set JAVA_HOME and put analyzeHeadless on PATH or set GHIDRA_HEADLESS to its location.

## Validation limits

97 event cases recovered, 82 at the original checkpoint and 15 after one additional main-loop pass. The model assumes write-one-to-clear status and injects the SS result. 18 startup cases, 20 status refresh cases and four secondary-event cases passed. Eight capture-derived USB 2 windows stayed at class 2. Sample timing is not cycle calibrated. The four-pass expiration test deliberately leaves an unsignaled update on the fifth pass unrecovered. Existing pending events could be stale on real silicon. No analog lock, receiver termination, bootability or physical throughput has been established.
