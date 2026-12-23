#!/bin/bash
set -eu
umask 077
fw=$(cd "$(dirname "$0")/../.." && pwd)
dir="$fw/build/ss-v2"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
ranges=$(python3 -B -c 'import sys,json; x=json.load(open(sys.argv[1]))[-1]["regions"]; print(",".join(f"{i}-{int(i,16)+n:x}" for i,n in x.items()))' "$dir/manifest.json")
for variant in observe once; do
 dd if="$dir/$variant.offline.bin" of="$work/$variant.payload" bs=1 skip=512 count=78955 status=none
 "${GHIDRA_HEADLESS:-analyzeHeadless}" "$work" SSCheck -import "$work/$variant.payload" -loader BinaryLoader -processor 80390:BE:24:default -noanalysis -scriptPath "$fw/tools/ghidra" -postScript FuseTrace.java "$work/listing" "$ranges" -deleteProject >"$work/log" 2>&1 || { tail -15 "$work/log"; exit 1; }
 grep -q 'CODE:008ffd' "$work/listing"
 if grep -q 'unresolved' "$work/listing"; then exit 1; fi
 mv "$work/listing" "$dir/ghidra-$variant.txt"
 sha256sum <"$dir/$variant.offline.bin" | cut -c1-64 >"$dir/ghidra-$variant.sha256"
 echo "$variant decoded"
done
