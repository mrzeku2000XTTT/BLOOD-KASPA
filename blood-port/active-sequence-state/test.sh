#!/usr/bin/env bash
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
d="$(mktemp -d "${TMPDIR:-/tmp}/blood-active-sequence.XXXXXX")"
echo "Active sequence source-only test workspace: $d"
mkdir -p "$d"/{seq,state}
sed '/toolchain:/d' "$here"/../sequence-commit/package.blood > "$d/seq/package.blood"
cp "$here"/../sequence-commit/{primitive,short_hash,tags}.blood "$d/seq/"
cp "$here"/*.blood "$d/state/"
printf 'Workspace { members:["seq","state"],toolchain:"0.0.22" }\n' > "$d/workspace.blood"
export BLOOD_OFFLINE=1 BLOOD_TOOLCHAIN_AUTO=0 BLOOD_NO_VERDICT_CACHE=1
(cd "$d"; blood check; if [[ "${CHECK_ONLY:-0}" == 1 ]]; then exit 0; fi; blood test --engine vm -k "vm " --timeout 180; blood test --engine native --dev --timeout 300; blood test --engine native --release --timeout 300; blood lint)
