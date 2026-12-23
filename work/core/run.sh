#!/bin/bash
set -euo pipefail
umask 077
cd "$(dirname "$0")/../.."
d=$PWD/outputs/core
mkdir -p "$d"
fw=$(realpath "${1:?supply the recovered firmware checkout path}")
bash work/core/decode.sh "$fw"
cd work/core
python3 -B check_cpu.py "$fw" |tee "$d/cpu-tests.txt"
python3 -B cross.py
python3 -B validation.py |tee "$d/replay-tests.txt"
python3 -B stress.py |tee "$d/stress-tests.txt"
python3 -B readback.py >"$d/readback.txt"
tail -1 "$d/readback.txt"
