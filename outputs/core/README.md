# AX88179A CPU reconstruction and validation

All experiments here run offline. The interpreter executes the firmware payload directly. It has no device transport. Saved register values, a private local factory capture and synthetic event inputs supply the peripheral model. It neither reads the attached adapter nor writes firmware. The internal ROM was not extracted.

## CPU identification

All three images share a byte-identical first 32 bytes of reset code after a three-byte jump. The clock and memory-control writes are EB=AA, EB=55, 9D=02, 92=01, 8E=01. The model switches to extended addressing when 9D bit 1 is set, as in an 80390-compatible contiguous mode. 9D is the strongest candidate for the switch. These writes occur together, so the actual silicon trigger has not been independently isolated. A flat decode from PC zero would consume the first byte of the first interrupt vector and jump beyond the payload. The mixed-mode decode reaches valid initializer tables on all three versions.

The [DS80C390 architecture reference](https://www.analog.com/media/en/technical-documentation/user-guides/highspeed-microcontroller-users-guide-ds80c390-supplement.pdf#page=31) documents ACON at 9D, extended DPTR, and three-byte return addresses. See also [the timed access register](https://www.analog.com/media/en/technical-documentation/user-guides/highspeed-microcontroller-users-guide-ds80c390-supplement.pdf#page=60). The reference TA is C7, while ASIX firmware uses EB before writing 9D. Treat the instruction encoding as compatible, without inferring a Dallas part or copying the Dallas peripheral register map. Three-byte address fields do not prove the number of physical address lines.

The interpreter separates internal indirect RAM from byte-addressed SFRs, bit memory, XRAM and code. It implements register banks, accumulator parity, arithmetic flags, MOVC, MOVX and real byte-stack calls. SP starts at 50 after reset setup. Direct byte AF and bit AF (A8.7) are independent. ACALL/AJMP use 19 target bits within a code page in extended mode. The native dispatch routines BD2 and BFA actually pop DPX, DPH, DPL and execute MOVC and JMP. Tests reach all 231 recovered dispatch destinations, including defaults. No precomputed switch dispatch is used for execution.

## Bus model

| Path | How the interpreter services R4 instructions |
|---|---|
| MAC 2531 / 203B | B6 selector and B7 byte, including independent EA and PSW handling. The synthetic clock uses 06/07. |
| Alternate selector 545E | E4 selector with E5 data. This selector mechanism is separate from controller bank 1. |
| Controller 7B3C / 2C9C | A6:A7 is a word index shifted left two for the byte address. AE:AF selects XRAM C3F or DFF. A4 is busy, A5 supplies direction 2/1 and bank mask 40. A2 transfer settings are not timed. |
| PBUS 18BB / 7388 and 6469 / 94F4 | F1 address FIFO, F2 transmit FIFO, F3 byte mask, F4 command/completion, F5 receive FIFO. Model returns complete words and immediate success. R4 executes its own byte reordering. |
| Factory record path | 1C08 selects the modeled record, 1C30–1C3C and 1C2C return captured data in RAM only. R4 executes the record copy. Identity fields are omitted from exports. |
| Interrupt and setup | Event values supplied to controller status words. Vector 03 runs the original ISR and defers work to 3F8B. Two modeled reads at 1300 deliver an eight-byte setup packet. EP0 completion and host transfers are not physically simulated. |
| D50A | A5=81 is logged as an opaque completion. No data-transfer semantics are claimed. |

## What was tested

* cpu-tests.txt gives instruction-site checks, exhaustive ADD, ADDC, SUBB checks, native switch execution, and comparison with the 133 archived initializer records. The one-step checks verify length and allowed successors for synthetic operands. They do not establish full semantics for every opcode or physical instruction timing.
* profiles.csv and startup.csv cover reset to the foreground loop at 3F84. All three builds exercise original ROM-independent instructions, including timer and bus helper bodies. They match all 29 archived controller write addresses from D36–38 before the first speed read. The supplied tick is one per 100 interpreted instructions, solely to test control flow. The 'timer' field is a synthetic count. The stock marker 'e' is the last character of the original string.
* vectors.csv forces each vector separately, even when the individual source is masked. This establishes return behavior for those paths, not automatic routing, interrupt priority or a worst-case nested stack bound.
* speed.csv uses the hardware speed code as an input. It shows the mapping to XRAM 0772 and MAC selector 02. This is not a physical link negotiation test.
* ep0.csv executes SET_CONFIGURATION 2 and SET_INTERFACE 1,0,1 on data interface 1. The first activation transitions XRAM 0740 from 0 to 2 through 217E. The subsequent activation skips 217E. This is consistent with the saved LED observation but does not identify an LED pin write.
* readback.csv separates two independent gates on vendor IN 81. The modeled R4 startup sets 0017=48 through 12EF3. The standard configuration-2 path hits the policy at 727A and does not reach 1059F in this model. For isolated handler tests only, 0017 is varied in emulator RAM. With ED=1, 105AE–105BA stages four zeros through C992 without any requested controller read. 2242 calls 130EE to clear ED on alt 1. After that, and after alt 0, 105D4 reads the requested word. These are four staged bytes, not measurements from the executing mask ROM.
* wake.csv sets one additional bit in modeled 1675 to exercise the native alternate path. The frozen clock is a counterfactual. stress-tests.txt distinguishes an accelerated watchdog test from a complete iteration run. The separate P500 binary timer harness already executed the full budget. A clock restored at A324 is an assumption, not an observation.

## Limitations and reproduction

No analog receiver, LFPS, PLL, VBUS, oscillator, real clock-domain crossing, DMA, bus latency, full EP0 handshake or automatic interrupt arbiter is modeled. Unspecified hardware register values generally start at zero. Selected controller inputs are based on saved data. A5=81, selector latch behavior, event acknowledgement and more complex FIFO side effects require hardware correlation. The full instruction-site cross-check concerns the recovered R4 instruction set only. There is no claim of a complete silicon or ROM clone.

From the hardware workspace run bash work/core/run.sh "$FW_CHECKOUT" with the existing recovered source tree. This uses the saved read-only Ghidra project, local Java/Ghidra tools, existing reference payloads, P500 and D500 containers, and the local private eFuse capture. The archive intentionally omits private factory data. The instruction table flat.tsv is an all-offset Ghidra candidate listing, including data and mid-instruction candidates. Use the recovered instructions.csv to select known instruction starts. No flash tool is bundled.
