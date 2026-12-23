# AX88179A R4 pre-attach recovery investigation

## Scope

Offline only. Code addresses are hexadecimal offsets in the saved R4 payload. The device in the successful trace ran internal ROM. No ROM instructions, pre-attach LED pin waveforms, connector CC transitions, VBUS waveform, or DVDD11 discharge waveform were captured. The words "park" and "resume" below describe the inferred function of two code paths. They do not identify an official USB power state. No device access is needed to reproduce the offline work.

## Hardware boundary

The supplied AX88179A datasheet describes DVDD11 POR on page 16 and active-low RST_N on pin 25. Table 5-3 gives 0.63 V typical falling release threshold and 0.85 V typical rising threshold. The narrative elsewhere quotes 0.72 V typical. Treat those as specifications, not this board's measured thresholds. A 500 ms physical absence does not give the rail waveform. Software cannot run during a real loss of its supply. Processor restart, USB controller reinitialization and physical removal are distinct experiments.

## Reset through the first detection request

1. Initial vector 0000 → 0E39 in the recovered entry model. EB receives AA/55, then 9D=02, 92=01, 8E=01, SP=50. 0E87 consumes the initialization stream at 0056. 0E5D jumps to 3E9E. In the archived 133 init records, 073C=1, 073F=2, 0740=0, 076F=0, 1493=0 and 1496:1497=0. A reset discards these prior software values if this initializer executes. A warm ROM entry may differ.
2. 3E82 → 11639 disables interrupts, writes FF to port SFRs 80/90/A0/B0 and selects clock/control values. 3E85 tests bit DA, calling 1162D to change EB, DA and 8F if set. 3E8D disables individual sources then sets EA. The code alone does not map these bits to physical pin voltages.
3. 3EA1 → 4D8F programs alternate selector 0A=5F, primary 4E=02 and 4C=02, then alternate 0A=0F. 3EA4 → 7C23 reads PBUS 18C8. A successful read with bit 4 set enters the unconditional self-jump at 7C57; there is no software timeout in it. Read failure substitutes 10000003, avoiding the loop. D28 recorded 11171F03, which bypasses this loop and selects D4=1. This is a hang candidate, not a recovery technique or evidence that this happened during the user's stuck attachment.
4. 7C23 processes the factory path including 3D10, 682B and 1178F. 7DA5 invokes 6C7B(1,0). On modeled successful PBUS access the observed path updates 1880, writes 186C=0 then 1864=00010000. 3EA7 → 845C applies factory fields via 7AD0 and, on D4, 74CD. Then 8469 → 75FA clears bit 23 in alternate-bank 0318, sets bit 15 in alternate-bank 0300 and clears bit 20 in the earlier 0318 value. These are host little-endian word positions, verified through both 75B5 byte rearrangements. 846C → 4D88 executes the uncalibrated 0096 spin helper at 45DA and falls through to 4D8F. The tail clears primary selector 37 mask 02.
5. 3EAA → 112E1 installs configuration defaults. 3EAD → 7451 stages the alternate-bank 0B1C constant and primary selector 24, BE and 0E operations. 3EF5 → 854F loads configuration records. With 1674 bit 7 clear, 3F00 → 13383 invokes 6C7B(0,0) and touches PBUS 1880, 1864, 186C and 1804. Normal 3F1E → C342 calls 9074 with R7=1.
6. 9074 → 4541 prepares 3E00, 3E08, 3E50, 3E30. 3556 performs the first readiness tests. 8FFD pulses 3E98, repeats the checks, and checks 3E10 bits 2 and 3. 90E6 prepares 3404/3444 and 1030/1034. On D4, the 260C/2610 setup precedes 9136 → 9139 → 90BB. The writer ORs 241C with 1. It does not first guarantee a falling edge. See ../phy-path/README.md for the complete controller transaction reconstruction.

## A recoverable alternative

3F03 tests 1675 & 06. R4 default 01 bypasses this branch. Previously decoded regular configuration records leave the defaults intact. If enabled, 8BF1 reads PBUS 1A04, then tests R6 mask 02 (word bit 9). A set bit or a failed read uses normal startup. A clear bit sets AE=1 and calls A3C2(1), skipping 3F20. A3C2 changes interrupt and configuration state, conditionally calls A475 if 0740 is zero, and goes through 4E23, A43E and AADE to 9233. A475 also appears in Ethernet activation. Calling the entire alternate branch could therefore alter the very LED state under investigation.

9233 guards on 076F. On first entry, it ORs both 3E30 and 3E50 with 3, sets bit 0 of 3E08 and 3E00 and calls 4D93 with R7=0/R5=2. This selects primary 4C=0, alternate 0A=5F then 03 or 04 according to AB. 7BA7 clears bank 1 0300 bit 15. 934E clears mask 0600 at PBUS 1920 (the two bits in the first XRAM byte after the 6469 transport on this call). Finally 076F=1 and 0015=0. No direct write of zero to 241C in this routine. Do not assume it disconnects an already active link.

The timed foreground path reaches 41A1. If AE is nonzero and 8BF1 returns true, AE is cleared and A3C2(0) → A3B1 → A324. With D4=1, 938A restores 1920 mask 0600, 12862 restores 0300 bit 15, 4D88 restores selector setup and C342 re-enters 9074. 076F is cleared after that call. The 1A04 test is not established to be VBUS. A read failure also returns true. Test coverage includes the entry decision and the inner park and release routines, not a complete emulated boot including all callers.

The separate foreground path via AAFB schedules 166F shifted left ten ticks before a possible A35E(1) call. This is a delay before entry. Later exit depends on AA, 073F or the 8BF1 predicate. It is not an autonomous half-second replug mechanism. The 115FC wait routine depends on advancing selector 07/06 samples through B19D. It can spin if that clock stops. The 500 iterations in the 203B selector-25 check do not measure milliseconds.

## LED evidence

In the earlier E capture the first alt-1 request completed in 10.270 ms. Registers had become readable 53.373 ms later. The human LED marker was 274.371 ms after completion. Returning to alt 0 did not restore zero reads. This was an enumerated device. The separate quick-replug event has no USB record for the LED-on interval itself.

CC0F selects CC3D → 206A for SET_INTERFACE. For configuration 2, interface 1, alt 1, 2171 copies the new setting to 1493, 2174 sets 073F=2, and 2177 checks 0740. If zero, 217E calls A475 → A4B0(1). The first 073C branch reaches D1BF. The alternate path uses 12896. Both set PBUS 1A20 bit 1 and test 1A38 bit 2 with bounded reads. 1120D calls 111A7 with a limit of ten. Success routes to additional setup and F655 writes 0740=2. Failure clears 0740. The physical LED output has not been isolated.

Vendor request 31 IN reaches 10565, which returns 0740. The vendor Ethernet driver calls this PHY_POWER and tests mask 02. Its use next to MDIO operations supports an Ethernet-side interpretation. D25's writer-tail hook at 2065 updates the mode record on every primary selector write, so the saved 2 cannot date the transition to before the first 241C write. This is distinct from the USB SuperSpeed analog state.

## Reproduction design and limits

The offline C controller implements three arms at the normal 3F1E boundary, only before attach. Stock uses C342. Delay-only waits then uses C342. Park/wait calls 9233 directly, waits, then enters A324 once. The test invokes original bytes for these actions with mocked buses, flags, timer, and selector effects. It does not change the device or produce a deployable binary. Starting 9233 directly deliberately excludes A3C2's surrounding configuration and EPHY work. The test does not establish that LEDs illuminate or that the laptop recognizes a disconnect. The 500-tick experiment requires a verified 1 kHz independent clock to mean half a second. The timer progress guard cannot save a halted CPU. Any eventual deployment needs independent recovery and verification that the selected timer continues while parked.

A separate timing control should hold only before 217E, after configuration, to isolate the LED observation. Do not block the control endpoint for 500 ms. Existing experiment E already delayed host activation for 15 seconds and produced the visible symptom at 480 Mbps. No new run on the working connection is needed.

## Files

* ghidra.tsv is the targeted read-only SpiClone export. v4.txt and v6.txt are cross-version excerpts. Early conditional branch sites are 379F/4E76/3F03, self-loops 6D3D/8474/7C57, park entries 8CD0/A3B9/9233.
* reentry.csv contains simulated read and write operands. 1234FFFF is a synthetic test value. No live PBUS or bank 1 0300/0318 value is asserted.
* tests.txt and hold-tests.txt record offline checks. hold-results.csv records the 36 synthetic timing cases. None is a link-speed measurement.
* Reproduce with bash work/por/extract.sh "$FW_CHECKOUT", python3 -B work/por/verify.py and python3 -B work/por/hold_test.py. No external device access is used.
