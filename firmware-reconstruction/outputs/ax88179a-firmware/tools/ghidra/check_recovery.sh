#!/bin/bash
set -eu
umask 077
base=$(realpath "${1:?hardware workspace}")
fw=$(cd "$(dirname "$0")/../.." && pwd)
work=$(mktemp -d "$base/work/rx-timing/ghidra-ss/recovery-XXXXXXXX")
export JAVA_HOME="$base/work/compare/usr/lib/jvm/java-27-openjdk"
export PATH="$JAVA_HOME/bin:$PATH"
dir="$fw/build/ss-recovery"
ranges=$(python3 -B -c 'import sys,json; x=json.load(open(sys.argv[1]))[-1]["regions"]; print(",".join(f"{i}-{int(i,16)+n:x}" for i,n in x.items()))' "$dir/manifest.json")
for variant in observe once; do
 dd if="$dir/$variant.offline.bin" of="$work/$variant.payload" bs=1 skip=512 count=78955 status=none
 "$base/work/compare/opt/ghidra/support/analyzeHeadless" "$work" SSCheck -import "$work/$variant.payload" -loader BinaryLoader -processor 80390:BE:24:default -noanalysis -scriptPath "$base/work/efuse-review" -postScript FuseTrace.java "$dir/ghidra-$variant.txt" "$ranges" -deleteProject >"$work/log-$variant" 2>&1
 grep -E 'unresolved|CODE:009136|CODE:008d7e|CODE:008db3' "$dir/ghidra-$variant.txt"
done
