#!/usr/bin/env python3
from pathlib import Path
import argparse,os,sys,runpy,subprocess,tempfile,hashlib,shutil,json
H=Path(__file__).resolve().parent;P=H.parent;sha=lambda b:hashlib.sha256(b).hexdigest()
def stage(root,mode,fixture):
 for rel,pin in json.loads((H/'BLOOD-SOURCE-PINS.json').read_text()).items():assert sha((P/rel).read_bytes())==pin,rel
 prior=P/'pruning-utxo-position-advance-differential'
 # Exact previous source and generated original corpus. Prior native
 # stage is reused without older test-only helper/checks.
 z=runpy.run_path(str(prior/'run_blood.py'),run_name='previous_position_stage');z['stage'](root,'native'if mode in ('native','cli')else'vm',fixture)
 a=root/'adapter';r=root/'relative'
 m=a/'package.blood';m.write_text(m.read_text().replace('test_caps:[.Fs]','test_caps:[.Fs,.Env]'))
 if mode in ('native','cli'):
  for p in [a/'native_tests.blood',r/'native_checks.blood']:p.unlink()
 (r/'controls.blood').unlink()
 shutil.copyfile(H/'position_hint.blood',r/'position_hint.blood')
 for n in ['recovery.blood','disk.blood','gold.blood','controls.blood']+(['native_tests.blood']if mode=='native'else[]):shutil.copyfile(H/n,a/n)
 if mode=='cli':
  shutil.copytree(H/'app',root/'app');m=root/'workspace.blood';m.write_text(m.read_text().replace('"adapter"','"adapter","app"'))
def main():
 p=argparse.ArgumentParser();p.add_argument('--engine',choices=['vm','native','privacy','cli'],required=True);p.add_argument('--fixture',type=Path);p.add_argument('--keep',type=Path);x=p.parse_args()
 B=os.environ.get('BLOOD','blood');os.environ.update(BLOOD_OFFLINE='1',BLOOD_TOOLCHAIN_AUTO='0',BLOOD_NO_VERDICT_CACHE='1')
 if x.engine in ('native','cli'):subprocess.run([sys.executable,str(H/'oracle.py'),'--fixture',str(x.fixture)],check=True)
 def run(root):
  root.mkdir();stage(root,x.engine,x.fixture)
  if x.engine in ('native','cli'):
   manifest=''.join(f'{sha(p.read_bytes())}  {p.relative_to(root)}\n'for p in sorted(root.rglob('*.blood'))if p.is_file());assert manifest==(H/('STAGED-NATIVE-SHA256.txt'if x.engine=='native'else'STAGED-CLI-SHA256.txt')).read_text()
  for cmd in [('check','adapter'),('lint','adapter')]:subprocess.run([B,*cmd],cwd=root,check=True)
  if x.engine=='cli':
   for args in [('check','app'),('lint','app'),('build','kaspa.archive_pruning_recovery_cli.main','--release','-o',str(root/'recovery-cli'))]:subprocess.run([B,*args],cwd=root,check=True)
   subprocess.run([sys.executable,str(H/'process_verify.py'),'--binary',str(root/'recovery-cli'),'--inputs',str(root),'--root',str(root/'process-lab')],check=True)
  elif x.engine!='privacy':subprocess.run([B,'test','adapter','--engine',x.engine,'--timeout','1200'],cwd=root,check=True)
  else:
   p=root/'rogue';p.mkdir();m=root/'workspace.blood';m.write_text(m.read_text().replace('"adapter"','"adapter","rogue"'))
   (p/'package.blood').write_text('Package{name:"rogue",src:".",caps:[.Fs],deps:[Dep{name:"kaspa_scalable_pruning_proof_context",caps:[.Fs]}]}\n')
   for code in ['pub fn fake(a:kaspa.scalable_proof.RecoverySource)->Vec<u8>{a.binding.clone()}','pub fn fake(a:kaspa.scalable_proof.RecoveryState)->Vec<u8>{a.marker.clone()}','pub fn fake(a:kaspa.scalable_proof.RecoveryPlan)->kaspa.scalable_proof.RecoveryState{a.next.clone()}','pub fn fake(d:[u8])->Vec<u8>{kaspa.scalable_proof.rec_pointer(d)}']:
    (p/'rogue.blood').write_text('namespace external.rogue\n'+code+'\n');z=subprocess.run([B,'check','rogue'],cwd=root,capture_output=True,text=True);assert z.returncode!=0 and ('privacy_violation'in z.stdout+z.stderr or 'sealed_'in z.stdout+z.stderr or 'unbound_name'in z.stdout+z.stderr),z.stdout+z.stderr;print('external archive pruning recovery bypass refused')
 if x.keep:run(x.keep.resolve())
 else:
  with tempfile.TemporaryDirectory(prefix='blood-archive-position-recovery-',dir=os.environ.get('TMPDIR'))as t:run(Path(t)/'ws')
if __name__=='__main__':main()
