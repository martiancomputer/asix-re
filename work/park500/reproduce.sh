#!/bin/bash
set -euo pipefail
umask 077
cd "$(dirname "$0")/../.."
fw=$(realpath "${1:?path to ax88179a-firmware checkout}")
mkdir -p outputs/park500
bash work/park500/ghidra-clock.sh "$fw"
python3 -B work/park500/evidence.py
python3 -B work/park500/build.py "$fw"
bash work/park500/decode.sh
python3 -B work/park500/verify.py | tee outputs/park500/tests.txt
