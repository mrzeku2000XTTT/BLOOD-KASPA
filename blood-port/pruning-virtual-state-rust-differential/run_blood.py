#!/usr/bin/env python3
from pathlib import Path
import argparse,json,os,sys,runpy,subprocess,tempfile,hashlib,shutil
H=Path(__file__).resolve().parent;P=H.parent;sha=lambda b:hashlib.sha256(b).hexdigest()
Q=P/'pruning-point-transactions-rust-differential'
EXTRA={'sequence-commit':['package','primitive','tags','short_hash'],'active-sequence-state':['package','state'],'difficulty':['package','target']}
def stage(root,mode,fixture):
 for k,v in json.loads((H/'BLOOD-SOURCE-PINS.json').read_text()).items():assert sha((P/k).read_bytes())==v,k
 prior=runpy.run_path(str(Q/'run_blood.py'),run_name='previous_point_stage');m=prior['stage'](root,'vm',fixture)
 h=root/'history';(h/'controls.blood').unlink()
 for k,names in EXTRA.items():
  d=root/k;d.mkdir();m.append(k)
  for n in names:shutil.copyfile(P/k/(n+'.blood'),d/(n+'.blood'))
 seq=root/'sequence-commit/package.blood';seq.write_text(seq.read_text().replace('  toolchain: "0.0.22"\n',''))
 w=root/'window';w.mkdir();m.append('window');raw=(P/'archive-context-windows/windows.blood').read_text()
 # Exact sampled target/PMT method subset, no graph-reconstruction or
 # unrelated archive dependencies needed (memberships source-pinned).
 (w/'window.blood').write_text(raw[:raw.index('fn keep_top(')])
 (w/'package.blood').write_text('Package{name:"kaspa_sampled_window_math",src:".",caps:[],deps:[Dep{name:"kaspa_compact_target"}]}\n')
 p=h/'package.blood';s=p.read_text().replace('deps:[','deps:[Dep{name:"kaspa_sampled_window_math"},Dep{name:"kaspa_active_sequence_state"},Dep{name:"kaspa_sequence_commit"},',1);p.write_text(s)
 for k in ['virtual.blood','virtual_gold.blood','virtual_window_gold.blood','controls.blood']+(['native_tests.blood']if mode=='native'else[]):shutil.copyfile(H/k,h/('virtual_native_tests.blood'if k=='native_tests.blood'else k))
 (root/'workspace.blood').write_text('Workspace { members: '+json.dumps(m)+', toolchain: "0.0.22" }\n')
 if mode=='native':
  for x in fixture.glob('point*-wire*.bin'):shutil.copyfile(x,root/x.name)
 return m
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--stage',required=True,type=Path);a.add_argument('--engine',choices=['vm','native','privacy'],required=True);a.add_argument('--keep',type=Path);x=a.parse_args()
 B=os.environ.get('BLOOD','blood');os.environ.update(BLOOD_OFFLINE='1',BLOOD_TOOLCHAIN_AUTO='0',BLOOD_NO_VERDICT_CACHE='1')
 def run(root):
  m=stage(root,x.engine,x.stage)
  for cmd in [('check','history'),('lint','history')]:subprocess.run([B,*cmd],cwd=root,check=True)
  if x.engine!='privacy':subprocess.run([B,'test','history','--engine',x.engine,'--timeout','600'],cwd=root,check=True)
  else:
   q=root/'rogue';q.mkdir();m.append('rogue');(root/'workspace.blood').write_text('Workspace { members: '+json.dumps(m)+', toolchain: "0.0.22" }\n')
   (q/'package.blood').write_text('Package{name:"rogue",src:".",caps:[.Fs],deps:[Dep{name:"kaspa_historical_indexed_state_replay",caps:[.Fs]}]}\n')
   for code in ['pub fn fake(r:kaspa.historical_indexed.VirtualReport)->kaspa.historical_indexed.VirtualReview{kaspa.historical_indexed.VirtualReview{report:r}}','pub fn fake(r:kaspa.historical_indexed.VirtualReview)->kaspa.historical_indexed.VirtualReport{r.report.clone()}']:
    (q/'rogue.blood').write_text('namespace external.rogue\n'+code+'\n');z=subprocess.run([B,'check','rogue'],cwd=root,capture_output=True,text=True);assert z.returncode!=0 and ('privacy_violation'in z.stdout+z.stderr or 'sealed_'in z.stdout+z.stderr),z.stdout+z.stderr;print('external sealed virtual review access refused')
 if x.keep:
  root=x.keep.resolve();root.mkdir();run(root)
 else:
  with tempfile.TemporaryDirectory(prefix='blood-pruning-virtual-',dir=os.environ.get('TMPDIR')) as td:run(Path(td))
