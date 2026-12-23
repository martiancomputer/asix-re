# AX88179A on-chip USB startup experiment

This is an offline experiment. These containers have never been booted. No program here flashes a device.

The two assembly files provide source for 11 in-place sections of the R4 payload. The small two-pass assembler implements the exact instruction subset used here for flat 80390 addressing. The R4 container provides all other code, the interrupt vectors, USB endpoints, network data path, configuration, and padding. This is a partial reconstruction. The internal mask ROM is a separate, unavailable program.

## Build

From the firmware repository run `make ss-init` with the verified 79,872-byte input in `build/ax88179a-r4.bin`. For disassembly and replay use `make check-ss-init HARDWARE="<workspace>"` with the existing hardware workspace containing the Ghidra installation, FuseTrace and the offline 80390 interpreter. Output goes into `build/ss-init`. The control is byte-identical to the vendor container. Each test uses a fixed-length USB interface label to identify its build and to avoid a carry in the header sum. The tag-only build controls for the label change.

| Profile | Changed instruction operand in payload | Intended change |
| --- | --- | --- |
| control | none | Original R4 |
| tag | none | Interface label only |
| b1c | 0x7456 | Stage 0x7245E100 in bank 1 register 0x0B1C |
| 9dc | 0x13361 | Clear the selected nibble at both known 0x09DC update paths |
| both | both above | Combine the two settings |

The 0x09DC change masks the field at the helper instead of editing shared configuration 0x1673. Direct callers 0x469C and 0x8576 were checked. Undiscovered indirect callers remain possible. The 0x0B1C change alters only the initial store. Later factory updates may change the word again. These variants reproduce individual observed values, not the entire flashless initialization sequence. No pin or analog meaning is assigned to these bits.

The emitted code preserves stock call and branch sites, instruction lengths, stack usage and interrupt instructions. No additional RAM, code cave or timing loop is used. No third-party firmware bytes outside the listed operands, interface label, CRC and header checksum change. The tests check exact byte differences, payload CRC, header sum and selected register transactions with a memory-backed bus. Ghidra decodes the combined variant independently. The emulator does not model analog behavior, USB training, interrupts, or real boot timing.

## Hardware validation boundary

The readout on the refitted device used USB configuration 1 and the flashless observations used configuration 2. This is a confounder. The same two field values occurred in both working and failing flashless connections. The observed differences alone cannot prove causality. Make a matched comparison holding connector position, reset history, host and firmware build constant. A useful first test, with separate authorization, is a reversible single-field experiment on the intact R4 adapter before considering SPI changes. A late volatile change cannot reproduce an early startup write.

Keep the original entire chip backup and a working external programmer available. D47 previously suppressed enumeration, preventing USB recovery. A valid CRC cannot establish bootability. Do not deploy these experiments automatically.
