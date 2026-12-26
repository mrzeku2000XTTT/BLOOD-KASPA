#!/usr/bin/env bash
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
blood="$(command -v blood)"
export BLOOD_OFFLINE=1 BLOOD_TOOLCHAIN_AUTO=0 BLOOD_NO_VERDICT_CACHE=1 PYTHONDONTWRITEBYTECODE=1
# Caller supplies Blood 0.0.22 and its native compiler; no downloader.
scratch="$(mktemp -d "${TMPDIR:-/tmp}/blood-contextual-depth.XXXXXXXX")"
trap 'rm -rf -- "$scratch"' EXIT
export TMPDIR="$scratch/tmp"
mkdir "$TMPDIR"
python3 "$here/../scalable-pruning-proof-context/materialize.py"
python3 "$here/generate.py" --check
python3 "$here/stage.py" --stage "$scratch/workspace"
(
  cd "$scratch/workspace"
  "$blood" check
  "$blood" lint adapter
  "$blood" test adapter --engine vm -k vm --timeout 180
  "$blood" test adapter --engine native --release --timeout 600 --show-output
)
python3 "$here/privacy.py" "$blood" "$scratch/workspace"
