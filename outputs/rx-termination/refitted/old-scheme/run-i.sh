#!/bin/bash
set -euo pipefail
umask 077
cd -- "$(dirname -- "$0")"
out=$(mktemp experiment-i-XXXXXXXX.log)
printf 'Saving full trace to %s\n' "$out"
sudo python3 -I -B experiment-i.py 2>&1 | tee "$out" | grep --line-buffered -vE ' EP0 | TRACE_us '
