#!/usr/bin/env bash
set -euo pipefail
H="$(cd "$(dirname "$0")" && pwd)"
N="$H/../archive-pruning-bundle-loopback"
: "${BLOOD:?Path to verified Blood 0.0.22 executable required}"
: "${WORKDIR:?Use a private disk-backed writable workspace directory}"
BLOOD="$(realpath "$BLOOD")"
mkdir -p "$WORKDIR"
WORKDIR="$(realpath "$WORKDIR")"
T="$(mktemp -d "$WORKDIR/archive-bundle-durable.XXXXXX")"
mkdir "$T/tmp"
export TMPDIR="$T/tmp"
CAP="${ACTUAL_BUNDLE_CAPTURE:-$N/ACTUAL-PRUNING-BUNDLE.json}"
# Never synthesize actual received capture; regenerate only original source/plan.
python "$H/oracle.py" --capture "$CAP" --check --emit "$T/stages"
python "$N/generate.py" --emit "$T/input"
python "$H/stage.py" --stage "$T/ws"
(
 cd "$T/ws"
 "$BLOOD" check bundle-durable bundle-durable-cli
 "$BLOOD" lint bundle-durable bundle-durable-cli
 "$BLOOD" test bundle-durable --engine vm
 "$BLOOD" test bundle-durable --engine native --release
 "$BLOOD" build kaspa.archive_bundle_durable_cli.main --release -o "$T/blood-archive-bundle-durable"
)
python "$H/privacy.py" --blood "$BLOOD" --stage "$T/ws"
python "$H/verify_durable.py" --exe "$T/blood-archive-bundle-durable" --source "$T/input/archive.bin" --plan "$T/input/plan.bin" --capture "$CAP" --out "$T/runtime"
echo "Verified source-only result: $T/runtime/verification.json"
