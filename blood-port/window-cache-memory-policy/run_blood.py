#!/usr/bin/env python3
from pathlib import Path
import argparse,os,subprocess,tempfile,shutil
H=Path(__file__).resolve().parent
def main():
 a=argparse.ArgumentParser();a.add_argument('--engine',choices=['vm','native','privacy'],required=True);x=a.parse_args()
 B=os.environ.get('BLOOD','blood');os.environ.update(BLOOD_OFFLINE='1',BLOOD_TOOLCHAIN_AUTO='0',BLOOD_NO_VERDICT_CACHE='1')
 with tempfile.TemporaryDirectory(prefix='blood-window-policy-',dir=os.environ.get('TMPDIR'))as t:
  r=Path(t);p=r/'policy';p.mkdir()
  for f in ['policy.blood','gold.blood','controls.blood']:shutil.copyfile(H/f,p/f)
  (p/'package.blood').write_text('Package{name:"kaspa_window_cache_memory_policy",src:".",caps:[]}\n');(r/'workspace.blood').write_text('Workspace{members:["policy"],toolchain:"0.0.22"}\n')
  for cmd in [('check','policy'),('lint','policy')]:subprocess.run([B,*cmd],cwd=r,check=True)
  if x.engine!='privacy':subprocess.run([B,'test','policy','--engine',x.engine,'--timeout','300'],cwd=r,check=True)
  else:
   q=r/'rogue';q.mkdir();(r/'workspace.blood').write_text('Workspace{members:["policy","rogue"],toolchain:"0.0.22"}\n');(q/'package.blood').write_text('Package{name:"rogue",src:".",caps:[],deps:[Dep{name:"kaspa_window_cache_memory_policy"}]}\n')
   for code in ['pub fn fake(mut s:kaspa.window_policy.State){s.tracked_size=0}','pub fn fake(s:kaspa.window_policy.State,r:kaspa.window_policy.Report)->kaspa.window_policy.Transition{kaspa.window_policy.Transition{state:s.clone(),report:r.clone()}}','pub fn fake(mut t:kaspa.window_policy.Transition){t.report.evicted=[]}']:
    (q/'rogue.blood').write_text('namespace external.rogue\n'+code+'\n');v=subprocess.run([B,'check','rogue'],cwd=r,capture_output=True,text=True);assert v.returncode!=0 and any(k in v.stdout+v.stderr for k in ['privacy_violation','sealed_','unbound_name']),v.stdout+v.stderr;print('external raw policy state/transition bypass denied')
if __name__=='__main__':main()
