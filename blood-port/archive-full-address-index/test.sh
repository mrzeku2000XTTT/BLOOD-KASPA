#!/usr/bin/env bash
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
base="$(mktemp -d "${TMPDIR:-/tmp}/blood-full-address-query.XXXXXX")"
trap 'if [[ "${KEEP_WORKSPACE:-0}" != 1 ]];then rm -rf -- "$base";fi' EXIT
mkdir -p "$base/tmp"
export TMPDIR="$base/tmp" BLOOD_TOOLCHAIN_AUTO=0 BLOOD_OFFLINE=1 BLOOD_NO_VERDICT_CACHE=1 PYTHONDONTWRITEBYTECODE=1
python3 "$here/../archive-continuous-pruning-full/materialize.py"
python3 "$here/generate.py" --check
python3 "$here/stage_workspace.py" --overlay | tee "$base/stage.log"
w="$(sed -n 's/^Full address query base workspace: //p' "$base/stage.log")"
[[ "$w" == "$base/tmp"/blood-full-type-state.* && -d "$w" ]]
python3 "$here/verify_stage.py" "$w" NATIVE
python3 "$here/stage_vm.py" "$w" "$base/vm"
python3 "$here/verify_stage.py" "$base/vm" VM
(cd "$base/vm"; export BLOOD_PKG_CACHE="$base/vm-cache"
 "${BLOOD:-blood}" check full-address
 "${BLOOD:-blood}" lint full-address
 "${BLOOD:-blood}" test full-address --engine vm --timeout 180
 "${BLOOD:-blood}" test full-address --engine native --release --timeout 600)
"$here/privacy.sh" "$base/vm"
# One actual full source replay + actual durable historical transitions and
# active/immutable-generation address queries, not separate duplicate replays.
(cd "$w"; export BLOOD_PKG_CACHE="$base/native-cache"
 "${BLOOD:-blood}" check full-address
 "${BLOOD:-blood}" lint full-address
 "${BLOOD:-blood}" check joint
 "${BLOOD:-blood}" lint joint
 "${BLOOD:-blood}" test joint --engine native --timeout 1800)
