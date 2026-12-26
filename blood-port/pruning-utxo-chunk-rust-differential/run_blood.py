#!/usr/bin/env python3
from pathlib import Path
import json,hashlib,os,sys,runpy,subprocess,tempfile,argparse,shutil
H=Path(__file__).resolve().parent;P=H.parent
Q=P/'peer-pruning-wire-sync'
def stage(root,mode,fixture):
 prior=runpy.run_path(str(Q/'verify_pruning.py'),run_name='previous_verified_pruning_stage');prior['pinned'](False);prior['stage'](root,False)
 (root/'wire/tests.blood').unlink();(root/'wire/vectors.blood').unlink()
 m=json.loads((root/'workspace.blood').read_text().split('members: ',1)[1].split(', toolchain:',1)[0]);m.append('prefix')
 (root/'workspace.blood').write_text('Workspace { members: '+json.dumps(m)+', toolchain: "0.0.22" }\n')
 s=root/'prefix';s.mkdir();(s/'package.blood').write_text('Package{name:"kaspa_utxo_prefix",src:".",caps:[.Fs],test_caps:[.Fs],deps:[Dep{name:"kaspa_peer_pruning_wire_sync",caps:[.Fs]},Dep{name:"kaspa_pruning_utxo_import",caps:[.Fs]},Dep{name:"kaspa_peer_message_stream"},Dep{name:"kaspa_utxo_key_codec"},Dep{name:"kaspa_utxo_value_codec"},Dep{name:"kaspa_utxo_state"},Dep{name:"kaspa_utxo_commitment"}]}\n')
 for z in ['prefix.blood','controls.blood','golden.blood']+(['native_tests.blood']if mode=='native'else[]):shutil.copyfile(H/z,s/z)
 if mode=='native':
  for x in fixture.glob('point*-wire*.bin'):shutil.copyfile(x,root/x.name)
 return m
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--stage',required=True,type=Path);a.add_argument('--engine',choices=['vm','native','privacy'],required=True);a.add_argument('--keep',type=Path);x=a.parse_args()
 subprocess.run([sys.executable,str(H/'compare.py'),'--stage',str(x.stage.resolve())],check=True)
 B=os.environ.get('BLOOD','blood');os.environ.update(BLOOD_OFFLINE='1',BLOOD_TOOLCHAIN_AUTO='0',BLOOD_NO_VERDICT_CACHE='1')
 def run(root):
  m=stage(root,x.engine,x.stage)
  for cmd in [('check','prefix'),('lint','prefix')]:subprocess.run([B,*cmd],cwd=root,check=True)
  if x.engine!='privacy':subprocess.run([B,'test','prefix','--engine',x.engine,'--timeout','600'],cwd=root,check=True)
  else:
   q=root/'rogue';q.mkdir();m.append('rogue');(root/'workspace.blood').write_text('Workspace { members: '+json.dumps(m)+', toolchain: "0.0.22" }\n')
   (q/'package.blood').write_text('Package{name:"rogue",src:".",caps:[.Fs],deps:[Dep{name:"kaspa_utxo_prefix",caps:[.Fs]}]}\n')
   for code in ['pub fn fake(r:kaspa.utxo_prefix.Report)->kaspa.utxo_prefix.WireReview{kaspa.utxo_prefix.WireReview{report:r}}','pub fn fake(r:kaspa.utxo_prefix.Stage)->Vec<u8>{r.physical.clone()}']:
    (q/'rogue.blood').write_text('namespace external.rogue\n'+code+'\n');z=subprocess.run([B,'check','rogue'],cwd=root,capture_output=True,text=True);assert z.returncode!=0 and ('privacy_violation'in z.stdout+z.stderr or 'sealed_'in z.stdout+z.stderr),z.stdout+z.stderr;print('external sealed prefix access refused')
 if x.keep:
  root=x.keep.resolve();root.mkdir();run(root)
 else:
  with tempfile.TemporaryDirectory(prefix='blood-utxo-prefix-',dir=os.environ.get('TMPDIR')) as td:run(Path(td))
