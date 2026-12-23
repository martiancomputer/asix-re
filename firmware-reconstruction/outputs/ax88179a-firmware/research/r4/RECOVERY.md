# AX88179A R4 reconstruction

## Reproduce the build

From the project root run `make check-recovered`. Python 3.10 or later, Make and a C11 compiler suffice. The stock-equivalent assembly build needs only Python. Its inputs are src/recovered/r4.asm, isa.json, header.hex and padding.hex. It does not open a vendor binary, USB interface or programmer. The output build/reassembled-r4.bin is a firmware container, not a full SPI dump. The default hash guard rejects modified builds.

The assembly is extracted from R4, not independent source. Addresses at left are required payload offsets. Numeric direct operands preserve the distinction between direct-address and register instructions. The assembler implements the 197 instruction forms present here. It checks the destination of each direct control transfer. It is not a general linker. A length-changing edit needs relocation of table entries, return addresses, embedded pointers and branch targets. All addresses below are hexadecimal unless stated otherwise.

The separate SS startup source and experiments are in src/ss-init. To test the existing variants with the rebuilt control, copy the stock-equivalent build to build/ax88179a-r4.bin in a fresh checkout and run `make ss-init`. No deployment is part of these targets.

## File guide

- [Recovered source](../../src/recovered/r4.asm) and [encoding forms](../../src/recovered/isa.json) represent the complete byte layout. The .hex and .fill regions preserve data and unclassified ranges.
- [Disassembly](instructions.csv), [code/data intervals](regions.csv), [function body estimates](bodies.tsv), [calls](calls.csv), [control transfers](edges.csv), [switches](switches.csv), [USB vendor requests](requests.csv) and [interrupt entries](vectors.csv) use payload offsets. The edges export excludes ordinary fallthrough.
- [Ghidra pseudocode](pseudocode.c.txt) is an aid for reading assembly. Treat warnings, prototypes, EXTMEM labels, register lifetimes and indirect jumps as provisional. One physical instruction can serve multiple entry points. Estimated bodies give shared tails to one owner.
- [Startup records](init.csv) give source location, destination, length and exact bytes. [USB descriptors](descriptors.csv) are templates before eFuse overrides. [DPTR loads](dptr.csv) need a following MOVX or MOVC path to establish the address space. [SFR candidates](sfr.csv) omit indirect accesses and some bit instructions.
- [Bus access sites](../../hardware/bus-sites.csv) identify common literal register selections. [Driver literals](../../hardware/host-literals.csv) are names and constants from the host headers, including shared family definitions and flags. Names must be matched by access mechanism. [Residual ranges](../../hardware/literal-ranges.csv) and [string candidates](../../hardware/literal-strings.csv) retain areas without proven instruction flow.
- [EP0 and register ABI](../../hardware/R4-ABI.md) covers the recovered paths, including corrections to the earlier provisional EP0 notes. [Board notes](../../hardware/R4-BOARD.md) separate startup dependencies from configuration registers.

## How the evidence was obtained

A read-only Ghidra pass on SpiClone/r4-payload.bin used 80390:BE:24:default. DecodeR4.java generated a candidate instruction at each decodable offset. Those candidates include data and mid-instruction bytes. Only the flow walk is used for the assembly. tools/extract_r4.py follows direct jumps, conditional edges and calls, skips inline dispatch data and resolves the byte and dword switch formats at BD2 and BFA. The destinations preserve the high code bank of the table. The two computed jumps in unresolved.csv belong to these switch helpers. 12 decoded tables provide 231 target rows including defaults. This does not establish that all possible indirect runtime targets are known.

The 78,955-byte payload partitions into 73,053 reachable instruction bytes, 2,742 startup/switch bytes and 3,160 unclassified bytes. The 19 residual intervals include strings, version constants, masks and 1,640 FF bytes at F998..FFFF. No interval is assumed safe for injected executable code. The switch tables and initializer records remain literal bytes in the source. A second Ghidra pass checked the selected instruction starts and produced 1,733 provisional decompilations. That count includes separately named helper and handler entries beyond the initial vector and direct-call roots.

For re-extraction, use the existing workstation's Ghidra installation and saved project via tools/ghidra/decode.sh, then tools/extract_r4.py, tools/emit_r4.py, tools/r4_asm.py, tools/hardware_index.py and tools/ghidra/lift.sh. Both shell scripts take an absolute path to the hardware workspace. Re-extraction requires the original reference files and regenerates the recovered source. The normal build does not need those dependencies. Always edit a separate copy.

## Packaging

The 512-byte header begins 5A A5 01 00. Offsets 4 and 8 contain big-endian 32-bit payload start and length. Offset C stores CRC-16/XMODEM, initial value zero, over exactly the payload. The final 405 padding bytes are excluded. The first ten big-endian 16-bit header words sum to FFFF without carry. Offset 12 hex stores the last word. An overflow case is deliberately rejected because ROM carry behavior remains unconfirmed. R4 CRC is 60C1. Stock container SHA-256 is aae3ae10bb1193c02ca4215c19c4ca0fa59416666b160785688eab07aa63dac7. The separate full-chip image contains board data and padding and has a different hash.

## Remaining work for independent firmware

1. Establish execution mode switching and ROM handover, interrupt priorities, stack high-water mark and DMA ownership before substituting a new reset routine. The masked ROM is not included in the SPI dump.
2. Verify controller event acknowledgement, PHY power sequencing, termination control, PLL indications, and actual cable-side detection with hardware. Fallback status alone does not identify an analog control.
3. Exercise the EP0 data pump, short packet termination, suspend/resume and error paths on the controller. The offline tests end before physical data transfer.
4. Reconstruct Ethernet queue ownership, packet buffer allocation, limits and interrupt servicing, then validate CDC-NCM aggregation separately from the vendor Ethernet path. No captured frame proves an internal DMA layout.
5. Preserve the external recovery setup. The earlier D47 image passed integrity checks and then stopped enumerating. Software tests do not prove that modified images boot.
