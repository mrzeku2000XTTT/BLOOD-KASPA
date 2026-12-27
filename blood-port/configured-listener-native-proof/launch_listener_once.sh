#!/bin/sh
set -eu
W="$1"; CAP="$2"; OUTER="$3"
mount -t tmpfs -o size=700m,nosuid,nodev,mode=700 tmpfs "$CAP"
mount -o remount,bind,ro /tmp
mount -o remount,bind,ro "$W"
mount -o remount,bind,ro /workspace/shared
findmnt -T "$CAP" -no FSTYPE,OPTIONS
exec python3 -B "$W/configured-listener-native-proof-20261227/run_listener_once.py" "$W" "$CAP" "$OUTER"
