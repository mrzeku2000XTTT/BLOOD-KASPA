#!/usr/bin/env bash
# Offline fixture-only build and regression; never starts the public network.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
root="$(git -C "$here" rev-parse --show-toplevel)"
base="$(mktemp -d "${TMPDIR:-/tmp}/blood-wallet-recovery.XXXXXX")"
if [[ "${KEEP_WORKSPACE:-0}" != 1 ]]; then trap 'rm -rf -- "$base"' EXIT; fi
printf 'Hermetic scratch: %s\n' "$base"
mkdir -p "$base/src" "$base/tmp"
export TMPDIR="$base/tmp" BLOOD_OFFLINE=1 BLOOD_TOOLCHAIN_AUTO=0 BLOOD_NO_VERDICT_CACHE=1 PYTHONDONTWRITEBYTECODE=1
if [[ "$( "${BLOOD:-blood}" --version )" != *0.0.22* ]]; then echo 'Expected Blood 0.0.22' >&2; exit 2; fi
git -C "$root" archive HEAD | tar -x -C "$base/src"
# The replay corpus can be kept outside the checkout. Import only named
# pinned public files, checking path, length and digest; never fetch.
python3 - "$base/src" "${KASPA_PUBLIC_CORPUS_ROOT:-$root}" <<'PY'
import hashlib,json,pathlib,shutil,sys
src,corpus=(pathlib.Path(p).resolve() for p in sys.argv[1:])
listing=json.loads((src/'blood-port/cli-replay/public-corpus-sha256.json').read_text())
for name,digest in listing.items():
    rel=pathlib.Path(name)
    if rel.is_absolute() or '..' in rel.parts: raise SystemExit('invalid public fixture path')
    target=src/rel
    existing=target if target.exists() else corpus/rel
    if not existing.resolve().is_relative_to(src if target.exists() else corpus): raise SystemExit('fixture escaped roots')
    if not existing.is_file() or existing.stat().st_size>5_000_000: raise SystemExit(f'missing or oversized public fixture: {name}')
    if hashlib.sha256(existing.read_bytes()).hexdigest()!=digest: raise SystemExit(f'public fixture differs: {name}')
    if target!=existing:
        target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(existing,target)
print(f'Pinned public corpus: {len(listing)} checked')
PY
p="$base/src/blood-port"
python3 "$p/historical-indexed-state-replay/materialize.py"
CHECK_ONLY=1 KEEP_WORKSPACE=1 bash "$p/tn10-native-node/test.sh" | tee "$base/stage.log"
stage="$(sed -n 's/^TN10 unified native node source-only workspace: //p' "$base/stage.log")"
[[ "$stage" == "$TMPDIR"/blood-tn10-native-node.* && -d "$stage" ]]
export TMPDIR="$stage/tmp" BLOOD_PKG_CACHE="$stage/pkg-cache"
cd "$stage"
"${BLOOD:-blood}" build kaspa.tn10_native_node.main --release -o "$base/node"
# Use the exact checked-in production wallet entry and both fixture sets,
# as in wallet-readonly-cli/test.sh; do not compile an archive *writer*.
mkdir wallet wallet-cli address
cp "$p/wallet-readonly-context/"{package,wallet}.blood wallet/
cp "$p/core-workspace/address/"{package,address}.blood address/
cp "$p/wallet-readonly-cli/"*.blood wallet-cli/
python3 "$p/wallet-readonly-cli/generate.py" --check --emit wallet-cli --native-fixture native-node/native_fixture.blood
rm native-node/{entry.blood,tests.blood,native_fixture.blood}
sed -i 's/entry:"kaspa.tn10_native_node.main",//;s/caps:\[.Fs,.Env,.Stdio\],test_caps:\[.Fs,.Env\]/caps:[.Fs]/' native-node/package.blood
sed -i 's/"native-node"\]/"native-node","wallet","address","wallet-cli"]/' workspace.blood
"${BLOOD:-blood}" build kaspa.wallet_cli.main --release -o "$base/wallet"
python3 "$here/verify.py" "$base/node" "$base/wallet" "$p" "$base/state"
