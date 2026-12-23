#!/bin/bash
set -eu
cd "$(dirname "$0")/../.."
fw="${1:?provide the ax88179a-firmware checkout}"
spi=$(realpath "$fw/../../work/spi-clone")
cmp "$spi/r4-payload.bin" work/compare/v7.bin
python3 work/phy-path/select_offsets.py "$fw"
export JAVA_HOME="$PWD/work/compare/usr/lib/jvm/java-27-openjdk"
export PATH="$JAVA_HOME/bin:$PATH"
work/compare/opt/ghidra/support/analyzeHeadless "$spi" SpiClone -process r4-payload.bin -readOnly -noanalysis -scriptPath "$PWD/work/phy-path" -postScript StartupPath.java "$PWD/outputs/phy-path/offsets.txt" "$PWD/outputs/phy-path/ghidra.tsv"
