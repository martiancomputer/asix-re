#!/bin/bash
set -euo pipefail
umask 077
cd -- "$(dirname -- "$0")"
out=$(mktemp experiment-j-XXXXXXXX.log)
printf 'Saving full trace to %s\n' "$out"
sudo python3 -I -B experiment-j.py 2>&1 | tee "$out" | grep --line-buffered -vE ' EP0 | TRACE_us '
