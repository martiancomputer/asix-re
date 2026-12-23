#!/bin/bash
set -eu
cd "$(dirname "$0")/../.."
fw=$(realpath "${1:?R4 checkout}")
spi=$(realpath "$fw/../../work/spi-clone")
cmp "$spi/r4-payload.bin" work/compare/v7.bin
export JAVA_HOME="$PWD/work/compare/usr/lib/jvm/java-27-openjdk"
export PATH="$JAVA_HOME/bin:$PATH"
work/compare/opt/ghidra/support/analyzeHeadless "$spi" SpiClone -process r4-payload.bin -readOnly -noanalysis -scriptPath "$fw/tools/ghidra" -postScript DecodeR4.java "$PWD/outputs/core/flat.tsv"
