#!/bin/bash
set -eu
umask 077
base=$(realpath "${1:?hardware workspace}")
fw=$(cd "$(dirname "$0")/../.." && pwd)
work=$(mktemp -d "$base/work/rx-timing/ghidra-ss/ep0-XXXXXXXX")
export JAVA_HOME="$base/work/compare/usr/lib/jvm/java-27-openjdk"
export PATH="$JAVA_HOME/bin:$PATH"
dir="$fw/build/ss-recovery"
dd if="$dir/ep0-trace.offline.bin" of="$work/ep0.payload" bs=1 skip=512 count=78955 status=none
ranges='343a-344b,40eb-4102,414d-4166,8dad-8dc5,f5ef-f5f2,b4cc-b4cf,b602-b605,b677-b67a,b6b4-b6b7,8d8f-8d92,4cb8-4cbb'
"$base/work/compare/opt/ghidra/support/analyzeHeadless" "$work" Ep0Trace -import "$work/ep0.payload" -loader BinaryLoader -processor 80390:BE:24:default -noanalysis -scriptPath "$base/work/efuse-review" -postScript FuseTrace.java "$dir/ghidra-ep0.txt" "$ranges" -deleteProject >"$work/log" 2>&1
wc -l "$dir/ghidra-ep0.txt"
