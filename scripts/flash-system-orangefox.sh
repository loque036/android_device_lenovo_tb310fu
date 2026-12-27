#!/bin/bash
# Flash a LineageOS system image to the Lenovo Tab M9 (TB310FU) from OrangeFox, over adb.
#
#   usage: flash-system-orangefox.sh system.img [--wipe] [-s <adb serial>]
#
# The tablet must be in OrangeFox (the boot image from android_device_lenovo_tb310fu-ofox)
# with adb working. OrangeFox has no fastbootd, and the image does not fit in RAM, so it goes
# over in 128 MiB pieces: each piece is pushed to /tmp, written to the system partition of the
# active slot with dd, read back and checked (sha256). At the end the whole partition is checked
# against the image, then the tablet reboots.
#
# --wipe erases userdata, which is needed when coming from another ROM, or when switching
#        between the vanilla and GApps builds. It zeroes the start of the userdata partition;
#        Android then formats it on the next boot (userdata is "formattable" in the stock
#        fstab). OrangeFox has no mkfs.f2fs, so its own "Format Data" cannot do this.
#        EVERYTHING ON THE TABLET IS LOST (photos, apps, settings). The SD card is not touched.
#
# Nothing else is written: no boot, vendor, vbmeta or MediaTek partitions.
set -u
IMG=""; WIPE=0; SER=()
while [ $# -gt 0 ]; do
  case "$1" in
    --wipe) WIPE=1 ;;
    -s) SER=(-s "$2"); shift ;;
    *) IMG="$1" ;;
  esac; shift
done
[ -f "$IMG" ] || { echo "usage: $0 system.img [--wipe] [-s serial]"; exit 1; }
# Git Bash on Windows: keep paths on the tablet (/dev/block/..., /tmp/...) as they are
WIN=""; command -v cygpath >/dev/null 2>&1 && { export MSYS_NO_PATHCONV=1; WIN=1; }
A=(adb "${SER[@]}")
C=134217728   # 128 MiB

[ "$("${A[@]}" get-state 2>/dev/null)" = recovery ] || { echo "The tablet is not in recovery (OrangeFox) over adb."; exit 2; }
tab() { "${A[@]}" shell "$@" </dev/null | tr -d '\r'; }

model=$(tab getprop ro.product.device)
case "$model" in *tb310fu*|*TB310FU*) ;; *) echo "This is not a TB310FU (ro.product.device=$model)."; exit 2 ;; esac
slot=$(tab getprop ro.boot.slot_suffix); [ -n "$slot" ] || slot=_a
P=/dev/block/mapper/system$slot
PSIZE=$(tab blockdev --getsize64 $P)
SIZE=$(stat -c %s "$IMG")
echo "image: $IMG ($SIZE bytes); target: system$slot ($PSIZE bytes)"
[ -n "$PSIZE" ] && [ "$SIZE" -le "$PSIZE" ] || { echo "The image does not fit in system$slot."; exit 3; }

if [ $WIPE = 1 ]; then
  echo "--wipe: ALL DATA ON THE TABLET WILL BE ERASED after flashing. Ctrl+C within 10 s to stop."
  sleep 10
fi

H=$(sha256sum "$IMG" | cut -d' ' -f1)
N=$(( (SIZE + C - 1) / C ))
T=$(mktemp)
trap 'rm -f "$T"' EXIT
TP="$T"
if [ -n "$WIN" ]; then TP=$(cygpath -m "$T"); fi
for i in $(seq 0 $((N - 1))); do
  dd if="$IMG" of="$T" bs=$C skip=$i count=1 status=none
  CH=$(sha256sum "$T" | cut -d' ' -f1); L=$(stat -c %s "$T"); ok=0
  for try in 1 2 3; do
    "${A[@]}" push "$TP" /tmp/chunk.bin >/dev/null 2>&1 </dev/null || { echo "piece $i: push failed (try $try)"; continue; }
    tab "dd if=/tmp/chunk.bin of=$P bs=$C seek=$i count=1 conv=notrunc 2>/dev/null; rm /tmp/chunk.bin; sync"
    DH=$(tab "dd if=$P bs=$C skip=$i count=1 2>/dev/null | head -c $L | sha256sum" | cut -d' ' -f1)
    [ "$DH" = "$CH" ] && { echo "piece $((i + 1))/$N OK"; ok=1; break; }
    echo "piece $i: read-back mismatch (try $try)"
  done
  [ $ok = 1 ] || { echo "FAILED at piece $i. Nothing was rebooted; run the script again."; exit 4; }
done
DH=$(tab "head -c $SIZE $P | sha256sum" | cut -d' ' -f1)
[ "$DH" = "$H" ] || { echo "Final check FAILED: system$slot does not match the image. Run the script again."; exit 5; }
echo "system$slot verified (sha256 $H)"

if [ $WIPE = 1 ]; then
  tab "dd if=/dev/zero of=/dev/block/by-name/userdata bs=1048576 count=64 2>/dev/null; sync" \
    && echo "userdata erased; Android formats it on the first boot"
fi
"${A[@]}" reboot
echo "Rebooting. The first boot takes about 2 minutes."
