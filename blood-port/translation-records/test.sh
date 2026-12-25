#!/usr/bin/env bash
set -eu -o pipefail
here="$(cd "$(dirname "$0")" && pwd)"
export KASPA_UPSTREAM="$(cd "${KASPA_UPSTREAM:-$here/../..}" && pwd)"
tmp="$(mktemp -d /tmp/kaspa-record-test.XXXXXX)"
trap 'rm -rf -- "$tmp"' EXIT
cd "$tmp"
python3 -B "$here/test_parser.py"
python3 -B "$here/translate.py" --repo "$KASPA_UPSTREAM" --out "$tmp/generated.blood" --rust-slice "$tmp/extract.rs"
cmp "$tmp/generated.blood" "$here/generated.blood"
RUST_SLICE="$tmp/extract.rs" "${RUSTC:-rustc}" --edition 2024 "$here/oracle.rs" -o oracle
./oracle > vectors.csv
cmp vectors.csv "$here/reference.csv"
python3 -B "$here/fixtures.py" vectors.csv reference_tests.blood
cp "$here/package.blood" .
"${BLOOD:-blood}" --version
"${BLOOD:-blood}" check
"${BLOOD:-blood}" lint
"${BLOOD:-blood}" test --engine vm
if [ "${NATIVE:-0}" = '1' ]; then "${BLOOD:-blood}" test --engine native; fi
