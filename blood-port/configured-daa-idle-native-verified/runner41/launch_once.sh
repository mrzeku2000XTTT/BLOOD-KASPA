#!/bin/sh
set -eu
W="$1"; CAP="$2"; OUTER="$3"; RUNNER="$4"
case "$CAP" in /tmp/configured-daa35-composed41-*) ;; *) exit 41;; esac
test "$$" = 1; test "$(readlink /proc/self/ns/net)" != "$OUTER"
test -d "$CAP"; test ! -L "$CAP"; test -z "$(ls -A "$CAP")"
mount -t tmpfs -o size=700m,nosuid,nodev,mode=700 tmpfs "$CAP"
mount -o remount,bind,ro /tmp
mount -o remount,bind,ro "$W"
mount -o remount,bind,ro /workspace/shared
findmnt -T "$CAP" -no FSTYPE,OPTIONS
exec /opt/codex/runtimes/codex-primary-runtime/dependencies/python/bin/python3.12 -E -B "$W/node-configured-daa-idle-runtime41-guard-plan/run_once.py" "$W" "$CAP" "$OUTER" "$RUNNER"
