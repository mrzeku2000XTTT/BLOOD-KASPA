#!/usr/bin/env bash
set -euo pipefail
H="$(cd "$(dirname "$0")" && pwd)";P="$(dirname "$H")"
: "${BLOOD:?Verified Blood0.0.22 compiler path (native Clang19 needed)}"
: "${WORKDIR:?Private disk-backed work directory}"
BLOOD="$(realpath "$BLOOD")";mkdir -p "$WORKDIR";WORKDIR="$(realpath "$WORKDIR")"
T="$(mktemp -d "$WORKDIR/archive-raw-joint.XXXXXX")";mkdir "$T/tmp";export TMPDIR="$T/tmp"
(cd "$P";sha256sum -c "$H/SOURCE-SHA256.txt")
python "$H/export.py" --check --emit "$T/inputs"
python "$H/stage.py" --stage "$T/ws"
(
 cd "$T/ws"
 "$BLOOD" check archive-full-disk
 "$BLOOD" lint archive-full-disk/chain.blood archive-full-disk/raw_physical_lab.blood
 "$BLOOD" build kaspa.archive_indexed_disk.main --release -o "$T/blood-joint-physical-lab"
)
python "$H/privacy.py" --blood "$BLOOD" --stage "$T/ws"
outer="$(readlink /proc/self/ns/net)"
unshare --user --map-root-user --net --pid --fork --kill-child=KILL python "$H/verify_physical.py" --outer-network-namespace "$outer" --exe "$T/blood-joint-physical-lab" --input-prefix "$T/inputs/oracle" --out "$T/runtime"
echo "Physical-only exact native fault receipt: $T/runtime/verification.json"
