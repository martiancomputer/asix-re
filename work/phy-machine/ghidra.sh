#!/bin/bash
set -eu
cd "$(dirname "$0")/../.."
fw=$(realpath "${1:?supply recovered firmware checkout}")
spi=$(realpath "$fw/../../work/spi-clone")
cmp "$spi/r4-payload.bin" work/compare/v7.bin
d="$PWD/outputs/phy-machine"
mkdir -p "$d"
export JAVA_HOME="$PWD/work/compare/usr/lib/jvm/java-27-openjdk"
export PATH="$JAVA_HOME/bin:$PATH"
python3 - "$fw" <<'PY'
from pathlib import Path
import csv,sys
s=Path(sys.argv[1])/'research/r4'
ranges='1979-1db7 4785-47cd 8c2e-8ccf 12a57-12a68 12b49-12b5b 1270d-12890 64d1-64de 6469-64bd 6ad6-6adb 6c7b-6e9c 11f76-11fa1 93bf-93da 934e-93bf 94f4-953c 12dac-12db5 1324d-13256 128bc-128db 13133-1313a 12d6e-12d79 9233-9288 a324-a35e 4541-457b 8f20-91c1 35e8-3647 3556-35e8 7ba7-7bd4 75fa-766e 8d24-8d92 4620-470c 33a8-34df 10950-1098e 109bf-10a0b 3f03-3f23 41a1-41b8 7c4c-7c67 4d52-4d70 4a49-4a6e 12c85-12c90 2c9c-2d0b 7b3c-7b9f 12dc5-12dd2 8f2c-8fd6 45b0-45b5 91c1-9233 12f23-12f2e 133bb-133cb 12e93-12e9f 66b1-6702 6550-6560 12c74-12c85 12314-1233b 12cd7-12ce0 7b10-7b1e 8bf1-8c2e 110a0-1110e 42b8-42f6 3350-33a8'
ranges=[tuple(int(t,16) for t in p.split('-'))for p in ranges.split()]
rom=Path('work/compare/v7.bin').read_bytes()
with open('outputs/phy-machine/offsets.txt','w') as o:
 for r in csv.DictReader((s/'instructions.csv').open()):
    pc=int(r['pc'],16);b=bytes.fromhex(r['bytes']);assert rom[pc:pc+len(b)]==b
    if any(a<=pc<z for a,z in ranges):print(r['pc'],file=o)
PY
work/compare/opt/ghidra/support/analyzeHeadless "$spi" SpiClone -process r4-payload.bin -readOnly -noanalysis -scriptPath "$PWD/work/por" -postScript PorPath.java "$d/offsets.txt" "$d/ghidra.tsv"
