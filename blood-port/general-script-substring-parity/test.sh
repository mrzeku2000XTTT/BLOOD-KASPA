#!/usr/bin/env bash
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
root=${1:-"$here/.."}
blood=${BLOOD_EXE:-blood}
export BLOOD_TOOLCHAIN_AUTO=0 BLOOD_OFFLINE=1 BLOOD_NO_VERDICT_CACHE=1
scratch=$(mktemp -d)
trap 'rm -rf -- "$scratch"' EXIT
for engine in vm native; do
    flags=(); args=()
    if [[ $engine == native ]]; then flags=(--release); args=(--include-native); fi
    python3 "$here/stage.py" "$scratch/$engine" --blood-port "$root" "${args[@]}"
    (cd "$scratch/$engine" && "$blood" --db "$scratch/db-$engine" test --engine "$engine" "${flags[@]}" --all-reaching)
done
