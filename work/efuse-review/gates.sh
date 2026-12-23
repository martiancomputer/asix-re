set -eu
root=$PWD
cd work/efuse-review
export JAVA_HOME="$root/work/compare/usr/lib/jvm/java-27-openjdk"
export PATH="$JAVA_HOME/bin:$PATH"
"$root/work/compare/opt/ghidra/support/analyzeHeadless" "$PWD" EFv7 -process v7.bin -readOnly -noanalysis -scriptPath "$PWD" -postScript FuseTrace.java "$root/outputs/efuse-review/gates.txt" "$(cat gates-ranges)" >gates.log 2>&1
tail -5 gates.log
