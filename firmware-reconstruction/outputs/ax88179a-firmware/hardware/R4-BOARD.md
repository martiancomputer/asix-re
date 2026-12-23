# AX88179A board and boot dependencies

Source references are the supplied AX88179A V1.00 datasheet, pages 8–11, 16 and 19, and the AX88179A Application Design Note V1.01, sections 2–4. The map is for the 40-pin part. All pin numbers below are decimal.

| Pins | Role |
|---|---|
| 1 | USB analog 3.3 V |
| 2, 3 | USB DP, DM |
| 4, 7 | SuperSpeed analog 3.3 V, 1.1 V |
| 5, 6 | SuperSpeed transmitter A, B |
| 8, 9 | SuperSpeed receiver A, B |
| 10, 14, 15, 26 | Digital 1.1 V |
| 11 | VBUS sense at the chip, derived 3.3 V level |
| 12 | GPIO8 / PME, pull-up |
| 13, 22 | Digital 3.3 V |
| 16, 17, 18 | Buck inductor drive, analog supply, analog ground |
| 19, 20 | Programmable LED0, LED1 |
| 21, 23, 24 | GPIO2 SPI clock, GPIO3 data I/O, GPIO4 active SPI select when pulled up |
| 25 | External active-low reset |
| 27, 28 | 20 MHz crystal input and output |
| 29, 30 | Reference resistor 24 kΩ ±1% to analog ground, crystal analog 3.3 V |
| 31, 32, 34, 35, 36, 37, 39, 40 | Four Ethernet differential pairs |
| 33, 38 | Ethernet PHY analog 3.3 V, 1.1 V |

The internal reset circuit monitors core power. The typical trip threshold is 0.72 V. The specified crystal start-up allowance is 20 ms. The external reset timing is at least 200 cycles with the reference clock running. These are design specifications, not measurements of this board. LED duration alone does not identify the boot mode.

The externally verified Puya P25Q40 responds with JEDEC 85 60 13 and stores 524288 bytes. The restored full dump SHA-256 is 90df46d7566bf4fc878fe85f26ce9018c16e5a9a60acca9051e86e0df68d2bad. Preserve it separately. The container and full dump have different padding beyond the payload. Avoid substituting a container for an entire flash image.

Factory data and descriptors depend on device-specific eFuse contents. The recovered loader fills XRAM 1193..11E2 from factory blocks 0..4. It reverses the four bytes of each word relative to the earlier USB read order. Physical block 3 supplied the five observed calibration fields. The consumer traced for later records skips the type D entries at 5 and 6. USB parameter and string records were present at 7 and 8. No type 05 or 0F record populated 1670 or 1677 on this unit. Preserve the factory data and avoid programming eFuse. No device-unique dump is bundled.

## Hardware tests after reinstall

The kernel log contains seven identified high-speed attachments and no SuperSpeed announcements after the reinstall. These observations count successful identification, not internal detection pulses. CDC-NCM and vendor configuration reads must be compared cautiously because the runtime interface can stall vendor requests.

Stock R4 returned 01 00 07 84 in the vendor configuration and the six monitored bank-one values matched expectations. The first stock-only gate trial held 241C low for about 323 ms because of time spent reading other registers. The endpoint disappeared on the first following read and returned at 480 Mbps. A second stock-only test completed both gate writes in a measured 50.328 ms interval. The USB device disappeared before the subsequent measurement could complete. Both trials stopped without any bank-one writes, firmware installation or eFuse access. The host-side reason for disconnect is unresolved. A physical replug and a new baseline are needed to continue.
