#!/bin/sh
set -eu
W="$1"; CAP="$2"; OUTER="$3"; RUNNER="$4"
case "$CAP" in /tmp/configured-daa35-*) ;; *) exit 41;; esac
test -d "$CAP"; test -z "$(ls -A "$CAP")"
mount -t tmpfs -o size=700m,nosuid,nodev,mode=700 tmpfs "$CAP"
mount -o remount,bind,ro /tmp
mount -o remount,bind,ro "$W"
mount -o remount,bind,ro /workspace/shared
findmnt -T "$CAP" -no FSTYPE,OPTIONS
exec /opt/codex/runtimes/codex-primary-runtime/dependencies/python/bin/python3.12 -B "$W/grok-pr139-configured-native-run36/run_once.py" "$W" "$CAP" "$OUTER" "$RUNNER"
