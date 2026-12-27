"""Prior configured service, boot selector only; actual native daemon readiness safety contract."""
from pathlib import Path
import argparse,hashlib,shutil
H=Path(__file__).resolve().parent;assert __debug__
p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,required=True);p.add_argument('--configured-stage',type=Path,required=True);p.add_argument('--configured-package',type=Path);p.add_argument('--out',type=Path,required=True);a=p.parse_args();M=a.repo.resolve()/'blood-port';C=a.configured_stage.resolve();Q=(a.configured_package or M/'archive-configured-cold-status').resolve();W=a.out.resolve();sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def ledger(r):return ''.join(f'{sha(f)}  {f.relative_to(r)}\n'for f in sorted(r.rglob('*'))if f.is_file())
assert sha(Q/'STAGED-SHA256.txt')=='0943aaeadc9e6fbae9833655f322e84fa27decfc28220ba75250469e768d9b1b' and ledger(C)==(Q/'STAGED-SHA256.txt').read_text();shutil.copytree(C,W);z=W/'dynamic-receiver'
# The previous actual native daemon's read-only readiness output fields
# are reused exactly, not a new fabricated lifecycle seal/epoch/progress.
f=M/'tn10-native-acquisition-node/entry.blood';assert sha(f)=='00885b97b9d90c3c3bf0a12a1ac5b293d01d1eb82dec23f5a3d3d48361eb638c';s=f.read_text();tail=r',\"synced\":false,\"currentAdmissionAllowed\":false,\"currentActiveUtxo\":false,\"networkStarted\":false,\"historicalRoutesReplayOnly\":true}';assert s.count(tail)==1
f=M/'tn10-node-startup/startup.blood';assert sha(f)=='fdfc48c58fbdcdc4a22fb39fc8cf589bc1987368495a39a9712229c2e485158f';s=f.read_text();assert 'enum Origin{Fresh,CleanRestart,UncleanRestart,ReadOnly}'in s and 'synced:false,current_admission_allowed:false,current_active_utxo:false,public_network_started:false,historical_routes_replay_only:true' in s
# Existing independently pinned candidate manifest is selected exactly by
# cold source gate, never by caller-provided current/partial proof status.
s=(z/'cold_gate.blood').read_text();pin='5b93c11b8e8a1271620254bb55d7b0d04be49321e9a28ee771e06d61302accce';assert s.count('arc_hex(b"'+pin+'")')==1
(z/'boot_contract.blood').write_text('namespace kaspa.archive_dynamic\npriv fn daemon_readonly_tail()->str{"'+tail+'"}\npriv fn archive_boot_candidate_pin()->Vec<u8>{arc_hex(b"'+pin+'")}\n')
shutil.copyfile(H/'boot.blood',z/'boot.blood');f=z/'status.blood';s=f.read_text();old='pub fn main()->u8{provide{std.sys.Host}{run_configured()}}';assert s.count(old)==1;f.write_text(s.replace(old,'pub fn main()->u8{provide{std.sys.Host}{run_boot()}}'))
for f in z.glob('*.blood'):
 s=f.read_text();assert all(x not in s for x in ('joint_commit(','joint_stage(','grpc.Channel','write_durable(')),f
text=ledger(W)
assert text==(H/'STAGED-SHA256.txt').read_text()
print('Exact previous configured archive service and actual daemon read-only status contract:',len(text.splitlines()),'staged files')
