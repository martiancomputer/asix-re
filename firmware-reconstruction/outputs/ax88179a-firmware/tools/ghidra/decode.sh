#!/bin/bash
set -eu
umask 077
hw=${1:?hardware workspace}
here=$(cd "$(dirname "$0")" && pwd)
fw=$(cd "$here/../.." && pwd)
spi=$(realpath "$fw/../../work/spi-clone")
export JAVA_HOME="$hw/work/compare/usr/lib/jvm/java-27-openjdk"
export PATH="$JAVA_HOME/bin:$PATH"
cmp "$spi/r4-payload.bin" "$hw/work/compare/v7.bin"
"$hw/work/compare/opt/ghidra/support/analyzeHeadless" "$spi" SpiClone -process r4-payload.bin -readOnly -noanalysis -scriptPath "$here" -postScript DecodeR4.java "$fw/research/r4/candidates.tsv" >"$hw/outputs/rx-termination/refitted/decode-ghidra.log" 2>&1
wc -l "$fw/research/r4/candidates.tsv"
