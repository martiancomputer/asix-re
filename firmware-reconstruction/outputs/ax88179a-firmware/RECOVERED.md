# AX88179A internal firmware kit

Start with [the build guide](research/r4/RECOVERY.md), [register and USB interfaces](hardware/R4-ABI.md), and [board and boot notes](hardware/R4-BOARD.md). These supersede older provisional mapping notes.

Run `make check-recovered` from this folder. The default recovered target assembles a stock-equivalent container from text source and data, verifies it, and tests the reconstructed control paths. It performs no hardware access. For assembly alone run `python3 -B tools/r4_asm.py`. Read the limitations before using the pseudocode. Preserve the verified original chip dump separately.

The first on-chip recovery prototypes are in [src/ss-recovery](src/ss-recovery/README.md). Run `make check-ss-recovery` for an offline build and test. The observation and one-shot variants have not been deployed.

See [the disconnect investigation](research/r4/DISCONNECT.md). Run `make check-drop-trace` to reproduce the trace and build the instrumented variant offline.

The EP0 completion-window trace is documented in research/r4/DISCONNECT.md. Run `make check-ep0-window` to build and replay it offline. Ghidra comparison uses the saved independent decode in build/ss-recovery/ghidra-ep0.txt. A new Ghidra decode requires the external hardware workspace.
