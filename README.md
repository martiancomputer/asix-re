# AX88179A SuperSpeed investigation

Research snapshot of the 8051 core emulator, startup path, USB state and PHY experiments. The target sometimes enumerates at 5 Gbit/s and often at 480 Mbit/s. A steady-state difference alone cannot identify the cause.

The two columns in [the SuperSpeed reference table](work/rx-timing/ss_baselines.csv) represent distinct successful attachments. The first combines a 30-register snapshot with four later reads during that session. The second covers all 34 registers in three passes. Values are hexadecimal little-endian words rendered as integers. Bank 0 and bank 1 use request 0x81. PBUS uses 0x10.

## Research safety

Treat the historical scripts as lab artifacts. Some perform active resets or programming. Review hardware, paths and prerequisites before any use. Vendor images, private device data, local logs and raw Ghidra projects are excluded. Tools that depend on them require local inputs, including the R4 payload at `work/compare/v7.bin`.
