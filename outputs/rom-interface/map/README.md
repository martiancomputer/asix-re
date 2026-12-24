# R4 boot controls and execution evidence

This analysis uses the saved R4 image, the offline SS9 image and local factory fixture only. Run python3 -B work/rom-interface/map.py and python3 -B work/rom-interface/boot_map.py "$FW" from the research workspace, with FW set to the modular firmware checkout. The emulator supplies PBUS completion and alternate selector storage. It cannot predict silicon reset, SRAM aliasing, execution remapping or DMA.

## Evidence

- verified.tsv covers 2292 instruction locations. Five ambiguous locations D553–D55D were decoded by Ghidra in a separate temporary import of the same image. All lengths and payload bytes agree with the saved R4 instruction table.
- fields.csv records the bit provenance of the ten low PBUS 1880 bits in the 11812–118DE factory update. The high 22 bits survive that path. A blank field fixture is distinct from a blank SPI chip.
- pbus.csv gives the isolated routine transforms. 11224 consumes a prepared word at XRAM 08B3. With zero scratch it is an identity, whereas 1296A with A=0 prepares 00000100 and the pair sets bit 8. 1270D through the call at 12727 produces (old & FFFFFC00) | 3E3. Both prepared paths were verified with individual input bits and mixed patterns.
- The 6C7B calls clear bits 1:0. F899 instead stages 00000004 and alternate selector zero receives 41. This sequence contains no SS9 image. The CPU model stops short of assigning a reset effect.
- Selector 0 bit 2 is sampled at D966. XRAM 1676 bits 1:0 and that bit influence EBD and EC6, the configuration counts in device and qualifier descriptors. 14C3 mirrors the count. D926 can clear bit 2. selector-a.csv shows the 4D93 input modes and primary selector updates. No code bank selection is established.
- boots.csv contains six replays to main loop entry. Phase is the latest recorded checkpoint, not necessarily the immediate caller. EB AA/55 precedes 9D=02, 92=01 and 8E=01. The interpreter explicitly assigns 9D bit 1 the flat addressing behavior. Neither 92 nor 8E has physical mapping semantics in this model. D44C is called with short records. blocks.csv records emulator notifications for D50A only. The address shown is not a physical DMA destination.
- No executable RAM alias, upload protocol or instruction handoff was verified. The R4 handler is not the internal ROM. A ROM loader specification, authenticated vendor recovery utility with a documented volatile load feature, or passive trace of a known working USB RAM boot would resolve a different layer of evidence.
