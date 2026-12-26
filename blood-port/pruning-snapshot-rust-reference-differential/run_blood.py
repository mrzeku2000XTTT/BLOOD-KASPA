#!/usr/bin/env python3
from pathlib import Path
import json,hashlib,os,sys,runpy,subprocess,tempfile,argparse,shutil
H=Path(__file__).resolve().parent;P=H.parent;sha=lambda b:hashlib.sha256(b).hexdigest()
Q=P/'kip21-smt-proof-stream'
def stage(root,mode,fixture):
 prior=runpy.run_path(str(Q/'verify.py'),run_name='previous_verified_smt_stage');prior['pin'](False);prior['stage'](root,False)
 # Reuse exact prior staged core & verified dependencies, no old actor or
 # previous test replay. This new module has only mathematical fixtures.
 (root/'smt/tests.blood').unlink();(root/'smt/vectors.blood').unlink()
 m=json.loads((root/'workspace.blood').read_text().split('members: ',1)[1].split(', toolchain:',1)[0]);m.append('snapshot')
 (root/'workspace.blood').write_text('Workspace { members: '+json.dumps(m)+', toolchain: "0.0.22" }\n')
 s=root/'snapshot';s.mkdir();(s/'package.blood').write_text('Package{name:"kaspa_snapshot_math",src:".",caps:[.Fs],test_caps:[.Fs],deps:[Dep{name:"kaspa_kip21_smt_proof_stream",caps:[.Fs]},Dep{name:"kaspa_peer_pruning_wire_sync",caps:[.Fs]},Dep{name:"kaspa_pruning_utxo_import",caps:[.Fs]},Dep{name:"kaspa_peer_message_stream"},Dep{name:"kaspa_header_parser"},Dep{name:"kaspa_utxo_state"},Dep{name:"kaspa_utxo_commitment"}]}\n')
 for z in ['snapshot.blood','controls.blood']+(['native_tests.blood']if mode=='native'else[]):shutil.copyfile(H/z,s/z)
 if mode=='native':
  for x in fixture.glob('point*.bin'):shutil.copyfile(x,root/x.name)
 return m
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--stage',required=True,type=Path);a.add_argument('--engine',choices=['vm','native','privacy'],required=True);x=a.parse_args()
 subprocess.run([sys.executable,str(H/'compare.py'),'--stage',str(x.stage.resolve()),'--check'],check=True)
 B=os.environ.get('BLOOD','blood');os.environ.update(BLOOD_OFFLINE='1',BLOOD_TOOLCHAIN_AUTO='0',BLOOD_NO_VERDICT_CACHE='1')
 with tempfile.TemporaryDirectory(prefix='blood-snapshot-math-',dir=os.environ.get('TMPDIR')) as td:
  root=Path(td);m=stage(root,x.engine,x.stage)
  for cmd in [('check','snapshot'),('lint','snapshot')]:subprocess.run([B,*cmd],cwd=root,check=True)
  if x.engine!='privacy':subprocess.run([B,'test','snapshot','--engine',x.engine,'--timeout','600'],cwd=root,check=True)
  else:
   q=root/'rogue';q.mkdir();m.append('rogue');(root/'workspace.blood').write_text('Workspace { members: '+json.dumps(m)+', toolchain: "0.0.22" }\n')
   (q/'package.blood').write_text('Package{name:"rogue",src:".",caps:[.Fs],deps:[Dep{name:"kaspa_snapshot_math",caps:[.Fs]}]}\n')
   for code in ['pub fn fake(r:kaspa.snapshot_math.Report)->kaspa.snapshot_math.Review{kaspa.snapshot_math.Review{report:r,plan:[]}}','pub fn fake(r:kaspa.snapshot_math.Review)->kaspa.snapshot_math.Report{r.report.clone()}']:
    (q/'rogue.blood').write_text('namespace external.rogue\n'+code+'\n');z=subprocess.run([B,'check','rogue'],cwd=root,capture_output=True,text=True);assert z.returncode!=0 and ('privacy_violation'in z.stdout+z.stderr or 'sealed_'in z.stdout+z.stderr),z.stdout+z.stderr;print('external sealed snapshot review access refused')
