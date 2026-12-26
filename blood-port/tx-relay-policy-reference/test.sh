#!/bin/bash
set -euo pipefail
: "${BLOOD:?set verified pinned Blood compiler}"
: "${RUSTC:?set verified native Rust compiler reference}"
: "${RUST_SYSROOT:?set matching Rust compiler sysroot}"
D=$(cd "$(dirname "$0")" && pwd); U=$(cd "$D/../.." && pwd); W=$1; mkdir "$W"; W=$(realpath "$W"); mkdir -p "$W/tmp" "$W/ws/policy"
export TMPDIR="$W/tmp" PYTHONDONTWRITEBYTECODE=1 BLOOD_OFFLINE=1 BLOOD_TOOLCHAIN_AUTO=0 BLOOD_NO_VERDICT_CACHE=1
(cd "$U";sha256sum -c "$D/SOURCE-SHA256.txt")
python "$D/generate.py" --rustc "$RUSTC" --sysroot "$RUST_SYSROOT" --tmp "$W/rust" --emit "$W/ws/policy/reference_fixture.blood" --receipt "$W/reference.json"
cmp "$W/reference.json" "$D/REFERENCE.json"
cp "$D/"{package.blood,policy.blood,policy_tests.blood} "$W/ws/policy/"
printf 'Workspace{members:["policy"],toolchain:"0.0.22"}\n' > "$W/ws/workspace.blood"
(cd "$W/ws";sha256sum -c "$D/STAGED-SHA256.txt";
 "$BLOOD" --db "$W/db" check policy
 "$BLOOD" --db "$W/db" lint policy
 "$BLOOD" --db "$W/db" test policy --engine vm --timeout 120
 "$BLOOD" --db "$W/db" test policy --engine native --release --timeout 120
) > "$W/compiler.log" 2>&1
python "$D/check_privacy.py" --stage "$W/ws" --blood "$BLOOD" --db "$W/db" --receipt "$W/privacy.json"
