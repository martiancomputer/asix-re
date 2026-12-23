#!/bin/bash
set -eu
cd "$(dirname "$0")/../.."
fw="${1:?provide the ax88179a-firmware checkout}"
spi=$(realpath "$fw/../../work/spi-clone")
cmp "$spi/r4-payload.bin" work/compare/v7.bin
python3 work/por/collect.py "$fw"
export JAVA_HOME="$PWD/work/compare/usr/lib/jvm/java-27-openjdk"
export PATH="$JAVA_HOME/bin:$PATH"
work/compare/opt/ghidra/support/analyzeHeadless "$spi" SpiClone -process r4-payload.bin -readOnly -noanalysis -scriptPath "$PWD/work/por" -postScript PorPath.java "$PWD/outputs/por/offsets.txt" "$PWD/outputs/por/ghidra.tsv"
d="$PWD/outputs/por";runner="$PWD/work/compare/opt/ghidra/support/analyzeHeadless"
cd work/efuse-review
for n in 4 6;do
 if [ "$n" = 4 ];then
  r='379f-37bf,6d3b-6d4d,8c93-8cd0,8cd0-8d24,6713-6739'
 else
  r='4e76-4e96,8472-8484,51fd-523a,a3b9-a40c,3d6d-3d93'
 fi
 "$runner" "$PWD" EFv$n -process v$n.bin -readOnly -noanalysis -scriptPath "$PWD" -postScript FuseTrace.java "$d/v$n.txt" "$r"
done
