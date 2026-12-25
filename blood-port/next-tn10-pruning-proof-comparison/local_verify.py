#!/usr/bin/env python3
"""Actual authenticated local genesis defender and genuine cropped challenger gate."""
import argparse,hashlib,os,runpy,shutil,subprocess,tempfile
from pathlib import Path
H=Path(__file__).resolve().parent;P=H.parent
def pin(path,digest):b=path.read_bytes();assert hashlib.sha256(b).hexdigest()==digest,path;return b
def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--blood',default='blood');ap.add_argument('--engine',choices=['native','vm'],default='native');a=ap.parse_args()
 prior=P/'next-tn10-dag-context-integration/verify.py'
 pin(prior,'b0e640391e6e512d9a5a221bda1ded76b41b3e6046adbbf2479b977a3bd32399')
 dag=runpy.run_path(str(prior))
 prior=P/'next-tn10-pruning-proof-levels/verify.py'
 pin(prior,'025c2df58f8979f88c89bd96abcc90bac7abac16b699e438e632a69e8339ac0a')
 lvl=runpy.run_path(str(prior))
 pin(P/'tn10-header-bundle-context/pow_oracle.py','ba566de5a1d55509d82898719fde88c6013cce6e27365e98e12d1b254a091aa7')
 po=runpy.run_path(str(P/'tn10-header-bundle-context/pow_oracle.py'))
 rows=lvl['fixtures']([7,162],po)
 text=['namespace kaspa.tn10_local_authority',
 'test "actual local stored defender refuses incomplete real non-genesis challenger before genesis fallback" {',
 'let .Some(a)=local() else{assert false;return}',
 'let pin=unhex(b"f9d5a8fc97ba41b4f6c7b9bcc6e8bb179c89a5910f95e686ac59edafab12402e")',
 'let inputs:Vec<kaspa.pruningproofstructure.ClaimedHeader>=[]']
 for i,r in enumerate(rows):
  text +=[f'let .Some(h{i})=kaspa.header.parse_preimage(unhex(b"{r["raw"].hex()}")) else{{assert false;return}}',
          f'inputs.push(kaspa.pruningproofstructure.ClaimedHeader{{header:move h{i},claimed_hash:unhex(b"{r["id"]}")}})']
 text += [
  'let .Ok(c)=kaspa.pruningproofstructure.open_slice(inputs) else{assert false;return}',
  'let view:Vec<kaspa.pruningproofstructure.SliceInput>=[kaspa.pruningproofstructure.SliceInput{level:21,rows:[0,1]}]',
  'assert kaspa.tn10_pruning_comparison.compare_cropped(a,c,view,1,pin) is .Err(.NoDefenderProof)',
  'assert attest_genesis_pruning(mut a,pin) is .Ok(_)',
  'let summary=local_summary(a)',
  'assert kaspa.tn10_pruning_comparison.compare_cropped(a,c,view,1,Vec.filled(32,0u8)) is .Err(.DefenderBinding)',
  'let .Ok(blocked)=kaspa.tn10_pruning_comparison.compare_cropped(a,c,view,1,pin) else{assert false;return}',
  'assert blocked.defender_proof_pin==pin && blocked.defender_checkpoint_image_pin==summary.checkpoint_image_sha256',
  'assert blocked.defender_pruning_point==summary.genesis_id && blocked.locally_authenticated_rows==1',
  'assert blocked.challenger_levels==1 && blocked.challenger_required_levels==251 && blocked.challenger_qualifying_levels==0 && blocked.challenger_anchor_rows==[0]',
  'assert !blocked.actual_comparison_performed && !blocked.superiority_receipt_issued && !blocked.import_allowed',
  'assert local_status(a,summary.genesis_id) is .AuthenticatedLocalGenesisBody && local_summary(a).known_status_rows==1',
  'assert !local_summary(a).current_history_authenticated && !local_summary(a).proof_adoption_allowed',
  '}']
 env=dict(os.environ,BLOOD_OFFLINE='1',BLOOD_TOOLCHAIN_AUTO='0',BLOOD_NO_VERDICT_CACHE='1',PYTHONDONTWRITEBYTECODE='1')
 def run(cmd,**kw):return subprocess.run(cmd,env=env,check=True,**kw)
 with tempfile.TemporaryDirectory(prefix='tn10-local-proof-comparison-') as t:
  w=Path(t);dag['stage'](w,'\n'.join(text)+'\n')
  p=P/'next-tn10-pruning-proof-levels/slices.blood'
  (w/'pruning/proof_slices.blood').write_bytes(pin(p,'3b17292eac40dce7ea92431ecbac3bb49a7e81c4ee3ee9bae6b72df240dbc9d4'))
  f=w/'pruning/package.blood';s=f.read_text();assert s.count('deps:[')==1
  f.write_text(s.replace('deps:[','deps:[Dep{name:"kaspa_dag_state_replay"},',1))
  shutil.copyfile(H/'local_gate.blood',w/'node/pruning_local_gate.blood')
  print('actual canonical local genesis capture & 251-level proof seal; actual archived rows 7 and 162, level 21 only, fail closed before positive genesis fallback',flush=True)
  for cmd in (['check','node'],['lint','node'],['test','node','--engine',a.engine,'--timeout','180']):
   run([a.blood,*cmd],cwd=w)
if __name__=='__main__':main()
