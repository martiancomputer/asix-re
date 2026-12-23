# R4 disconnect investigation

## Physical measurements

All times are relative to completion of the volatile 241C reassert transfer, measured with the monotonic clock and compared with the supplied kernel timestamps. The transfer completion time does not establish the instant the hardware bit changed.

| Condition | Host low interval | Kernel disconnect | Other evidence |
|---|---:|---:|---|
| Stock, extra reads during hold | 323.114 ms | +0.498210 ms | New HS announcement 802.512 ms after disconnect |
| Stock, corrected hold | 50.328 ms | +0.495924 ms | Old handle returned a USB error 27.041 ms after the write |
| B1C field changed | 53.332 ms | +4777.915 ms | 480 Mbps through the measurement and confirmed return to stock |

The final disconnect was 3725.011 ms after restoring B1C and 3105.149 ms after the last NCM buffer-setting message. The host program was waiting for configuration 1 when it noticed the disappearance. The next test had no register writes. Neither USB configuration selection nor the physical connector is timestamped independently, so the log cannot determine causation. The B1C trial changed both a field and the timing of endpoint reads. Two stock transfers are insufficient to infer a full timing distribution or attribute failure to a particular component.

## Instruction trace

The offline test executes the rebuilt payload. Controller I/O is modeled with memory, primary MAC selector reads use a zero fixture, writes are recorded, and the delay at 115F6 is stubbed. These substitutions prove which paths execute for supplied inputs. They do not establish hardware effects.

1. A four-byte vendor OUT 81 request with an already staged EP0 buffer enters DE6B, selects F41E and passes F481 and F4A1. With the normal success flags and four bytes pending it takes F5D8 to F5EF, then 9326. Replay writes 241C followed by a read-modify-write on 1100 setting bit 19. There is no direct call to the full speed/configuration cleanup, the special configuration-switch branch, or the ROM transition on this path. A controller or subsequent event reaction is still possible.
2. Event path: 31F5 reads mask 3418 and status 341C, intersects them at 3213, stores the result at XRAM 0885, and submits that word to 341C. With XRAM AE clear, 34E3 dispatches via 34F6. 8D24 tests bit 2 of the copied event at 089D. D11 recorded an aggregate 341C value of 4. D14 also observed 4 and mask 03B7. Those were older instrumented boots. None of these bits were captured on the failing device at the moment of disconnect.
3. Injecting that event with the saved 40-pin defaults takes the path through 8D4D. Byte 1670 is zero, so the internal pulse is skipped. 8D8C calls C2DD, which clears the top byte of 1800 in this replay. 8D8F calls 2313. This clears 0772 and 1496..1497 and calls 4B4E. In the model 3404=61F1 maps back to class 2 at 8DA5. The configuration remains zero at the point tested. Clearing the mask bit or setting AE prevents entry. The replay stops after the common cleanup prefix and resumes at the subsequent speed reader, without simulating the remaining hardware-dependent body of 2313.
4. Standard SET_CONFIGURATION, request 09, passes CBD3, CC0F, CC3A, then 4B5B. A change between two different nonzero configurations reaches 4C10 only if XRAM 17 bit 7 is set. 12EF3 loads it from 1671, whose R4 default is 48. GET_CONFIGURATION masks off bit 7 at BA2B. Runtime changes are possible. The default 2-to-1 replay skips 4C10, enters 4B2B through 4CB8, reconfigures endpoint blocks and reaches 4B4E. The default configuration-2 rejection of vendor reads also replays through 727A and 72E5. A stall on that route alone is not a failed boot.
5. Shared path 4B4E pulses SFR A1 with 1, 2, 4 via 528D, 529B and 4B54. Their electrical function is unverified. Five endpoint calls from 4B2B also use 4AFC -> 115F6. Its wait loop at 11608..11618 relies on 42B8 returning nonzero. There is no independent iteration limit there. Its timebase path includes selectors 06 and 07. A stalled clock is a possible failure mechanism, not an observed condition. The sequence is also part of ordinary initialization.

## What changed in the diagnostic image

The trace-only derivative is separate from the one-shot experiment. It retains the stock retry and calibration instructions and instruments seven direct calls with modulo-256 counters in the low bytes of the interface string. Read the raw descriptor via tools/read_drop_markers.py. Compare deltas, since a counter may already have incremented during initialization. No new recovery pulse is added.

| Counter index | Site | Interpretation |
|---|---|---|
| 0 | 4C10 | Nonzero configuration change with bit 7 set |
| 1 | 4CB8 | Configuration-1 endpoint routine entered |
| 2 | 4CBB | Returned from endpoint routine |
| 3 | 8D8C | Event path about to change speed word |
| 4 | 8D8F | Event path about to enter 2313 |
| 5 | 8D96 | Event path reached speed reread |
| 6 | 4B4E | Shared pulse helper entered |

The trace requires a functioning endpoint after the event. A complete power loss can erase all markers. A separate external observation is necessary for that case. Four diagnostic logging regions are bypassed. The extra instructions change timing. The firmware has not been flashed, has no boot validation and is not a proven fix. No SPI or eFuse command is issued by the offline tests. See build/ss-recovery/drop-trace.json for branch evidence and drop-markers.json for addresses and hash.

## Matched controls and the EP0 read window

Two R4 tests were performed with one configuration-1 session and 650 ms of USB control silence after reassertion. The 09DC trial used 00000080 and the combined trial also used 7245E100 at 0B1C. Both latched before the gate pulse and remained present in the settled snapshot. Each original register was restored and all 25 readbacks matched. An additional stock trial under the same quiet policy remained attached too. All reported 480 Mbps on the same device address. A separate stock trial issued its first request at +40.449 ms, read 2414 as 4 then 6 with a state 6 sample in between, then reached 2414=0100. This is evidence for retry activity during a forced rearm on R4. These samples did not directly measure USB wire signals.

Across the two historical stock trials with immediate reads, the kernel logged both disconnects about 0.5 ms after the OUT transaction returned. The two new stock trials with delayed reads did not drop. Timing is a candidate confounder. The old captures have no timestamp for the submission of the first failed IN transfer. They cannot establish that a read preceded the disconnect and physical attachments differed. Device 25's later configuration-related drop remains a separate observation. Sysfs records in the new trials show entry to configuration 1 can take over 1.6 seconds, during which polling can block. The Linux USB address, readbacks and driver state support continuity, but the polling trace is not a PHY analyzer.

### New control-IN branch evidence

- The R4 USB_DC IN path stages its response and the B4CC call adds the mask 00120000 to controller word 1100. The earlier OUT completion path uses 00080000 for a nonzero data stage.
- B5C3 through B5E1 reads and intersects 1084 and 1080. If bit 16 survives, B602 calls 1799. It writes 00010000 to 1080, clears transfer bookkeeping at XRAM 0 and C..F, and sets 12..13 to 0001. In the tested slice 0772 and 1496..1497 survive. With bit 16 clear, masked bit 0 takes the transfer-advance path at B4FA.
- Without either masked bit, B655 selects a separate condition. For class 1 it checks 2540 bit 16. Other classes check 341C bit 5 through BA72. Either condition can take B677 and set XRAM BCE, ending the wait. If neither applies, the time comparison controls polling or the call to 42F8 at B6B4. Inputs to the bus reads and the timer comparison were simulated.
- The previously observed 341C bit 2 does not satisfy the high-speed bit 5 check. In the separate event dispatcher it can instead lead to 8D8F and 2313. No part of the simulated EP0 wait alone establishes a bus detach.

### New trace variant

Run `make check-ep0-window` for the offline build. Its label starts with R4-EP. The seven counter sites and their meanings are in build/ss-recovery/ep0-markers.json. They separate OUT completion with data, IN start, transfer clear, event exit, timeout handling, bit-2 cleanup, and endpoint configuration. The counters are shared across requests. Use differences between successive descriptor reads and account for unrelated control traffic. Like the previous diagnostic, the counters can be lost if the adapter resets. The new image retains the stock calibration and recovery settings. It bypasses the same optional log ranges as the older drop trace and changes instruction timing. It is not hardware validated.

The USB control-IN tests cover 15 staged reads and 3,840 synthetic combinations of flags, masks, speed classes and timer outcomes. Nine stock-versus-instrumented comparisons check bus writes and modeled memory outside the diagnostic descriptor. No hardware is opened by these tests.
