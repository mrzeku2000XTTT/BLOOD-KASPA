#!/bin/bash
# SOURCE ONLY. Must never be executed until architect grants this specific serial slot.
# W, exact pinned blood-port source location, exact pinned Rust reference, explicit approval token.
set -euo pipefail
[ "$#" = 4 ] && [ "$4" = "--serial-test-slot-approved" ] || { echo 'No serial test slot authorization'; exit 2; }
W=$(realpath "$1"); BP=$(realpath "$2"); RUST=$(realpath "$3")
OUTER=$(readlink /proc/self/ns/net); CAP=/tmp/blood-notify-pure-serial-$(date +%s%N)
# Existing prior artifacts/logs must remain immutable. One fresh tiny scratch.
LOG="$W/notify-rootless-pure-gate-20261227/observed-pure-serial.log"
[ ! -e "$LOG" ] || { echo 'Prior receipt exists; no retry'; exit 2; }
mkdir "$CAP"
PURE_GATE_OUTER_NETNS="$OUTER" unshare --user --map-root-user --mount --net --pid --fork --kill-child=KILL \
 sh -ceu 'mount -t tmpfs -o size=256m,nosuid,nodev,mode=700 tmpfs "$2"; mount -o remount,bind,ro /tmp; mount -o remount,bind,ro "$1"; mount -o remount,bind,ro /workspace/shared; exec python3 -B "$1/notify-rootless-pure-gate-20261227/run_pure_gate.py" "$1" "$2" "$3" "$4" --serial-test-slot-approved' sh "$W" "$CAP" "$BP" "$RUST" | tee "$LOG"
