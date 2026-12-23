#!/bin/bash
set -eu
cd "$(dirname "$0")/../.."
fw="${1:?provide the ax88179a-firmware checkout}"
spi=$(realpath "$fw/../../work/spi-clone")
cmp "$spi/r4-payload.bin" work/compare/v7.bin
python3 work/ss-effects/collect.py "$fw"
export JAVA_HOME="$PWD/work/compare/usr/lib/jvm/java-27-openjdk"
export PATH="$JAVA_HOME/bin:$PATH"
work/compare/opt/ghidra/support/analyzeHeadless "$spi" SpiClone -process r4-payload.bin -readOnly -noanalysis -scriptPath "$PWD/work/ss-effects" -postScript EffectPath.java "$PWD/outputs/ss-effects/offsets.txt" "$PWD/outputs/ss-effects/ghidra.tsv"
d="$PWD/outputs/ss-effects"
runner="$PWD/work/compare/opt/ghidra/support/analyzeHeadless"
cd work/efuse-review
for n in 4 6;do
 if [ "$n" = 4 ];then
  r='f644-f651,f6e6-f70b,f811-f81d,f7ef-f7f9,4ab1-4b5e,a790-a846,4ce3-4cf4,b540-b55a'
 else
  r='3b9e-3bad,3c42-3c67,12bfe-12c0a,12b2d-12b37,61b9-6266,a138-a1f2,f743-f75e'
 fi
 "$runner" "$PWD" EFv$n -process v$n.bin -readOnly -noanalysis -scriptPath "$PWD" -postScript FuseTrace.java "$d/v$n.txt" "$r"
done
