"""Compose only the independently verified literal-loopback client, not the fixture server.

The prior stage must already contain the combined proof progression and any
DAG/transaction/commit overlays; this installer operates solely on its copy.
The transport stage must be the exact verified acquisition worker stage.
"""
import argparse,hashlib,json,re,shutil,sys
from pathlib import Path
H=Path(__file__).resolve().parent
TRANSPORT_PINS={
 'app/client.blood':'845a4a57029dcca402884e8d52eb9647019758c73a1baa9e491951b7be6c1248',
 'app/client_budgeted.blood':'da8d442370625435e025ac4b282e52bb9004a01aa551486d93bfc4e806026a17',
 'app/reference_baseline.blood':'cae56a1c7c3c255cb8d9856fe1f471a96ccc8ec0e19cae0202d95906927380f2',
 'wire/receive_budget.blood':'dcf4055cdcb7aaa4938cf94ca62d9d76e47328a1495714389133d612d7ab245d'}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def ledger(w):
 return hashlib.sha256(''.join(f'{sha(p)}  {p.relative_to(w)}\n' for p in sorted(w.rglob('*'))if p.is_file()and not any(q.startswith('.')or q=='__pycache__'for q in p.relative_to(w).parts)).encode()).hexdigest()
def replace(p,a,b):
 t=p.read_text();assert t.count(a)==1,(p,a);p.write_text(t.replace(a,b))
def install(ws,transport):
 assert ledger(ws)=="d8f44230558b3ba191d181d4668a32954a9883df48c1e8525a3ed38fba5fc058","Unexpected prior combined stage"
 for name,d in TRANSPORT_PINS.items():assert sha(transport/name)==d,name
 assert sha(ws/'native-acquire/proof_progression.blood')=='b06ea4f636bdeb1929bd64681814d5728848051641229b25fe2f12b01da54b49'
 assert sha(ws/'pruning-wire/wire.blood')==sha(transport/'wire/wire.blood')
 # The actual gRPC implementation and transitive HTTP/TLS types are the
 # exact independently checked versions already in the unified node stage.
 for path in (transport/'pkg').rglob('*.blood'):
  if any(p.startswith('.')for p in path.relative_to(transport/'pkg').parts):continue
  original=ws/path.relative_to(transport)
  if path.relative_to(transport).as_posix()=='pkg/grpc/server.blood':
   # The fixture server is allowed to enqueue a 252-message archived
   # transcript in one synthetic callback. Its private queue extension
   # must NEVER replace the production gRPC source in the combined node.
   b=original.read_bytes();t=path.read_bytes()
   a=b'SERVER_MAX_QUEUED_ACTIONS: u64 = 64;'
   assert b.count(a)==1
   assert t==b or t==b.replace(a,b'SERVER_MAX_QUEUED_ACTIONS: u64 = 256;',1),path
  else:assert sha(original)==sha(path),path
 d=ws/'proof-client';d.mkdir()
 # The verified baseline helper prefix only; do not link older reference
 # demo entrypoints, independent fixture server, or embedded capture bytes.
 original=(transport/'app/reference_baseline.blood').read_text()
 assert original.count('priv fn exchange(')==1
 (d/'baseline.blood').write_text(original.split('priv fn exchange(',1)[0])
 raw=(transport/'app/client.blood').read_text()
 def part(start,end):return raw[raw.index(start):raw.index(end,raw.index(start))]
 assert raw.count('priv fn budget_handshake(')==1
 label=next(x for x in (transport/'app/fixture_server.blood').read_text().splitlines()if x.startswith('priv fn fixture_agent('))
 assert label=='priv fn fixture_agent(a:[u8])->bool{a==b"/BloodProofReplayFixture:0.0.22/"}'
 (d/'helpers.blood').write_text('namespace kaspa.reference\n'+part('priv fn now(','priv fn send_msg(')+part('priv fn data(','priv fn received(')+raw[raw.index('priv fn budget_handshake('):]+label+'\n')
 shutil.copyfile(transport/'app/client_budgeted.blood',d/'client.blood')
 shutil.copyfile(transport/'wire/receive_budget.blood',ws/'pruning-wire/receive_budget.blood')
 caps='.Clock,.Fs,.Net,.Process,.Random,.Scheduler,.Stdio'
 (d/'package.blood').write_text('Package {name:"kaspa_tn10_loopback_proof_transport",src:".",caps:['+caps+'],deps:[Dep{name:"grpc",caps:[.Clock,.Fs,.Net,.Process,.Random,.Scheduler]},Dep{name:"http",caps:[.Clock,.Fs,.Net,.Process,.Random,.Scheduler]},Dep{name:"kaspa_peer_handshake"},Dep{name:"kaspa_p2p_keepalive"},Dep{name:"kaspa_peer_message_stream"},Dep{name:"kaspa_peer_pruning_wire_sync",caps:[.Fs]}]}\n')
 ac=ws/'native-acquire';shutil.copyfile(H/'loopback_progression.blood',ac/'loopback_proof_progression.blood')
 f=ac/'package.blood';replace(f,'caps:[.Fs,.Env,.Stdio],test_caps:',f'caps:[.Fs,.Env,.Stdio,.Net,.Clock,.Process,.Random,.Scheduler],test_caps:')
 replace(f,'deps:[','deps:[Dep{name:"kaspa_tn10_loopback_proof_transport",caps:['+caps+']},Dep{name:"http",caps:[.Clock,.Fs,.Net,.Process,.Random,.Scheduler]},')
 f=ws/'native-node/package.blood';replace(f,'Dep{name:"kaspa_tn10_native_acquisition_node",caps:[.Fs,.Env,.Stdio]}','Dep{name:"kaspa_tn10_native_acquisition_node",caps:[.Fs,.Env,.Stdio,.Net,.Clock,.Process,.Random,.Scheduler]}')
 # Only the explicit top-level command needs the native networking effects.
 f=ws/'native-node/unified_entry.blood';needle='if cmd==.Some("proof-terminal"){return kaspa.tn10_native_acquisition.terminal_command()}'
 replace(f,needle,needle+'\n   if cmd==.Some("loopback-proof-progression"){return kaspa.tn10_native_acquisition.loopback_proof_progression_command()}')
 replace(f,' proof-progression LOOKAHEAD_PIN LOCATOR SHA [FRAME_BUNDLE SHA] (read only)',' proof-progression LOOKAHEAD_PIN LOCATOR SHA [FRAME_BUNDLE SHA] (read only)\\n--offline-acquire PREFIX ROSTER SHA loopback-proof-progression LOOKAHEAD_PIN LOCATOR SHA PORT MODE (literal loopback only)')
 p=ws/'workspace.blood';t=p.read_text();q=re.search(r'members:\s*(\[[^\]]*\])\s*,\s*toolchain:',t);assert q
 members=json.loads(q[1]);assert 'proof-client' not in members;members.append('proof-client')
 p.write_text('Workspace { members: '+json.dumps(sorted(members))+', toolchain: "0.0.22" }\n')
 for f in d.glob('*.blood'):
  s=f.read_text()
  assert 'fixture_proof_frames' not in s and 'serve_fixture(' not in s and 'fn exchange(' not in s
 final=ledger(ws);assert final=="2750d1ce54a3b1b621aa75e9fc7a54c4400a93615d4e1cfe2b154a13ac9c45b4","Unexpected combined source"
 return final
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('prior_stage',type=Path);p.add_argument('transport_stage',type=Path);p.add_argument('output_stage',type=Path);a=p.parse_args()
 before=ledger(a.prior_stage);shutil.copytree(a.prior_stage,a.output_stage,ignore=shutil.ignore_patterns('.blood','.git','__pycache__','*.pyc'))
 assert before==ledger(a.output_stage)
 result=install(a.output_stage,a.transport_stage)
 assert ledger(a.prior_stage)==before
 print(json.dumps({'prior_source_ledger':before,'combined_source_ledger':result,'verified_transport_sources':TRANSPORT_PINS},indent=2))
