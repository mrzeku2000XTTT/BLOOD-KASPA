#!/usr/bin/env bash
set -euo pipefail
h="$(cd "$(dirname "$0")" && pwd)"
p="$(dirname "$h")"
ref="${1:?usage: test.sh /path/to/pinned/upstream [protoc]}"
protoc="${2:-protoc}"
b="${BLOOD:-blood}"
test "$(sha256sum "$p/next-tn10-public-proof-discovery/discovery.blood" | cut -d' ' -f1)" = 81d20cf4e1980e538268635f454e20eeeddc9017931dad49b5ff3d0397195ce6
test "$(sha256sum "$p/next-tn10-public-proof-policy/policy.blood" | cut -d' ' -f1)" = 1a3d4db1f9cc0136fa008cd991167cb29ad991ffebc02e21250f9e14edc4a739
test "$(sha256sum "$p/next-tn10-public-proof-policy/stage.py" | cut -d' ' -f1)" = 08bf8c78ffe2655e7486b25a609ce6f78211a8f5a844e8a698e771919b2e89ae
w="$(mktemp -d "${TMPDIR:-/tmp}/tn10-policy-regression.XXXXXXXX")"
trap 'rm -rf -- "$w"' EXIT
mkdir "$w/tmp"
export TMPDIR="$w/tmp" PYTHONDONTWRITEBYTECODE=1 BLOOD_OFFLINE=1 BLOOD_TOOLCHAIN_AUTO=0 BLOOD_NO_VERDICT_CACHE=1 BLOOD_PKG_CACHE="$w/cache"
python3 "$h/generate.py" "$ref" --protoc "$protoc"
python3 "$p/next-tn10-public-proof-policy/stage.py" "$w/ws"
mkdir "$w/ws/regression"
cp "$h"/{tests,fixture_tests}.blood "$w/ws/regression/"
cat >"$w/ws/regression/package.blood" <<'INNER'
Package {name:"kaspa_public_policy_regression",src:".",caps:[],deps:[Dep{name:"kaspa_tn10_public_proof_policy"},Dep{name:"kaspa_tn10_public_proof_discovery"}]}
INNER
sed -i 's/"record"\]/"record","regression"]/' "$w/ws/workspace.blood"
cd "$w/ws"
"$b" --version
"$b" check regression
"$b" lint regression
"$b" test regression --engine vm --timeout 120
"$b" test regression --engine native --release --timeout 120
cp "$h/forge-denials.blood" regression/forge.blood
if "$b" check regression >"$w/forge.log" 2>&1; then
  echo 'ERROR: Public namespace forged opaque authority types' >&2; exit 1
fi
cat "$w/forge.log"
test "$(grep -c 'rejected privacy_violation: priv struct literal' "$w/forge.log")" = 3
echo "PASS: 3 independent compile-time privacy refusals; no connectivity capability/Net effect in staged packages."
