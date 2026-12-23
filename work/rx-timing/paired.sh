#!/usr/bin/env bash
# Only the passive debugfs reader needs root.
set -euo pipefail
umask 077
cd "$(dirname "$0")"
if (( EUID == 0 )); then echo 'Run without sudo. Only the port reader requires it.' >&2; exit 2; fi
base=../../outputs/rx-timing/xhci-check
mkdir -p "$base"
python3 -B aligned.py --check
sudo -v
folder=$(mktemp -d "$base/session-XXXXXXXX")
echo "Saving in outputs/rx-timing/xhci-check/${folder##*/}"
python3 -B -u aligned.py --sync "$folder" &
worker=$!
cleanup() {
    kill -TERM "$worker" 2>/dev/null || true
    wait "$worker" 2>/dev/null || true
}
trap cleanup EXIT
sudo -n /usr/bin/python3 -I -S host_port.py --paired | tee "$folder/host.log" | awk '$1!="tick" {print; fflush()}'
status=0
wait "$worker" || status=$?
trap - EXIT
python3 -B correlate.py "$folder" --host-only > "$folder/host-summary.json"
if (( status )); then
    echo 'Worker stopped. Raw files and host summary retained. No complete paired report.' >&2
    exit "$status"
fi
python3 -B correlate.py "$folder" > "$folder/paired.tmp"
mv "$folder/paired.tmp" "$folder/paired.json"
cat "$folder/paired.json"
