# AX88179A SuperSpeed investigation

Research snapshot of the 8051 core emulator, startup path, USB state and PHY experiments. The target sometimes enumerates at 5 Gbit/s and often at 480 Mbit/s. A steady-state difference alone cannot identify the cause.

![AX88179A logical system map](docs/ax88179a-soc.svg)

[Open the full-size SVG](docs/ax88179a-soc.svg) · [Interrupt notification trace](outputs/rom-interface/block/README.md)

The [39-register reference](work/rx-timing/ss_events.csv) comes from a configured 5000 Mbit/s attachment. The [comparison with earlier captures](results/ss-events-vs-history.csv) includes six SuperSpeed sets and 18 High-Speed dumps. Blank cells indicate missing measurements.

The two columns in [the earlier SuperSpeed reference table](work/rx-timing/ss_baselines.csv) represent distinct successful attachments. The first combines a 30-register snapshot with four later reads during that session. The second covers all 34 registers in three passes. Values are hexadecimal little-endian words rendered as integers. Bank 0 and bank 1 use request 0x81. PBUS uses 0x10.

## Research safety

Treat the historical scripts as lab artifacts. Some perform active resets or programming. Review hardware, paths and prerequisites before any use. Vendor images, private device data, local logs and raw Ghidra projects are excluded. Tools that depend on them require local inputs, including the R4 payload at `work/compare/v7.bin`.

## Automatic fallback capture

From the repository root run `python3 -IB work/rx-timing/fallback_watch.py` on Linux with usbfs access. Stop with Ctrl-C. Only one watcher can hold the local lock. It polls sysfs while waiting. With exactly one matching 0b95:1790 revision 0200 at 480 Mbit/s, configuration 2 and both CDC NCM interfaces bound, it waits 800 ms and rechecks the attachment. An already connected high-speed device qualifies. It never opens the SuperSpeed device for control transfers.

The watcher uses a single usbfs file descriptor with 4-byte vendor IN transfers. It checks attachment identity before each read. To match the reference, it samples the seven event and mask words once (1000, 1850, 1854, 253C, 2540, 3418, 341C), then reads the remaining 32 words three times in forward, reverse and forward order. Each completed capture contains 103 reads totaling 412 bytes. The samples are sequential and cannot reconstruct events already acknowledged by firmware.

Each attachment gets a local dump.json, wire.bin and comparison.csv. The ss5000 column contains the 39-word reference and xor_ss5000_hs1 shows changed bits against the first High-Speed pass. The stable field is blank for single reads. The two older reference columns retain their original 34 words. dump.json includes the SHA-256 of the latest reference table.

The watcher never requests a reset, claims an interface, changes configuration or sends a vendor OUT request. Raw data stays in the ignored `outputs/rx-termination/fallback-watch` directory. The watcher needs restarting after a reboot.

Run `python3 -IB work/rx-timing/test_fallback_watch.py` for offline tests. The [comparison](results/hs-vs-ss.csv) contains three HS passes and both SS references. All 34 HS words repeated. The two bank 1 words 0300 and 0318 and PBUS 1920 matched both SS sessions. The ten differences were in bank 0. These observations cover the established link and cannot rule out transient startup differences.

For an optional passive Wayland speed display, run `python3 -IB work/rx-timing/speed_indicator.py` with GTK 3 and GtkLayerShell. The example port pair is 1-1 and 2-1. Closing the badge leaves the watcher running.

## Archive layout

- `firmware-reconstruction/outputs/ax88179a-firmware` contains the firmware modules, assembly hooks, image tools, tests and hardware documentation. The original R4 listing and container bytes are private inputs.
- `outputs/asix-108` and `outputs/rx-termination` contain the diagnostic campaigns and link experiments. Network targets and controller addresses are placeholders. Historical USB bus numbers are examples that require review.
- `work` includes Ghidra scripts, emulator, reset and timing experiments, park and resume logic and STM32 recovery sources. External toolchains and vendor libraries are separate dependencies.
- The CSV tables under `outputs` summarize offline experiments. Local recordings and device-specific backups are intentionally omitted.

## SS9 and ROM investigation

The [SS9 assembly and reproduction instructions](firmware-reconstruction/outputs/ax88179a-firmware/src/ss-v9) cover startup event retention and bounded speed reconciliation. The [97-case matrix](outputs/ss-v9/matrix.csv) exercises injected indications in the emulator. SS9 has no hardware validation. The [build manifest](firmware-reconstruction/outputs/ax88179a-firmware/build/ss-v9/manifest.json) identifies the exact offline image.

The [USB boot interface](outputs/rom-interface) and [boot control mapping](outputs/rom-interface/map) document recovered R4 behavior. The physical instruction SRAM address and a USB RAM boot protocol remain unverified. The lab scripts require the private R4 payload and applicable capture fixtures. Run them in a separate research copy because some regenerate tracked measurements.
