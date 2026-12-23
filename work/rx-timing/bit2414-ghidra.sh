#!/bin/bash
set -eu
root=$(cd "$(dirname "$0")/../.." && pwd)
cd "$root/work/efuse-review"
export JAVA_HOME="$root/work/compare/usr/lib/jvm/java-27-openjdk"
export PATH="$JAVA_HOME/bin:$PATH"
d="$root/outputs/rx-termination"
mkdir -p "$d"
for version in 7 6 4; do
    case "$version" in
       7) ranges="$(cat "$root/work/rx-timing/bit2414-ranges"),12d58-12d5f,12aa6-12aad,8bd4-8bd9,130b0-130b7,7365-736d,12fad-12fb4,8bce-8bd3,0b32-0b45";;
       6) ranges="3bd9-3be7,3c16-3c24,12a97-12a9e,64fb-6502,3667-3688,353b-3545";;
       4) ranges="f67d-f68b,f6ba-f6c8,4dd1-4dd7,12d26-12d2d,4a8e-4aaf,49d0-49da";;
    esac
    "$root/work/compare/opt/ghidra/support/analyzeHeadless" "$PWD" EFv"$version" -process v"$version".bin -readOnly -noanalysis -scriptPath "$PWD" -postScript FuseTrace.java "$d/bit2414-v$version.txt" "$ranges" >"$d/bit2414-v$version.log" 2>&1
    grep 'Discarding changes' "$d/bit2414-v$version.log"
done
