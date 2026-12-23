set -eu
root=$PWD
cd work/efuse-review
export JAVA_HOME="$root/work/compare/usr/lib/jvm/java-27-openjdk"
export PATH="$JAVA_HOME/bin:$PATH"
for n in 7 4 6;do
case "$n" in
7) ranges='3e9e-3f23,845c-8476,7451-74c4,74c4-75fa,75fa-7679,7ad0-7b10,7ab1-7ab8,78cd-78e2,7ba7-7bd4,12862-1288f,4d29-4d52,13296-1329e,8552-858e,8abb-8ac5,1335b-13363,1132e-11363,11575-1157c,4665-46d1,8e08-8e50,9233-9262,7b3c-7b9f,2c9c-2d03,12dc5-12dd1,128cf-128db,1059f-1060f,12d58-12d5f,12aa6-12aad,130b0-130b7,12fad-12fb4,8bce-8bd9,7365-736d,0b32-0b58,5744-5764,5729-573f,8d4d-8d81,91b2-91b9,4534-4541,90bb-90e6,2d03-2d0b,8a90-8a9e,0af1-0afe,0b90-0bb4,2e03-2e12,12af5-12b02,131cc-131d5,7bdd-7be8,13095-1309f,1315d-13164,cf14-cf1b,12763-1276a,13303-1330b,130a9-130af,12fbd-12fc7,12e1e-12e2b,132fb-13303,11ee5-11eef,11f16-11f21,6ac9-6ad4,6bfb-6c03,7c1c-7c23,9a00-9a0b,4d88-4d8f,109bf-109db,8c67-8cb6,4785-47cb,12b49-12b5b,3556-35f1,9016-9068,8ffd-9016';;
4) ranges='3734-3746,74ea-7504,6531-6547,65ad-66aa,6a68-6aa8,6ccb-6cd4,7d49-7d80,8f17-8f4a,8460-8471,b53c-b574,69bd-69d2,66ef-675b,11c1b-11c26';;
6) ranges='4e12-4e24,8c01-8c1b,7c51-7c67,74a9-759e,75aa-75bc,3151-3183,9bdd-9c1a,1317c-13184,a27a-a284,f73f-f774,b984-b9c4,3d2b-3d98,7428-7433';;
esac
"$root/work/compare/opt/ghidra/support/analyzeHeadless" "$PWD" EFv$n -process v$n.bin -readOnly -noanalysis -scriptPath "$PWD" -postScript FuseTrace.java "$root/outputs/efuse-review/analog-v$n.txt" "$ranges" >analog-v$n.log 2>&1
tail -1 analog-v$n.log
done
