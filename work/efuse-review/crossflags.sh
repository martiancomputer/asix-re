set -eu
root=$PWD
cd work/efuse-review
export JAVA_HOME="$root/work/compare/usr/lib/jvm/java-27-openjdk"
export PATH="$JAVA_HOME/bin:$PATH"
for n in 4 6;do
 if test "$n" = 4; then ranges='b53c-b574,47f3-4827,8efc-8f08,8f80-8fa0,b01d-b040'; else ranges='f73f-f775,f986-f98d,5f15-5f49,3132-313e,31bc-31de,b3c5-b3e8';fi
 "$root/work/compare/opt/ghidra/support/analyzeHeadless" "$PWD" EFv$n -process v$n.bin -readOnly -noanalysis -scriptPath "$PWD" -postScript FuseTrace.java "$root/outputs/efuse-review/flags-v$n.txt" "$ranges" >flags-v$n.log 2>&1
 tail -1 flags-v$n.log
done
