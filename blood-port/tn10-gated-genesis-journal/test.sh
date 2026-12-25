#!/usr/bin/env bash
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
scratch="$(mktemp -d "${TMPDIR:-/tmp}/blood-genesis-lab-journal.XXXXXX")"
echo "Known configured genesis lab journal source stage: $scratch"
if [[ "${KEEP_WORKSPACE:-0}" != 1 ]];then trap 'rm -rf -- "$scratch"' EXIT;fi
# Exact previous sealed native startup and current gate staging, no edits.
python3 - "$here/../tn10-current-checkpoint-import-gate" "$scratch" <<'PY'
import hashlib,pathlib,subprocess,sys
p=pathlib.Path(sys.argv[1]);b=(p/'test.sh').read_bytes();assert hashlib.sha256(b).hexdigest()=='6ff34fc666c2fc08eccf55818bd0beb60e6bfc16c19ce104915185fbe9de1d16'
s=b.decode();a=s.index('mkdir -p "$scratch/"');z=s.index('export BLOOD_OFFLINE=',a);subprocess.run(['bash','-c','set -euo pipefail\nhere="$1"\nscratch="$2"\n'+s[a:z],'exact-prior-stage',str(p.resolve()),sys.argv[2]],check=True,timeout=240)
PY
mkdir -p "$scratch/"genesis-lab
cp "$here/"{package,genesis}.blood "$scratch/genesis-lab/"
cp "$here/fixture-driver.blood.entry" "$scratch/fixture/main.blood"
sed -i 's/deps:\[/deps:[Dep{name:"kaspa_tn10_gated_genesis_journal",caps:[.Fs]},/' "$scratch/fixture/package.blood"
sed -i 's/"fixture"\]/"fixture","genesis-lab"\]/' "$scratch/workspace.blood"
python3 "$here/generate.py" --source "$scratch/fixture/lab_oracle.blood"
export BLOOD_OFFLINE=1 BLOOD_TOOLCHAIN_AUTO=0 BLOOD_NO_VERDICT_CACHE=1 PYTHONDONTWRITEBYTECODE=1
mkdir -p "$scratch/tmp";export TMPDIR="$scratch/tmp" BLOOD_PKG_CACHE="$scratch/pkg-cache"
cd "$scratch"
"${BLOOD:-blood}" check
"${BLOOD:-blood}" lint genesis-lab
"${BLOOD:-blood}" lint fixture
case "${1:-check}" in
check) ;;
native)
 if [[ $# != 2 ]];then echo 'Usage: test.sh native PRIVATE_CAPTURE24_PREFIX' >&2;exit 2;fi
 "${BLOOD:-blood}" build kaspa.tn10_import_fixture.main --release -o "$scratch/genesis-lab-fixture"
 python3 "$here/smoke.py" "$scratch/genesis-lab-fixture" "$2" "$scratch/runtime"
 ;;
privacy)
 mkdir "$scratch/attack";cp "$here/privacy-probe.blood.external" "$scratch/attack/probe.blood"
 printf 'Package{name:"kaspa_genesis_lab_privacy",src:".",caps:[.Fs],deps:[Dep{name:"kaspa_tn10_gated_genesis_journal",caps:[.Fs]},Dep{name:"kaspa_tn10_current_checkpoint_import_gate",caps:[.Fs]}]}\n' > "$scratch/attack/package.blood"
 sed -i 's/"genesis-lab"\]/"genesis-lab","attack"\]/' "$scratch/workspace.blood"
 if "${BLOOD:-blood}" check > "$scratch/privacy.log" 2>&1;then echo 'ERROR: forged genesis write plan' >&2;exit 1;fi
 cat "$scratch/privacy.log";grep -F 'privacy_violation: priv struct literal' "$scratch/privacy.log"
 ;;
*) exit 2;;
esac
