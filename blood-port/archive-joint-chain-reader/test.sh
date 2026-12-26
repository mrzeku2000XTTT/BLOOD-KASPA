#!/usr/bin/env bash
set -euo pipefail
H="$(cd "$(dirname "$0")" && pwd)";P="$(dirname "$H")";OLD="$P/archive-joint-physical-crash-lab"
: "${BLOOD:?Verified Blood 0.0.22 executable; native Clang/LLVM19 needed}"
: "${WORKDIR:?Private disk-backed workspace directory}"
BLOOD="$(realpath "$BLOOD")";mkdir -p "$WORKDIR";WORKDIR="$(realpath "$WORKDIR")"
T="$(mktemp -d "$WORKDIR/archive-joint-reader.XXXXXX")";mkdir "$T/tmp";export TMPDIR="$T/tmp"
export BLOOD_OFFLINE=1 BLOOD_TOOLCHAIN_AUTO=0 BLOOD_NO_VERDICT_CACHE=1
(cd "$P";sha256sum -c "$H/SOURCE-SHA256.txt")
python "$OLD/export.py" --check --emit "$T/inputs"
python "$OLD/stage.py" --stage "$T/writer-ws"
(cd "$T/writer-ws";"$BLOOD" check archive-full-disk;"$BLOOD" build kaspa.archive_indexed_disk.main --release -o "$T/physical-writer")
python "$H/stage.py" --stage "$T/reader-ws"
(cd "$T/reader-ws";"$BLOOD" check archive-full-disk;"$BLOOD" lint archive-full-disk/active_chain_reader.blood archive-full-disk/raw_reader_lab.blood;"$BLOOD" build kaspa.archive_indexed_disk.main --release -o "$T/raw-chain-reader")
python "$H/privacy.py" --blood "$BLOOD" --stage "$T/reader-ws"
outer="$(readlink /proc/self/ns/net)"
unshare --user --map-root-user --net --pid --fork --kill-child=KILL python "$H/verify_reader.py" --outer-network-namespace "$outer" --reader "$T/raw-chain-reader" --writer "$T/physical-writer" --input-prefix "$T/inputs/oracle" --out "$T/runtime"
echo "Actual raw physical query receipt: $T/runtime/verification.json"
