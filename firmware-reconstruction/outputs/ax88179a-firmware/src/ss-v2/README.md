# AX88179A R4 SS2 firmware

Offline candidates only. This is a replacement for SuperSpeed startup sequencing and retry policy inside a reconstructed R4 image. R4 still supplies low-level register access, tuning primitives, common checks, USB handling and Ethernet. Neither candidate has been installed or run on silicon.

## Build

Run `make check-ss-v2` for a clean reassembly and replay. Python 3 and make suffice. The build uses the recovered fixed-address assembly, header and padding. The two outputs are 79,872-byte ASIX firmware containers, **not full SPI dumps**. They are not intended for direct programming. The original R4 build must hash to `aae3ae10bb1193c02ca4215c19c4ca0fa59416666b160785688eab07aa63dac7`.

The validation compares the listings with independently decoded 80390 Ghidra output tied to the two image hashes. To refresh those listings, set GHIDRA_HEADLESS to the local analyzeHeadless executable and run `make decode-ss-v2` followed by `make check-ss-v2`. The Java script imports each payload into a temporary project. No test target opens a USB device.

| Build in build/ss-v2 | CRC-16/XMODEM | SHA-256 |
|---|---|---|
| observe.offline.bin | 30ce | f6bce27c5ab436ea585e9d4b7d519b369cba45702f240c17f1e83593ccf812f2 |
| once.offline.bin | 5479 | c714150ee2d94962dea8606c4444f70595908568e35f8f7ea4947d8b09764bb6 |

## Native policy

Addresses below are hexadecimal payload PCs. Add 200 hex for file offsets. The manifest and assembly listing identify every section, instruction and entry.

* 8FFD–9067 issues the 3E98 pulse, uses shared check 3556 and tests 3E10 masks 4 and 8 using the recovered deadline helper. A timeout in either of those last two tests inhibits the optional retry. Shared 3556 retains its own handling of earlier checks. No new initialization wait loop was added.
* 9103–9149 honors the D4 bypass, applies A5 and A6 as a pair through the 260C and 2610 helpers, arms on cold entry only, sets 241C bit 0 and performs R4's initial 1800 clear. The first bring-up and ordinary R4 re-entry still perform those writes. The new guard only controls the additional gate cycle. No new analog settings or changes to calibration, eFuse or persistent-write code.
* 3F84 runs the foreground scheduler and reloads XRAM 15 before R4's conditional transfer to 31AF. Interrupt vector 00003 leads to 109A1, which sets that flag. A pending event has priority. Every 32 idle passes the scheduler spends one budget unit. It exits on the 64th unit before a bus read, allowing 63 samples at most. This bound is a design choice, with no calibrated duration.
* 46EC and 8D4D retire the two flag-based rearm branches. USB status and speed debug print sites provide executable space. The 8DAD path and 10938, 10940, 10948 retain R4's class values and lock out later retries. A warm initialization cannot reopen the window. 0772, 1496 and 1497 must be zero and D4 must equal one.
* Require the entire 2414 word to equal 100, low six bits of 2534 to equal 1, the full 241C word to equal 1 and the full 1800 word to equal zero. Recheck the pending flag. A changed counter, state or gate revokes confirmation. A nonzero speed on the qualified path or a pending event at final check locks out further attempts. These are empirical signatures. No PLL or termination field is assumed.
* Two consecutive eligible samples reach 4739. Observe records O. Once records R **before** issuing mask preparation, clear, mask preparation and set through 4534, 4D69, 4534, 90BB. There is no software hold loop. A consumed marker records intent, not successful retraining. No extra cycle is issued even after fallback. Active HS and SS links are deliberately excluded from the retry policy.

## Tracing and validation

The interface string 4 initializer at 013F maps to XRAM 149D. Its last three low bytes are the remaining budget, divider and marker at 14BB, 14BD and 14BF. No unverified RAM or FF code tail was used. The tag changes the visible interface string. The version request and EP0 code are untouched. The decoder accepts raw descriptor hex and has an explicit optional standard GET_DESCRIPTOR mode. It was tested offline only. C means cold or bypassed, T final check timeout, A armed, P one qualifying sample, L locked out, X expired, O would retry, R retry consumed. An absent device cannot return this descriptor.

Both images passed the following offline checks.

* 553 bytes differ from stock including header and descriptor. An independent allow-list limits changes to 21 code intervals, the low bytes of the one string and the two checksum fields. Ethernet, MAC, packet handling, CDC, DMA and all other code outside these intervals remain byte-for-byte R4. The 405 padding bytes, reset and interrupt vectors, switch destinations and remaining descriptors were checked. This does not measure Ethernet behavior under altered timing.
* 314 observe and 306 once instructions including padding matched Ghidra. Replayed the entire 9074 call to return for eight combinations with a synthetic bus seeded from a settled R4 snapshot. Timer services and debug output were stubbed. All eight had the original ordered register operations. Separate tests cover 96 tuning cases and 64 check cases.
* 5,720 guard combinations and 200 software states per profile. Additional tests exercised the divider, expiry, warm entry, both old pulse sites, speed assignments, EP0 version bytes and setup parsing. Forty runs per profile executed the original bus routines through their SFR accesses with synthetic peripheral completion. R0–R7, carry and interrupt-enable state were checked at return. Modeled stack growth at that hook peaked at 22 and 25 bytes respectively, excluding simultaneous interrupts. The interpreter covers a subset of the ISA and does not simulate every PSW flag.
* The anonymized 361 completed flashless histories contain 134 distinct sequences after removing repeated pairs. Adjacent 2414 and 2534 reads are asynchronous. Each replay holds the final captured HS speed word 02000003 throughout as a conservative test input. No retry occurred. In a separate constructed case, holding speed at zero and repeating the final fallback pair produced exactly one pulse in once and no pulse in observe. Neither case establishes the true pre-attachment timing.

## Hardware boundary

No evidence yet shows that two eligible samples occur before USB 2 selection. The unchanged first transaction sequence could lead to the same fallback. Foreground frequency, asynchronous changes after the final guard, failed reads returning zero, interrupt nesting, analog behavior and USB enumeration remain unverified. The original register helpers do not guarantee an atomic snapshot. A late event could race the gate action. Earlier experiments lost USB enumeration, so USB-only rollback is insufficient. Keep these images offline pending separate approval and verified independent SPI recovery. An initial observe result of L or X would direct attention to when the selection or timeout occurs. Only O would demonstrate that this exact retry guard can be reached.
