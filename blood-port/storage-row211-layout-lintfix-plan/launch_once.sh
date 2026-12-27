#!/bin/sh
# FUTURE RUN ONLY after parent explicitly authorizes sole compiler/stage.
set -eu
W="$1"; CAP="$2"; OUTER="$3"
# The outer caller supplies one fresh empty /tmp mountpoint, in its own
# fresh user+mount+net+PID namespace. No old cache/DB path is a target.
test "$CAP" != /tmp
case "$CAP" in /tmp/row211-layout-*) ;; *) exit 41;; esac
test -d "$CAP"; test -z "$(ls -A "$CAP")"
mount -t tmpfs -o size=512m,nosuid,nodev,mode=700 tmpfs "$CAP"
mount -o remount,bind,ro /tmp
mount -o remount,bind,ro "$W"
mount -o remount,bind,ro /workspace/shared
findmnt -T "$CAP" -no FSTYPE,OPTIONS
exec python3 -B "$W/storage-row211-layout-lintfix-plan-11/package/run_once.py" "$W" "$CAP" "$OUTER"
