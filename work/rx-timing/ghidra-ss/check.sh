#!/bin/bash
set -eu
umask 077
base=$(cd "$(dirname "$0")/../../.." && pwd)
fw=${1:?firmware-source}
work=$(mktemp -d "$base/work/rx-timing/ghidra-ss/run-XXXXXXXX")
export JAVA_HOME="$base/work/compare/usr/lib/jvm/java-27-openjdk"
export PATH="$JAVA_HOME/bin:$PATH"
dir="$fw/build/ss-init"
dd if="$dir/both.bin" of="$work/both.payload" bs=1 skip=512 count=78955 status=none
ranges=$(python3 -B -c 'import sys,json; x=json.load(open(sys.argv[1]))[-1]["sections"]; print(",".join(f"{i}-{int(i,16)+n:x}" for i,n in x.items()))' "$dir/manifest.json")
"$base/work/compare/opt/ghidra/support/analyzeHeadless" "$work" SSCheck -import "$work/both.payload" -loader BinaryLoader -processor 80390:BE:24:default -noanalysis -scriptPath "$base/work/efuse-review" -postScript FuseTrace.java "$dir/ghidra-both.txt" "$ranges" -deleteProject >"$work/log" 2>&1
grep -E 'unresolved|CODE:007454|CODE:013360|CODE:009139|CODE:00857' "$dir/ghidra-both.txt"
