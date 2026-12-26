"""Deterministically stage previous exact native current MLS sources + compact refusal."""
from pathlib import Path
import hashlib,json,shutil,sys,argparse,ast
H=Path(__file__).resolve().parent;P=H.parent;R=P.parent;sys.dont_write_bytecode=True
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
M=P/'current-mls-state-gate';G=P/'scalable-pruning-proof-context';Q=P/'pruning-proof-rust-reference-differential'
# Exact existing verified stage roster; no prior process run invoked.
x=ast.parse((M/'run_tests.py').read_text());N=next(q for q in x.body if isinstance(q,ast.Assign) and any(isinstance(v,ast.Name) and v.id=='NAMES' for v in q.targets));NAMES=ast.literal_eval(N.value)
def source_paths():
 z=[]
 for n in NAMES:
  for p in sorted((P/n).glob('*.blood')):
   if p.name.endswith('_tests.blood') or p.name in ('tests.blood','fixtures.blood','protoc_vectors.blood','vectors.blood','fixture_small.blood','fixture.blood'):continue
   if n=='peer-message-stream/stream' and p.name not in ('package.blood','envelope.blood'):continue
   z.append(p)
 z += [M/f for f in ('run_tests.py','source-receipt.json','mls_gate.blood','state_gate.blood','package.blood','wire_fixture.blood')]
 z += [G/f for f in ('context.blood','coloring.blood','apply.blood')]
 z += [P/'archive-pruning-proof-descriptor-builder/builder.blood',Q/'compact_mls.blood',Q/'VERIFICATION.json',Q/'SOURCE-SHA256.txt',
  P/'tn10-header-bundle-context/public-header-bundle.json.gz',P/'live-header-fixtures/fixtures/tn10-getblocks.json',P/'tn10-header-bundle-context/source-receipt.json',P/'tn10-public-capture32-adapter/README.md',
  P/'genesis-wire-pruning-authority/source-receipt.json',P/'peer-pruning-wire-sync/ACTUAL-GENESIS-PROOF.json',P/'peer-pruning-wire-sync/ACTUAL-GENESIS-REFUSALS.json',
  R/'consensus/src/processes/pruning_proof/validate.rs',R/'consensus/src/processes/pruning_proof/mod.rs',R/'consensus/src/processes/pruning_proof/apply.rs',R/'consensus/src/processes/pruning_proof/build.rs',
  R/'protocol/flows/src/ibd/flow.rs',R/'protocol/flows/src/ibd/proof.rs',R/'protocol/flows/src/ibd/trusted_data.rs',R/'consensus/src/model/stores/headers_selected_tip.rs']
 z += [f for f in H.glob('*')if f.is_file() and f.suffix in ('.blood','.py')]+[H/'FIXTURES.json']
 return sorted(set(z))
def sources(write=False):
 assert sha(M/'mls_gate.blood')=='357cdf0230866d55455cf658cbfb818ff359d6b2f763c24072676b12845b2fc3'
 assert sha(M/'state_gate.blood')=='3a01b9adc2ae3821b47f7d69c225fa7f38a581ff762d2d14b235604380c84371'
 for l in (Q/'SOURCE-SHA256.txt').read_text().splitlines():
  h,p=l.split('  ');assert sha(Q/p)==h,p
 # Explicit original pinned Git blobs (receipt compares exact source digest).
 s=''.join(f'{sha(z)}  {z.relative_to(R)}\n'for z in source_paths());p=H/'SOURCE-SHA256.txt'
 if write:p.write_text(s)
 else:assert p.read_text()==s,'source pin mismatch'
 print('exact source pins',len(s.splitlines()),flush=True)
def stage(root,write=False):
 members=[]
 for name in NAMES:
  sub=root/name;sub.mkdir(parents=True);members.append(name)
  for p in sorted((P/name).glob('*.blood')):
   if p.name.endswith('_tests.blood') or p.name in ('tests.blood','fixtures.blood','protoc_vectors.blood','vectors.blood','fixture_small.blood','fixture.blood'):continue
   if name=='peer-message-stream/stream' and p.name not in ('package.blood','envelope.blood'):continue
   shutil.copyfile(p,sub/p.name)
 hp=NAMES[8]
 for name,files in [('tn10-header-bundle-context',{'header':hp,'hash':hp,'parse':hp,'work':'block-work','pow':'pow-validation','target':'pow-validation'}),
 ('pow-validation',{'header':hp}),('pruning-proof-authentication',{'header':hp,'work':'block-work','target':'pow-validation','daa':'tn10-header-bundle-context','candidate':'tn10-header-bundle-context','check':'tn10-header-bundle-context','pow':'pow-validation'})]:
  ds=set()
  for stem,source in files.items():
   orig=root/name/(stem+'.blood');other=root/source/(stem+'.blood');assert orig.read_bytes()==other.read_bytes(),(orig,other);orig.unlink();ds.add(source)
  p=root/name/'package.blood';s=p.read_text()
  names={'block-work':'kaspa_block_work',hp:'kaspa_header_parser','tn10-header-bundle-context':'kaspa_tn10_header_bundle_context','pow-validation':'kaspa_public_pow_validation'}
  p.write_text(s[:s.rfind('}')]+ ' deps:['+ ','.join('Dep {name:"'+names[k]+'"}' for k in sorted(ds))+']\n}\n')
 (root/'peer-message-stream/stream/package.blood').write_text('Package {name:"kaspa_peer_message_stream",src:".",caps:[],deps:[Dep{name:"kaspa_grpc_record"}]}\n')
 p=root/'sequence-commit/package.blood';s=p.read_text();assert s.count('  toolchain: "0.0.22"\n')==1;p.write_text(s.replace('  toolchain: "0.0.22"\n',''))
 d=root/'adapter';d.mkdir();members.append('adapter')
 for f in ('context.blood','apply.blood','coloring.blood'):shutil.copyfile(G/f,d/f)
 for f in ('mls_gate.blood','state_gate.blood','package.blood'):shutil.copyfile(M/f,d/f)
 shutil.copyfile(P/'archive-pruning-proof-descriptor-builder/builder.blood',d/'builder.blood')
 shutil.copyfile(Q/'compact_mls.blood',d/'compact_mls.blood')
 a=root/'contract';a.mkdir();members.append('contract')
 for f in ('package.blood','contract.blood','pins.blood','tests.blood'):shutil.copyfile(H/f,a/f)
 # Exact prior actual genesis fixture, private helper in test namespace only.
 raw=(M/'wire_fixture.blood').read_text();assert raw.startswith('namespace kaspa.scalable_proof\n')
 (a/'genesis_fixture_tests.blood').write_text(raw.replace('namespace kaspa.scalable_proof\n','namespace kaspa.tn10_pruning_predecessor\n',1))
 (root/'workspace.blood').write_text('Workspace {members:'+json.dumps(members)+',toolchain:"0.0.22"}\n')
 s=''.join(f'{sha(z)}  {z.relative_to(root)}\n'for z in sorted(root.rglob('*'))if z.is_file());p=H/'STAGED-SHA256.txt'
 if write:p.write_text(s)
 else:assert p.read_text()==s,'stage pin mismatch'
 print('exact staged pins',len(s.splitlines()),flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--stage',type=Path,required=True);p.add_argument('--write-pins',action='store_true');a=p.parse_args();a.stage.mkdir();sources(a.write_pins);stage(a.stage,a.write_pins)
