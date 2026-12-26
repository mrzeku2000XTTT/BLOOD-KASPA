#!/usr/bin/env python3
from pathlib import Path
import os,sys,runpy,subprocess,tempfile,hashlib,json,shutil,argparse
H=Path(__file__).resolve().parent;P=H.parent;sha=lambda b:hashlib.sha256(b).hexdigest()
def stage(root,mode,fixture=None,lab=None):
 for f,pin in json.loads((H/'PRIOR-PINS.json').read_text()).items():assert sha((P/f).read_bytes())==pin,f
 r=runpy.run_path(str(P/'current-pruning-recovery-prerequisite/run_blood.py'),run_name='prior_stage');r['stage'](root,mode if mode=='native'else 'vm',fixture,lab)
 v=root/'contract'
 (v/'controls.blood').unlink()
 if mode=='native':(v/'native_tests.blood').unlink()
 for f in ['resume.blood','gold.blood']+(['native_tests.blood']if mode=='native'else []):shutil.copyfile(H/f,v/f)
def main():
 p=argparse.ArgumentParser();p.add_argument('--engine',choices=['vm','native','privacy'],required=True);p.add_argument('--fixture',type=Path);p.add_argument('--recovery-lab',type=Path);p.add_argument('--keep',type=Path);p.add_argument('--write-staged-pins',action='store_true');x=p.parse_args()
 B=os.environ.get('BLOOD','blood');os.environ.update(BLOOD_OFFLINE='1',BLOOD_TOOLCHAIN_AUTO='0',BLOOD_NO_VERDICT_CACHE='1')
 def run(root):
  root.mkdir();stage(root,x.engine,x.fixture,x.recovery_lab)
  if x.engine=='native':
   m=''.join(f'{sha(p.read_bytes())}  {p.relative_to(root)}\n'for p in sorted(root.rglob('*.blood'))if p.is_file())
   if x.write_staged_pins:(H/'STAGED-SHA256.txt').write_text(m)
   else:assert m==(H/'STAGED-SHA256.txt').read_text()
   before={p.name:sha(p.read_bytes())for p in (root/'archive-lab').iterdir()};assert len(before)==9
  for cmd in [('check','contract'),('lint','contract')]:subprocess.run([B,*cmd],cwd=root,check=True)
  if x.engine!='privacy':subprocess.run([B,'test','contract','--engine',x.engine,'--timeout','900'],cwd=root,check=True)
  else:
   p=root/'rogue';p.mkdir();m=root/'workspace.blood';m.write_text(m.read_text().replace('"contract"','"contract","rogue"'))
   (p/'package.blood').write_text('Package{name:"rogue",src:".",caps:[.Fs],deps:[Dep{name:"kaspa_tn10_current_pruning_predecessor_contract",caps:[.Fs]}]}\n')
   for code in ['pub fn fake(a:kaspa.tn10_pruning_predecessor.CurrentResumeHandoff)->kaspa.tn10_pruning_predecessor.CurrentResumeReport{a.report.clone()}','pub fn fake()->kaspa.tn10_pruning_predecessor.CurrentResumePermit{kaspa.tn10_pruning_predecessor.CurrentResumePermit{impossible:[]}}','pub fn fake(mut a:kaspa.tn10_pruning_predecessor.CurrentResumeHandoff){a.report.current_import_allowed=true}']:
    (p/'rogue.blood').write_text('namespace external.rogue\n'+code+'\n');z=subprocess.run([B,'check','rogue'],cwd=root,capture_output=True,text=True);assert z.returncode!=0 and any(k in z.stdout+z.stderr for k in ['privacy_violation','sealed_','unbound_name']),z.stdout+z.stderr;print('external current resume bypass refused')
  if x.engine=='native':
   assert before=={p.name:sha(p.read_bytes())for p in (root/'archive-lab').iterdir()}
   assert before=={k:sha((x.recovery_lab/k).read_bytes())for k in before};print('9 original and 9 copied archived recovery files unchanged')
 if x.keep:run(x.keep.resolve())
 else:
  with tempfile.TemporaryDirectory(prefix='blood-current-ibd-resume-',dir=os.environ.get('TMPDIR'))as t:run(Path(t)/'ws')
if __name__=='__main__':main()
