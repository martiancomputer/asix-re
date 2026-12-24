#!/bin/bash
set -eu
cd "$(dirname "$0")/../.."
b=$(realpath "$1")
o="$PWD/outputs/ss-v9"
: "${JAVA_HOME:?Set JAVA_HOME to a JDK supported by Ghidra}"
export PATH="$JAVA_HOME/bin:$PATH"
work=$(mktemp -d)
dd if="$b/ss9.offline.bin" of="$work/ss9.payload" bs=1 skip=512 count=78955 status=none
awk '{print $1}' "$b/ss9.lst" >"$o/offsets"
"${GHIDRA_HEADLESS:-analyzeHeadless}" "$work" SS9 -import "$work/ss9.payload" -loader BinaryLoader -processor 80390:BE:24:default -noanalysis -scriptPath "$PWD/work/ss-effects" -postScript EffectPath.java "$o/offsets" "$o/decode.tsv" -deleteProject >"$o/ghidra.log" 2>&1
python3 -B - "$b" "$o" <<'PY'
from pathlib import Path
import re,sys
b,o=map(Path,sys.argv[1:])
def norm(s):return re.sub('0x[0-9a-f]+',lambda m:hex(int(m[0],16)),s).replace('0xe0','A')
g={p:(int(n),norm(t)) for p,n,t in (s.split('\t') for s in (o/'decode.tsv').read_text().splitlines())}
for line in (b/'ss9.lst').read_text().splitlines():
 p,blob,op=line.split(None,2)
 assert g[p]==(len(bytes.fromhex(blob)),norm(op)),(p,g[p],op)
print('PASS Ghidra all instructions',len(g))
(o/'decoded.sha256').write_text(__import__('hashlib').sha256((b/'ss9.offline.bin').read_bytes()).hexdigest()+'\n')
PY
