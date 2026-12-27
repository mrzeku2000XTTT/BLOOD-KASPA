#!/bin/sh
# Explicit future serial compile authorization required.
set -eu
W="$1"; CAP="$2"; OUTER="$3"
case "$CAP" in /tmp/row211-depth-serde-*) ;; *) exit 41;; esac
test -d "$CAP"; test -z "$(ls -A "$CAP")"
mount -t tmpfs -o size=128m,nosuid,nodev,mode=700 tmpfs "$CAP"
mount -o remount,bind,ro /tmp
mount -o remount,bind,ro "$W"
mount -o remount,bind,ro /workspace/shared
findmnt -T "$CAP" -no FSTYPE,OPTIONS
exec python3 -B "$W/storage-row211-depth-nondaa-serde-plan-13/package/run_once.py" "$W" "$CAP" "$OUTER"
