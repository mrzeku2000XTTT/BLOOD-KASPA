"""Exact previously verified native compact status plus staged current contract."""
from pathlib import Path
import hashlib,json,importlib.util,shutil,sys,argparse
H=Path(__file__).resolve().parent;P=H.parent;R=P.parent;sys.dont_write_bytecode=True
A=P/'tn10-unified-compacted-evidence';C=P/'tn10-current-pruning-predecessor-contract';M=P/'current-mls-state-gate';G=P/'scalable-pruning-proof-context';Q=P/'pruning-proof-rust-reference-differential'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def load(n,p):
 s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);sys.modules[n]=m;s.loader.exec_module(m);return m
def sources(write=False):
 for l in (C/'PACKAGE-SHA256.txt').read_text().splitlines():
  h,n=l.split('  ');assert sha(C/n)==h,n
 assert sha(C/'contract.blood')=='e1cf4739c292e47e4698891c3c6357aaab6544960d28af4aeb828f9e5f57d5f4'
 assert sha(C/'VERIFICATION.json')=='b1b65b32f4fcf3c62460ea1b1897297c481a192bc0b1e5aaa1a2e7d0b0999ef6'
 assert sha(Q/'compact_mls.blood')=='d0828261ffdfca8197d31fecd5aee8c4cb74a4e7c87db3f00af2d53c7f3faf46'
 assert sha(M/'mls_gate.blood')=='357cdf0230866d55455cf658cbfb818ff359d6b2f763c24072676b12845b2fc3'
 assert sha(M/'state_gate.blood')=='3a01b9adc2ae3821b47f7d69c225fa7f38a581ff762d2d14b235604380c84371'
 files=[A/f for f in ('stage.py','PATCH-RECEIPT.json','compact_bridge.blood','VERIFICATION.json')]
 files += [C/f for f in ('contract.blood','package.blood','PACKAGE-SHA256.txt','SOURCE-SHA256.txt','VERIFICATION.json')]
 files += [M/f for f in ('mls_gate.blood','state_gate.blood','package.blood','source-receipt.json')]
 files += [G/f for f in ('context.blood','coloring.blood','apply.blood')]
 files += [P/'archive-pruning-proof-descriptor-builder/builder.blood',Q/'compact_mls.blood',P/'kip21-smt-proof-stream/core/smt.blood',P/'kip21-smt-proof-stream/core/package.blood',
  P/'tn10-unified-current-mls-base/stage.py',P/'genesis-wire-pruning-authority/generate.py',P/'genesis-wire-pruning-authority/source-receipt.json',
  P/'peer-pruning-wire-sync/ACTUAL-GENESIS-PROOF.json',P/'peer-pruning-wire-sync/ACTUAL-GENESIS-REFUSALS.json',
  P/'tn10-compacted-evidence-store/oracle.json',P/'tn10-public-capture32-adapter/fixture-manifest.json',P/'tn10-durable-evidence-capacity/oracle.json']
 files += [f for f in H.glob('*')if f.is_file() and f.suffix in ('.blood','.py')]+[H/'FIXTURES.json']
 s=''.join(f'{sha(z)}  {z.relative_to(R)}\n'for z in sorted(set(files)));p=H/'SOURCE-SHA256.txt'
 if write:p.write_text(s)
 else:assert p.read_text()==s,'source pin mismatch'
 print('exact source pins',len(s.splitlines()),flush=True)
def stage(root,write=False):
 old=load('prior_compact_stage',A/'stage.py');r=old.stage(root)
 assert json.dumps(r,indent=2,sort_keys=True)+'\n'==(A/'PATCH-RECEIPT.json').read_text()
 # Same scaled MLS source additions and dependency adaptations as earlier
 # actual native genesis base overlay, plus the compact comparator type.
 m=root/'scaled-mls';m.mkdir();k=root/'kip21-smt';k.mkdir()
 for f in ('context.blood','apply.blood','coloring.blood'):shutil.copyfile(G/f,m/f)
 for f in ('mls_gate.blood','state_gate.blood'):shutil.copyfile(M/f,m/f)
 shutil.copyfile(P/'archive-pruning-proof-descriptor-builder/builder.blood',m/'builder.blood')
 shutil.copyfile(Q/'compact_mls.blood',m/'compact_mls.blood')
 for f in ('smt.blood','package.blood'):shutil.copyfile(P/'kip21-smt-proof-stream/core'/f,k/f)
 for f in ('pow.blood','target.blood'):assert (root/'pow'/f).read_bytes()==(P/'pow-validation'/f).read_bytes()
 s=(M/'package.blood').read_text();assert s.count('kaspa_public_pow_validation')==1;(m/'package.blood').write_text(s.replace('kaspa_public_pow_validation','kaspa_pow'))
 d=root/'pruning-contract';d.mkdir()
 for f in ('package.blood','contract.blood'):shutil.copyfile(C/f,d/f)
 a=root/'native-acquire';shutil.copyfile(H/'readiness_bridge.blood',a/'pruning_readiness.blood')
 f=a/'package.blood';s=f.read_text();f.write_text(s.replace('deps:[','deps:[Dep{name:"kaspa_tn10_current_pruning_predecessor_contract",caps:[.Fs]},Dep{name:"kaspa_scalable_pruning_proof_context",caps:[.Fs]},Dep{name:"kaspa_peer_pruning_wire_sync",caps:[.Fs]},Dep{name:"kaspa_genesis_wire_pruning_authority",caps:[.Fs]},',1))
 f=a/'bridge.blood';s=f.read_text();needle='let cmd=std.sys.Env.arg(4)';assert s.count(needle)==1;f.write_text(s.replace(needle,needle+'\n if cmd==.Some("compact-pruning-readiness")||cmd==.Some("compact-pruning-adopt"){return compact_pruning_readiness_command()}',1))
 f=root/'native-node/unified_entry.blood';s=f.read_text();needle='(candidate evidence only; separate from native lifecycle)';assert s.count(needle)==1;f.write_text(s.replace(needle,needle+'\\n--offline-acquire <compact-prefix> <roster-file> <roster-sha256> compact-pruning-readiness|compact-pruning-adopt <reference-pin> <expected-active-compact-digest> [distinct-native-prefix genesis-capture-file genesis-capture-pin] (read-only, no current adoption)',1))
 w=root/'workspace.blood';s=w.read_text();ms=json.loads(s.split('members: ',1)[1].split(', toolchain:',1)[0])+['scaled-mls','kip21-smt','pruning-contract'];w.write_text('Workspace { members: '+json.dumps(sorted(set(ms)))+', toolchain: "0.0.22" }\n')
 actual={str(x.relative_to(root)):sha(x)for x in root.rglob('*')if x.is_file()and '.blood'not in x.relative_to(root).parts and(x.suffix=='.blood'or x.name=='LICENSE')}
 text=''.join(f'{actual[k]}  {k}\n' for k in sorted(actual));q=H/'STAGED-SHA256.txt'
 if write:q.write_text(text)
 else:assert q.read_text()==text,'stage pin mismatch'
 print('exact unified compact-pruning readiness staged',len(actual),flush=True)
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--stage',type=Path,required=True);a.add_argument('--write-pins',action='store_true');o=a.parse_args();sources(o.write_pins);stage(o.stage,o.write_pins)
