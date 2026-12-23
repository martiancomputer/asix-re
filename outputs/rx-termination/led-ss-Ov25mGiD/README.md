# Flashless SuperSpeed after rapid replug

Operator reported both LEDs lit until removal, followed by about half a second unplugged. LED and rail decay during that gap were not measured. The host reported a fresh SuperSpeed attachment. No automatic retraining was running.

The raw file ../ss-35352604651944.json contains three passes, forward, reverse and forward. Each used only vendor IN 0x81 for 24 controller words and six alternate-bank words. All agreed, with USB configuration 2 and both cdc_ncm interfaces unchanged. No unverified address sweep was attempted.

The binary registers-le.bin is a packed sequence of 30 little-endian uint32 values, ordered by the bank and address key in comparison.csv. Blank cells indicate no observation, never a zero. HS_flashless_observed is the union of the flashless 480 Mbps sources. HS_R4_separate is excluded from this union. HS_orig and HS_replay are the two archived four-control series. HS_J is the stable extra baseline over 25 trials. HS_before and HS_after_native are from the privileged volatile capture. HS_gate is the pre-pulse baseline of the last single replay. SS column suffixes are historical filenames without the ss- prefix and extension.

Of 29 controller and alternate-bank words comparable against the flashless USB 2 captures, nine differed. 3418 is the only missing flashless HS reference. The prior successful samples cover 23 or 25 words. Only 1800 differed in one reference. The different 3444 value across speeds limits its usefulness as a configuration fingerprint. These are post-enumeration samples.
