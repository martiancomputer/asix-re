# AX88179A — R4 controller reconstruction

## Scope and reproduction

The payload is v1.0.7 R4, SHA-256 in tests.txt. All locations below are hexadecimal payload offsets unless otherwise indicated. The existing SpiClone project was used with readOnly and noanalysis. The script re-decodes 2D1F in the disposable session because the saved listing overlapped its instruction start. The payload bytes match the local reference. The external image and the internal ROM are different sources of evidence.

From the workspace root, run these commands for offline verification. The snapshot utility is separate and only issues vendor IN register requests to an already configured device.

    bash work/phy-path/extract.sh "$FW_CHECKOUT"
    python3 -B work/phy-path/verify.py
    python3 -B work/phy-path/compare.py

The C file reconstructs the controller bus effects of 9074 through the instruction before 90B3 on the D4=1 path. It has no hardware backend. replay.py runs the original payload instructions through a local extension of the existing interpreter. The peripheral bus, speed input, timers and diagnostic logging are substituted in memory. The tests include immediate match and simulated expiry on mismatch. CPU timing, write-one-to-clear effects, interrupt execution, analog settling and internal ROM instructions are outside the model. startup.csv contains illustrative inputs. Only the 29 address positions beginning at 3404 before the speed read were compared with the stitched D36/37/38 series from different boots. live.json contains actual read-only samples.

## Reset, selectors and trims

* 3EA1 → 4D8F supplies 2 and 2 to 4D93. The alternate selector writer 545E uses E5 for the byte and E4 for the selector. The early sequence writes alternate 0A=5F, primary 4E=02, primary 4C=02, alternate 0A=0F. Do not confuse the alternate and primary buses.
* 3EA4 → 7C23 uses the low two bits of PBUS 18C8. The recorded 11171F03 selects 7C91 and D4=1. 3EA7 → 845C uses 7AD0 and conditionally 74CD. For the recorded factory branch, 4D2D reads primary selector 37 and clears masks 04 and 08 in sequence. 0304 then 0910, 0914, 0B00, 0B1C are alternate-bank trim writes. See ../efuse-review/ANALOG.md for the word masks.
* 3EAA → 112E1 initializes the configuration. 3EAD → 7451 overwrites alternate-bank 0B1C with 7245E900. 749C → 12EFE writes primary 24=0. 74A1 reads BE, 74AA writes BE AND 7F. D25 recorded 1A before and after. 74B7 passes 86, 0027 and 0053 to 61C7, a separate helper. 74C1 writes primary 0E=41.
* Primary 2531 chooses B6 and reads B7. 203B writes B7 then B6. When XRAM 740 equals 2, it first polls selector 25 bits 1:0 up to 500 iterations. It still writes on expiry. This loop is separate from the 2414 count. The logged D25 startup had no such timeout.
* 3EF5 → 854F loads records. The 8552 path can program alternate-bank 09DC. 8738–8761 writes F4–F7 from 1667,1666,1669,1668. 8769–8775 updates 03. 8918–892B copies 1678/79 to A5/A6. No electrical label is inferred from selector numbers.

## Controller sequence

1. 3F20 → C342 → 9074 enters 4541. Clear 3E00 bit 0, OR 06000000, clear 3E08 bit 0, clear 3E50 mask 87 and, on D4, clear 3E30 mask 07.
2. 3556 compares 3E10 bit 10. Check 3E14 bit 0 if 3E50 bit 1 is clear. Check 3E10 bit 16 if 3E30 bit 1 is clear. 8FFD writes 3E98=1 then 0, repeats 3556 and checks 3E10 bits 2 and 3. Mismatch routes to E21–E25 diagnostic paths. These converge on startup after the diagnostic helpers return. No lock bit is proven.
3. 90E6 → 8AE8 programs 3404 and 3444. 1030 and 1034 receive OR 00100010. D4 selects 260C and 2610 preparation, then 9136 stages mask 1, 9139 calls 90BB, 90C5 reads and ORs 241C and 90E3 tails into 2C9C. The D4=0 branch jumps over this write. D43 measured 0→1 with 2534 moving 1→5→6. D45 recorded 5/6 enabled, 1 disabled, 5/6 re-enabled. This identifies a digital trigger, not an individual analog termination control.
4. 9143 stages zero to 1800. Then 3404 OR 21, 3414 OR 400, 2410 clear 04, 180C OR 00400000 and 1C84 clear 03. Thus the explicit 2410 bit clear occurs AFTER gate assertion. 9080 tests flag 1677 bit 7 for six status writes. 109BF programs 1008. 929F installs masks 3418=3B7 and 253C=7FFFF and writes 1850=1. 92A7 reads 1800 for packet sizing. 109DB reads its low three bits again and sets bit 1 of 3E30 for speed 1 or 3, or of 3E50 for 4 or 5.
5. 3418 AND 341C bit 2 feeds 8D24. Default 1670=0 blocks the local 8D6A pulse regardless of previous class. 253C AND 2540 bit 16 feeds 463A. With the other path guards satisfied, default 1677=81 selects re-entry through 46C8 → C340 → 9074 and skips the shorter 46F4 pulse. The short pulse in experiment K is therefore conditional. 33F0/342F use OR 07000000 on 2414. No direct low-byte counter increment or comparison with eight was found on these paths.

## Configuration difference

For a starting 3404 of F1, 1674 bit 4 selects 04F1 and 3444=FDF0 or 61F1 and 3444=0. The packed nibbles are (167A & F)<<12, (167B & F)<<8 and (167C & F)<<4. Bits 2 and 3 of 1674 feed bits 8 and 9 of 2610. A5 and A6 go to 260C bytes 0 and 2 only if both are nonzero. The original R4 defaults are 61,00,00. The flashless tuple matches an R4-equivalent 7D,7F,7F. 32 different flag bytes yield the same three flag-dependent results. This does not recover ROM XRAM or show that the settings cause failure. In particular the archived successful flashless capture also has 260C=007F007F and 2610=300. See ../rx-termination/speed-comparison.csv.

## Separate U2 discrepancy

The CC0F table maps request 03 to CC31 → BAD5. Device recipient and 0772=1 allow BB21 to test selector 31 (U2 enable). BB81 tests A6, but BB88 reads A5 before calling 9203. In contrast 911E reads A6 for the same helper. With unequal nonzero bytes, offline execution changes 260C's high field to the low-field value. This appears inconsistent. The local path is bypassed for 0772=2, and equal values obscure the difference. Do not treat this as an explanation of a failure before SuperSpeed.
