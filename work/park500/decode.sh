#!/bin/bash
set -eu
umask 077
cd "$(dirname "$0")/../.."
out="$PWD/outputs/park500"
export JAVA_HOME="$PWD/work/compare/usr/lib/jvm/java-27-openjdk"
export PATH="$JAVA_HOME/bin:$PATH"
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
ranges=$(python3 -c 'import json,sys;print(",".join(f"{k}-{int(k,16)+v:x}" for k,v in json.load(open(sys.argv[1]))["park"]["sections"].items()))' "$out/manifest.json")
for variant in park delay; do
 dd if="$out/${variant}500.offline.bin" of="$work/$variant.payload" bs=1 skip=512 count=78955 status=none
 work/compare/opt/ghidra/support/analyzeHeadless "$work" P500 -import "$work/$variant.payload" -loader BinaryLoader -processor 80390:BE:24:default -noanalysis -scriptPath "$PWD/work/efuse-review" -postScript FuseTrace.java "$work/listing" "$ranges" -deleteProject >"$work/log" 2>&1 || { tail -10 "$work/log"; exit 1; }
 grep -q 'CODE:003f20' "$work/listing"
 if grep -q 'unresolved' "$work/listing";then exit 1;fi
 cp "$work/listing" "$out/$variant.ghidra"
 sha256sum <"$out/${variant}500.offline.bin" |cut -c1-64 >"$out/$variant.sha256"
 echo "$variant decoded"
done
