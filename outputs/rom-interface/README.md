# AX88179A USB boot interface, offline evidence

No USB I/O. Reproduce from the research workspace with `python3 -B work/rom-interface/check.py`. The 540 instructions in decode.tsv are from the read-only SpiClone R4 project. selectors.csv uses synthetic bus data. archived.csv counts records, including repeated observations.

## Request 2A

At 104EE the staged IN handler requires nonzero length. F60F returns XRAM 1541, the low wValue byte. 10597 returns one byte. 00–FA use D90F (E4 select, E5 read). FB uses 18BB with PBUS 18E0 and masks to the low nibble via 1325D on success. FC synthesizes 84. FD–FF use MOVC at 10552 with fixed CODE pointers 1000–1002. The version is 01 00 07. OUT F1E6 requires one staged byte. 00–FE call 545E (E5 data, E4 selector). FF writes only bit zero to XRAM AC via F7E0. The observed consumer at 416B also requires XRAM 73F equal to one before calling 52A9. These are handler inputs, not proof of what the mask ROM accepts on USB.

Both directions tested at all 256 selectors with two high-byte/index combinations and four additional lengths. 3072 executions. The emulator models the selector bus with synthetic bytes. It cannot exclude an undocumented hardware protocol behind a selector.

## Boot and memory

R4 9F leads through F51F and F543 to F899. Emulator logs PBUS 1880 receiving 4 and selector 0 receiving 41. No transferred image or entry address. Reset behavior is external to the model. R4 logical CODE spans 00000–1346A, with reset at 00000 to 00E39 and flat jump at 00E59 to 00E87. CODE 0056 supplies initialization records for separate XRAM. R4 layout does not establish a physical code SRAM base or alias.

Both old rom-*.bin files are byte-identical to the 512 KiB SpiClone SPI backup. Their R4 payload begins at 512. No independent mask ROM image was found there. Archived version reads differ by mode and configuration. The R4 dispatcher cannot establish the ROM-only protocol. A RAM boot needs a verified USB upload target mapped to instruction fetch, a transfer/verification protocol and an execution handoff. No such path was confirmed.
