set -eu
root=$PWD
cd work/efuse-review
export JAVA_HOME="$root/work/compare/usr/lib/jvm/java-27-openjdk"
export PATH="$JAVA_HOME/bin:$PATH"
"$root/work/compare/opt/ghidra/support/analyzeHeadless" "$PWD" EF"$1" -import "$root/work/compare/$1.bin" -overwrite -loader BinaryLoader -processor 80390:BE:24:default -noanalysis -scriptPath "$PWD" -postScript FuseTrace.java "$root/outputs/efuse-review/$1.txt" "$2" >"$1".log 2>&1
tail -4 "$1".log
