#!/usr/bin/env bash
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
scratch="$(mktemp -d "${TMPDIR:-/tmp}/blood-sigverify.XXXXXX")"
trap 'rm -rf -- "$scratch"' EXIT
python3 "$here/generate_vectors.py" --check
cp "$here"/*.blood "$scratch/"
cd "$scratch"
export BLOOD_TOOLCHAIN_AUTO=0 BLOOD_OFFLINE=1 BLOOD_NO_VERDICT_CACHE=1
blood check
blood lint
blood test --engine vm --all-reaching
if [[ ${1:-} == --native ]]; then
    blood test --engine native --all-reaching
fi
