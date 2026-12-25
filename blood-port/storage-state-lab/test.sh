#!/usr/bin/env bash
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
# This port can live either inside the pinned Rust checkout or a separate
# Blood repo; in the latter pass KASPA_RUST_SRC explicitly.
src="${KASPA_RUST_SRC:-$(cd "$here/../.." && pwd)}"
t="$(mktemp -d "${TMPDIR:-/tmp}/kaspa-storage-check.XXXXXX")"
trap 'rm -rf -- "$t"' EXIT
python3 "$here/reference.py" --repo "$src" --stage "$t" --rustc "${RUSTC:-rustc}"
cmp "$t/oracle_tests.blood" "$here/oracle_tests.blood"
cp "$here"/{score_index,defensive_tests,package}.blood "$t/"
cd "$t"
blood --version
blood check
blood lint
blood test --engine vm
if [[ ${BLOOD_NATIVE:-0} == 1 ]]; then blood test --engine native; fi
