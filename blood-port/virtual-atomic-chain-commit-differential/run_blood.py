#!/usr/bin/env python3
from pathlib import Path
import argparse,os,sys,runpy,subprocess,tempfile,hashlib,json,shutil
H=Path(__file__).resolve().parent;P=H.parent;Q=P/'archive-utxo-relative-anchor';sha=lambda b:hashlib.sha256(b).hexdigest()
EXTRA={'sequence-commit':['package','primitive','tags','short_hash'],'active-sequence-state':['package','state'],'storage-codec':['package','key'],'storage-value':['package','value']}
def stage(root,mode,fixture):
 for k,v in json.loads((H/'BLOOD-SOURCE-PINS.json').read_text()).items():assert sha((P/k).read_bytes())==v,k
 prior=runpy.run_path(str(Q/'verify.py'),run_name='previous_relative_stage');prior['source'](False);prior['stage'](root,False)
 h=root/'relative';(h/'tests.blood').unlink();(h/'vectors_tests.blood').unlink()
 m=json.loads((root/'workspace.blood').read_text().split('members:',1)[1].split(',toolchain:',1)[0])
 for k,names in EXTRA.items():
  d=root/k;d.mkdir();m.append(k)
  for n in names:shutil.copyfile(P/k/(n+'.blood'),d/(n+'.blood'))
 q=root/'sequence-commit/package.blood';q.write_text(q.read_text().replace('  toolchain: "0.0.22"\n',''))
 p=h/'package.blood';p.write_text(p.read_text().replace('deps:[','deps:[Dep{name:"kaspa_utxo_key_codec"},Dep{name:"kaspa_utxo_value_codec"},Dep{name:"kaspa_active_sequence_state"},Dep{name:"kaspa_sequence_commit"},',1))
 for k in ['commit.blood','gold.blood','controls.blood']+(['native_tests.blood']if mode=='native'else[]):shutil.copyfile(H/k,h/k)
 (root/'workspace.blood').write_text('Workspace {members:'+json.dumps(m)+',toolchain:"0.0.22"}\n')
 if mode=='native':
  for x in [fixture/'headers.bin',*fixture.glob('anchor-*.bin')]:shutil.copyfile(x,root/x.name)
 return m
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--stage',required=True,type=Path);a.add_argument('--engine',choices=['vm','native','privacy'],required=True);a.add_argument('--keep',type=Path);x=a.parse_args()
 B=os.environ.get('BLOOD','blood');os.environ.update(BLOOD_OFFLINE='1',BLOOD_TOOLCHAIN_AUTO='0',BLOOD_NO_VERDICT_CACHE='1')
 def run(root):
  m=stage(root,x.engine,x.stage)
  for cmd in [('check','relative'),('lint','relative')]:subprocess.run([B,*cmd],cwd=root,check=True)
  if x.engine!='privacy':subprocess.run([B,'test','relative','--engine',x.engine,'--timeout','900'],cwd=root,check=True)
  else:
   p=root/'rogue';p.mkdir();m.append('rogue');(root/'workspace.blood').write_text('Workspace {members:'+json.dumps(m)+',toolchain:"0.0.22"}\n')
   (p/'package.blood').write_text('Package{name:"rogue",src:".",caps:[.Fs],deps:[Dep{name:"kaspa_archive_utxo_relative_anchor",caps:[.Fs]}]}\n')
   for code in ['pub fn fake(r:kaspa.archive_relative_anchor.CommitPlan)->kaspa.archive_relative_anchor.VirtualCandidate{r.next.clone()}','pub fn fake(r:kaspa.archive_relative_anchor.VirtualCandidate)->Vec<Vec<u8>>{r.records.clone()}','pub fn fake()->Option<kaspa.archive_relative_anchor.CandidatePins>{kaspa.archive_relative_anchor.pins(602)}']:
    (p/'rogue.blood').write_text('namespace external.rogue\n'+code+'\n');z=subprocess.run([B,'check','rogue'],cwd=root,capture_output=True,text=True);assert z.returncode!=0 and ('privacy_violation'in z.stdout+z.stderr or 'sealed_'in z.stdout+z.stderr or 'unbound_name'in z.stdout+z.stderr),z.stdout+z.stderr;print('external candidate/commit bypass refused')
 if x.keep:run(x.keep.resolve())
 else:
  with tempfile.TemporaryDirectory(prefix='blood-virtual-atomic-',dir=os.environ.get('TMPDIR'))as td:run(Path(td)/'ws')
