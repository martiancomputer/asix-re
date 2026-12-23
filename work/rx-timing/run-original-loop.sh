#!/bin/bash
set -euo pipefail
umask 077
cd -- "$(dirname -- "$0")"
trace=$(mktemp ../../outputs/rx-termination/original-loop-XXXXXXXX.jsonl)
printf 'Saving %s\n' "$trace"
sudo python3 -I -B original_loop.py --run > "$trace"
