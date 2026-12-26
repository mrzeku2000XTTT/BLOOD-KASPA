#!/usr/bin/env python3
from pathlib import Path
import runpy,tempfile,os,sys,subprocess,shutil,hashlib
H=Path(__file__).resolve().parent;P=H.parent;OLD=P/'archive-contextual-depth-pruning'
engine=sys.argv[1] if len(sys.argv)>1 else 'vm';assert engine in ('vm','native','privacy')
B=os.environ.get('BLOOD','blood');os.environ.update(BLOOD_OFFLINE='1',BLOOD_TOOLCHAIN_AUTO='0',BLOOD_NO_VERDICT_CACHE='1')
assert hashlib.sha256((OLD/'depth.blood').read_bytes()).hexdigest()=='5efa4079a03711a7f6f1fd13f7c58041f86ca497542a2e160a73d36afae2b4de'
subprocess.run([sys.executable,str(H/'generate.py'),'--check'],check=True)
with tempfile.TemporaryDirectory(prefix='blood-red-filter-',dir=os.environ.get('TMPDIR'))as temp:
 root=Path(temp)
 # Existing checked source-only stage, no prior native large archive replay.
 runpy.run_path(str(OLD/'stage.py'),run_name='prior_depth_stage')['stage'](root,native=False)
 g=root/'adapter'
 for name in ('controls.blood','native.blood','expected.blood'): (g/name).unlink()
 for name in ('filter.blood','controls.blood','small_tests.blood'):
  shutil.copyfile(H/name,g/name)
 if engine=='native':shutil.copyfile(H/'large_tests.blood',g/'large_tests.blood')
 if engine=='privacy':
  d=root/'rogue';d.mkdir()
  w=root/'workspace.blood';w.write_text(w.read_text().replace('],toolchain:',',"rogue"],toolchain:'))
  (d/'package.blood').write_text('Package{name:"red_rogue",src:".",caps:[],deps:[Dep{name:"kaspa_scalable_pruning_proof_context"}]}\n')
  probes=[
   ('sealed model','namespace other\npub fn forge(x:kaspa.scalable_proof.RedModel)->Vec<u64>{x.edges.clone()}','sealed_field_read'),
   ('same namespace','namespace kaspa.scalable_proof\npub fn forge(x:RedModel)->Vec<u64>{x.past.clone()}','sealed_field_read'),
   ('private classify','namespace other\npub fn forge(r:[kaspa.scalable_proof.DepthRow])->kaspa.scalable_proof.RedClasses{kaspa.scalable_proof.red_classify(r,[],0,[],[],0,1)}','unbound_name')]
  for label,src,want in probes:
   (d/'probe.blood').write_text(src)
   q=subprocess.run([B,'check','rogue'],cwd=root,text=True,capture_output=True)
   assert q.returncode and want in q.stdout+q.stderr,(label,q.stdout,q.stderr)
   print(label+': explicit external privacy refusal')
 else:
  for cmd in [('check','adapter'),('lint','adapter'),('test','adapter','--engine',engine,'--timeout','1200')]:
   subprocess.run([B,*cmd],cwd=root,check=True)
