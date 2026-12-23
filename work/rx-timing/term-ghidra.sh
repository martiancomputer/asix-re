#!/bin/bash
set -eu
root=$(cd "$(dirname "$0")/../.." && pwd)
cd "$root/work/efuse-review"
export JAVA_HOME="$root/work/compare/usr/lib/jvm/java-27-openjdk"
export PATH="$JAVA_HOME/bin:$PATH"
d="$root/outputs/rx-termination"
mkdir -p "$d"
"$root/work/compare/opt/ghidra/support/analyzeHeadless" "$PWD" EFv7 -process v7.bin -readOnly -noanalysis -scriptPath "$PWD" -postScript FuseTrace.java "$d/term-v7.txt" "$(cat "$root/work/rx-timing/term-ranges")" >"$d/ghidra.log" 2>&1
tail -5 "$d/ghidra.log"
