#!/usr/bin/env python3
"""Exact previous single-running node + independently verified read-only
local genesis/current import/pruning history gates. No new state writer."""
import argparse,hashlib,importlib.util,shutil,sys,json
from pathlib import Path
H=Path(__file__).resolve().parent;P=H.parent;U=P/'tn10-unified-running-witness-node';I=P/'tn10-current-checkpoint-import-gate';G=P/'pruning-trusted-history-gate'
sys.dont_write_bytecode=True
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def load(n,p):
 s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);sys.modules[n]=m;s.loader.exec_module(m);return m
def stage(root):
 for row in (U/'SOURCE-SHA256.txt').read_text().splitlines():
  d,n=row.split('  ');assert sha(U/n)==d
 assert sha(I/'gate.blood')=='378a2c30ec16a28177eb25f61dd1de1fc6b78cc23e98ea4494ec7b5a89576a27'
 assert sha(I/'oracle.json')=='2c4a02110cae6369f6edf6211f4c435e68faf738bbe0fc7c6f0d9b81a4e57e15'
 assert sha(I/'VERIFICATION.md')=='7adb77b88ff752c137004c15ba1b1ebe0ccb00ab7858e4c3a6da3102c44fa1af'
 assert sha(G/'gate.blood')=='9aa4123f4bce2b8c2bdc94551bc788597693d36fe11e593e26be533a1cbb7f58'
 assert sha(G/'layout.blood')=='0892d3f74a2e83d110d3dc0d13c43cbc416bbe24693e26c11da343b03571fca0'
 assert sha(G/'segment.blood')=='4b7b3aabba3d829b0eef4657805d4b67cf03fab92d2104cd3287e1ed4d806afe'
 assert sha(G/'source-receipt.json')=='286c2cba8fee41419119fc507b9f7d268b0907e787f7a1e58ea0d2f5a8fb391d'
 old=load('running_node',U/'stage.py');old.stage(root)
 pi=root/'pruning-import';pi.mkdir();gate=root/'current-import';gate.mkdir();hist=root/'pruning-history';hist.mkdir()
 for n in ('package.blood','importer.blood','chunk.blood'):shutil.copyfile(P/'pruning-utxo-import'/n,pi/n)
 for n in ('package.blood','gate.blood'):shutil.copyfile(I/n,gate/n)
 for n in ('package.blood','gate.blood','layout.blood','segment.blood'):shutil.copyfile(G/n,hist/n)
 ac=root/'native-acquire';shutil.copyfile(H/'app/state_review.blood',ac/'state_review.blood')
 shutil.copyfile(H/'app/state_tests.blood',ac/'state_tests.blood')
 f=ac/'package.blood';v=f.read_text();assert v.count('deps:[')==1
 f.write_text(v.replace('deps:[','deps:[Dep{name:"kaspa_tn10_current_checkpoint_import_gate",caps:[.Fs]},Dep{name:"kaspa_pruning_trusted_history_gate"},',1))
 f=root/'native-node/unified_entry.blood';v=f.read_text();needle='if cmd==.Some("run-witness-service"){return run_witness_service_command()}';assert v.count(needle)==1
 f.write_text(v.replace(needle,needle+'\n   if cmd==.Some("state-readiness"){return kaspa.tn10_native_acquisition.state_readiness_command()}'))
 # Same actual Running process: gate the diagnostic *before* the local
 # genesis-only service is bound. A positive local GenesisState is not
 # a current import or state write capability.
 f=root/'native-node/running_witness_service.blood';v=f.read_text();needle='let h=kaspa.tn10_native_acquisition.running_handle(active)';assert v.count(needle)==1
 f.write_text(v.replace(needle,'''let .Ok(state)=kaspa.tn10_native_acquisition.running_state_readiness(active) else{return err("Exact current import readiness binding refused; preserve open lifecycle")}
 if kaspa.tn10_native_acquisition.emit_state_readiness(state)!=0{return 1}
 '''+needle))
 w=root/'workspace.blood';v=w.read_text();members=json.loads(v.split('members: ',1)[1].split(', toolchain:',1)[0]);members+=['pruning-import','current-import','pruning-history']
 w.write_text('Workspace { members: '+json.dumps(sorted(set(members)))+', toolchain: "0.0.22" }\n')
 if (H/'STAGED-SHA256.txt').exists():
  files=sorted(x for x in root.rglob('*')if x.is_file() and '.blood' not in x.relative_to(root).parts and (x.suffix=='.blood' or x.name=='LICENSE'))
  assert ''.join(f'{sha(x)}  {x.relative_to(root)}\n'for x in files)==(H/'STAGED-SHA256.txt').read_text()
 print('Independent exact local genesis and current-history readiness gates staged into actual running native node; no current import issuer.',flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--stage',type=Path,required=True);a=p.parse_args();a.stage.mkdir(parents=True,exist_ok=True);stage(a.stage)
