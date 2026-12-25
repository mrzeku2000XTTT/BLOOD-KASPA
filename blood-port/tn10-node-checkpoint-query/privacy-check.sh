#!/usr/bin/env bash
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# Stage the exact prior offline node coordinator test dependency graph
# without running its test command or changing the published source.
setup="$(mktemp "${TMPDIR:-/tmp}/blood-privacy-stage.XXXXXX")"
trap 'rm -f -- "$setup"' EXIT
python3 - "$here/../node-replay-coordinator/test.sh" "$setup" <<'PY'
import pathlib,sys,shlex
p=pathlib.Path(sys.argv[1]).resolve();dst=pathlib.Path(sys.argv[2])
s=p.read_text().split('(cd "$scratch";',1)[0]
assert 'workspace.blood' in s
lines=s.splitlines()
for i,line in enumerate(lines):
    if line.startswith('here='):lines[i]='here='+shlex.quote(str(p.parent))
dst.write_text('\n'.join(lines)+'\nprintf "AUDIT_WORKSPACE=%s\\n" "$scratch"\n')
PY
out="$(bash "$setup")"
echo "$out"
scratch="$(printf '%s\n' "$out" | sed -n 's/^AUDIT_WORKSPACE=//p')"
[[ -n "$scratch" && -f "$scratch/workspace.blood" ]]
trap 'rm -f -- "$setup"; rm -rf -- "$scratch"' EXIT
mkdir -p "$scratch/probe" "$scratch/tmp"
cp "$here/issuer-probe.blood.external-negative" "$scratch/probe/probe.blood"
cp "$here/issuer-probe.package.blood.external-negative" "$scratch/probe/package.blood"
sed -i 's/"\], toolchain/","probe"], toolchain/' "$scratch/workspace.blood"
export BLOOD_OFFLINE=1 BLOOD_TOOLCHAIN_AUTO=0 BLOOD_NO_VERDICT_CACHE=1 TMPDIR="$scratch/tmp"
cd "$scratch"
if blood check > blocked.log 2>&1; then
  echo 'FAIL: issuer helpers exported outside their package'; exit 1
fi
for name in kaspa.node_coordinator.wrap kaspa.node_state_plan.build_review kaspa.node_state_plan.trusted kaspa.node_replay_service.make_status kaspa.node_replay_service.authorize kaspa.replay_persistence.derive_meta kaspa.header_pipeline.prepare; do
  grep -Fq "unbound_name: $name" blocked.log
done
echo 'All seven external issuer calls denied (unbound_name); no calls executed.'
sed -i 's/,"probe"//' workspace.blood
blood check
