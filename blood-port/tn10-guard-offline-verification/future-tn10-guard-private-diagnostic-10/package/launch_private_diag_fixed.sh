#!/bin/sh
# Future serial root approval only; same exact source stage, no retry now.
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
H="$W/future-tn10-guard-private-diagnostic-10/package"
PYTHONPATH="$W/future-tn10-guard-split-library-08/package" exec python3 -B "$H/run_private_diag_fixed.py" "$W/node-wave6-63a056f/blood-port" "$W/future-tn10-pure-capture-guard-03/package" \
 --blood "$W/blood-toolchain-resume/release/blood" \
 --clang "$W/blood-toolchain-resume/debian/stage/usr/lib/llvm-19/bin/clang" \
 --clang-lib-dir "$W/blood-toolchain-resume/debian/stage/usr/lib/x86_64-linux-gnu" \
 --clang-sysbin "$W/blood-toolchain-resume/debian/stage/usr/bin" \
 --run-dir "$CAP/run" --shared-root "$W" --outer-netns "$OUTER" \
 --limit-mib 220 --max-seconds "$SECONDS_LIMIT" --phase "$PHASE" --execute-offline-tests
