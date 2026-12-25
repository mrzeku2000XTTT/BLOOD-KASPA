#!/usr/bin/env bash
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
scratch="$(mktemp -d "${TMPDIR:-/tmp}/blood-crypto.XXXXXX")"
trap 'rm -rf -- "$scratch"' EXIT
cp "$here"/*.blood "$scratch/"
cd "$scratch"
export BLOOD_TOOLCHAIN_AUTO=0 BLOOD_OFFLINE=1 BLOOD_NO_VERDICT_CACHE=1
blood test --engine vm --all-reaching
blood check
blood lint
if [[ ${1:-} == "--native" ]]; then
    # Explicitly native-only 102400-byte BLAKE3 official vector; the
    # pinned VM refuses it after exhausting its 64 MiB byte work cap.
    cp "$here/long-vector.blood.native" "$scratch/long_vector_tests.blood"
    blood test --engine native --all-reaching
    blood check
    blood lint
fi
