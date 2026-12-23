#!/bin/bash
set -eu
umask 077
cd -- "$(dirname -- "$0")"
out=$(mktemp ../../outputs/phy-path/volatile-XXXXXXXX.jsonl)
printf 'Saving PORTSC and device trace to %s\n' "$out"
rc=0
sudo python3 -I -B volatile.py --run >"$out" || rc=$?
python3 -I -B summarize.py "$out"
exit "$rc"
