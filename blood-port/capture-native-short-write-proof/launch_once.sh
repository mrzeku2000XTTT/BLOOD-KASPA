#!/bin/sh
set -eu
W="$1"; CAP="$2"; OUTNET="$3"; OUTUSER="$4"; OUTMNT="$5"; OUTPID="$6"
mount -t tmpfs -o size=256m,nosuid,nodev,mode=700 tmpfs "$CAP"
mount -o remount,bind,ro /tmp
mount -o remount,bind,ro "$W"
mount -o remount,bind,ro /workspace/shared
# This is a new isolated net namespace, checked BEFORE bringing up loopback.
test "$(readlink /proc/self/ns/net)" != "$OUTNET"
test "$(readlink /proc/self/ns/user)" != "$OUTUSER"
test "$(readlink /proc/self/ns/mnt)" != "$OUTMNT"
test "$(readlink /proc/self/ns/pid)" != "$OUTPID"
findmnt -T "$CAP" -no FSTYPE,OPTIONS
exec python3 -B "$W/capture-native-short-write-run-20261227/run_once.py" "$W" "$CAP" "$OUTNET" "$OUTUSER" "$OUTMNT" "$OUTPID"
