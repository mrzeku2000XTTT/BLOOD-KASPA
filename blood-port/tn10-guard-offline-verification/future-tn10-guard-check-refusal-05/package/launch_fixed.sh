#!/bin/sh
# Future root serial authorization only. No retry issued by this package.
set -eu
W="$1"; CAP="$2"; OUTER="$3"; PHASE="$4"; SECONDS_LIMIT="$5"
case "$CAP" in /tmp/tn10-guard-*) ;; *) exit 41;; esac
test -d "$CAP"; test -z "$(ls -A "$CAP")"
test "$(readlink /proc/self/ns/net)" != "$OUTER"
mount -t tmpfs -o size=256m,nosuid,nodev,mode=700 tmpfs "$CAP"
mount -o remount,bind,ro /tmp
mount -o remount,bind,ro "$W"
mount -o remount,bind,ro /workspace/shared
findmnt -T "$CAP" -no FSTYPE,OPTIONS
exec python3 -B "$W/future-tn10-guard-check-refusal-05/package/run_fixed.py" "$W" "$CAP" "$OUTER" "$PHASE" "$SECONDS_LIMIT"
