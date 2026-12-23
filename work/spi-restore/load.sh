#!/usr/bin/env bash
set -euo pipefail
port=1-1
dev=/sys/bus/usb/devices/$port
state(){
  [[ "$(cat "$dev/idVendor" 2>/dev/null)" == "$1" && "$(cat "$dev/idProduct" 2>/dev/null)" == "$2" ]]
}
await_usb(){
 for i in {1..80};do
   if state "$1" "$2" && test -w "$(printf '/dev/bus/usb/001/%03d' "$(cat "$dev/devnum")")"; then sleep 0.6; return; fi
   sleep .15
 done
 echo "Device unavailable or no access for $1 $2"; return 1
}
dfu(){
 local name="$1";shift
 dfu-util -p "$port" "$@" >"build/$name.log" 2>&1 || { tail -5 "build/$name.log" | cut -c1-160; return 1; }
}
app=build/bridge.bin
saved="$HOME/local/Recovery-D44/stm32-bridge/backup/verify-1797935396.bin"
bytes=$(stat -c%s "$app")
test "$bytes" -le 16384
test ! -e build/before.bin
state 1209 0001
test "$(cat "$dev/bcdDevice")" = 0103
test "$(cat "$dev/product")" = 'F401 SPI NOR Programmer'
dfu detach -d 1209:0001 -e
await_usb 0483 df11
dfu before -d 0483:df11 -a 0 -s 0x08000000:262144 -U build/before.bin
cmp build/before.bin "$saved"
echo "Pre-update STM32 matches known 1.03 readback"
dfu install -d 0483:df11 -a 0 -s 0x08000000:leave -D "$app"
await_usb 1209 0001
test "$(cat "$dev/bcdDevice")" = 0104
dfu detach2 -d 1209:0001 -e
await_usb 0483 df11
dfu verify -d 0483:df11 -a 0 -s 0x08000000:262144:leave -U build/after.bin
await_usb 1209 0001
cmp -n "$bytes" "$app" build/after.bin
cmp -i 16384 build/before.bin build/after.bin
echo 'Verified STM32 1.04, upper flash sectors unchanged'
