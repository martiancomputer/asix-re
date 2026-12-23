# AX88179A P500 and D500 — offline firmware candidates

These are 79,872-byte ASIX firmware containers built from the recovered R4 source. They are not complete SPI dumps. No device test or deployment has been performed. Keep the original factory backup separate. These images are experimental and have not been demonstrated to boot.

## Timebase evidence

The read-only SpiClone pass is saved in clock.tsv. The normal alternative branch at 3F19 enters A3C2(1), calls AADE → 9233 from A441, and jumps at 3F1C to the common continuation. R4 prepares a deadline from 1681:1682 at 3F4E–3F6E, after that park. At 417D–418D the foreground scheduler tests the deadline and skips the AE wake check if it has not elapsed. At 41A1–41B5 a positive predicate releases the state via A3C2(0) → A456 → A3B1 → A324. Both 458B and 42B8 call B19D, which samples 07 and 06 through B25F/B257 and selector reader 2531. The normal release path therefore depends on this timebase advancing. This is the strongest static evidence for an available clock. It is not a physical measurement. Stock 1675=01 bypasses that early alternative. P500 exercises the inner park and wake routines directly.

The earlier SS3 notes report 976 ticks of the combined timer in 976.37 ms while active. The tick rate while parked is unknown. Do not infer the exact same oscillator rate from the reset trace. A separate counter at direct 08:09 is incremented by vector 002B → 121A5. Its setup at 11FFC changes clock and interrupt registers, with mode-specific callers at 11688 and 11FF1. It is not established as running on ordinary 40-pin startup. P500 does not enable it or replace its ISR.

## Executable changes

The normal startup ACALL at payload 3F20 is redirected to 47CF. Normal calls to C342 elsewhere are unchanged. If D4 is zero, 076F is already set, or 0772 already holds a class, the wrapper takes the original C342 path. This is a boot-only hook. It is not an automatic retry of an established connection.

* P500 calls 9233 once before the wait, then tail-jumps to A324. A324 restores the bus and alternate-bank fields and re-enters C342. The stock 9074 initializer runs once, including the 3E98 pulse and 241C assertion on the D4 branch.
* D500 uses the same clock and wait but jumps directly to C342 with R7=1. It omits 9233 and A324 to control for delay alone.
* Eight 24-byte conditional diagnostic print blocks are repurposed in both builds. Each old entry jumps to its original continuation. The affected print sites are listed in manifest.json. The logging loss is deliberate. The changed paths do not add USB requests or new register writes to flash or eFuse.
* The normal R4 interface string initializer remains 36 bytes. Its final character at XRAM 14BF records the timing outcome. The two identifying strings and SHA-256 hashes are in manifest.json. No new persistent memory is allocated.

## Marker meanings

The final character of the interface string starts at X. S is looking for a coherent sample. T is timing. D means the first accepted elapsed value was 500–511 ticks. W means the sample budget expired. J means a discontinuity or overshoot of at least 512 elapsed ticks modulo 65536. X can mean bypass or that the hook was never reached. A marker is externally observable only if firmware reaches enumeration and the string is served as expected. D does not imply SuperSpeed.

A sample reads 07, 06, 07 and rejects it if the two high bytes differ. Unsigned 16-bit subtraction tolerates wrap. A fixed 1,048,576-iteration budget is independent of the selector values. Both W and J use the appropriate resume path. This bound applies while the CPU executes and the helper returns. It cannot recover a stopped CPU, stalled bus, failing downstream stock routine or missing power. This is a bounded foreground delay with interrupts restored between selector reads, not a background task. It does not physically remove VBUS, discharge the rails, or force the laptop to see a Type-C detachment.

## Validation and limitations

The assembler checks stock hash, bounds, incoming branch and switch edges, output length, CRC-16/XMODEM and header sum. Independent Ghidra passes on both binary payloads matched every patched instruction. tests.txt contains replay results. clock-tests.csv uses clock cases 0 nominal, 1 frozen, 2 one torn sample, 3 all torn, 4 backward, 5 jump, 6 slow, 7 three ticks per sample. The C harness executes the encoded loop and the unmodified selector instruction sequence, substituting input bytes at the peripheral SFR. The Python harness executes the timer hook and stock park/resume code through the original continuation at 3F23, with modeled bus, timer and diagnostic helpers. The stack estimates omit asynchronous interrupts and mocked helper internals. No hardware timing, oscillator, USB enumeration or analog behavior is claimed.

Rebuild in the existing hardware workspace with bash work/park500/reproduce.sh "$FW_CHECKOUT", pointing to the recovered ax88179a-firmware checkout. A local Ghidra/JDK installation, saved SpiClone project, v7 payload, recovered assembler, and C compiler are required. The archive contains the experiment, not the Ghidra installation or original projects. No flashing command is included.
