#!/usr/bin/env python3
from pathlib import Path
import argparse,os,sys,runpy,subprocess,tempfile,hashlib,json,shutil,gzip,base64
H=Path(__file__).resolve().parent;P=H.parent;sha=lambda b:hashlib.sha256(b).hexdigest()
def members(root):return json.loads((root/'workspace.blood').read_text().split('members:',1)[1].split(',toolchain:',1)[0])
def stage(root,mode,fixture=None,lab=None):
 for rel,pin in json.loads((H/'PRIOR-PINS.json').read_text()).items():assert sha((P/rel).read_bytes())==pin,rel
 Q=P/'tn10-current-pruning-predecessor-contract';q=runpy.run_path(str(Q/'stage.py'),run_name='previous_current_stage');q['sources'](False);q['stage'](root,False)
 a=root/'adapter';v=root/'contract';m=members(root)
 # Reuse the actual prior compact archive recovery source. No previous
 # test fixture, large store or native replay is run here.
 with tempfile.TemporaryDirectory(prefix='prior-position-source-',dir=os.environ.get('TMPDIR'))as t:
  d=Path(t)/'ws';d.mkdir();r=runpy.run_path(str(P/'archive-pruning-position-recovery/run_blood.py'),run_name='previous_recovery_stage');r['stage'](d,'vm',None)
  for n in ['archive-pruning-finality-authority','relative']:
   shutil.copytree(d/n,root/n);m.append(n)
  for n in ['utxo-state','utxo-commitment','storage-codec','storage-value']:
   for f in (d/n).glob('*.blood'):
    if f.name=='package.blood':continue
    assert f.read_bytes()==(root/n/f.name).read_bytes(),f
  for f in ['depth.blood','workflow.blood','workflow_link.blood','recovery.blood','disk.blood']:
   shutil.copyfile(d/'adapter'/f,a/f)
  # Header/work source duplicates were already eliminated in both stages.
  hp='peer-block-body-transport/deps/peer-header/deps/header-parser'
  for n in ['header.blood','parse.blood','hash.blood']:assert (d/'header'/n).read_bytes()==(root/hp/n).read_bytes()
  assert (d/'work/work.blood').read_bytes()==(root/'block-work/work.blood').read_bytes()
 for x in [a/'package.blood',v/'package.blood']:x.write_text(x.read_text().replace('deps:[','deps:[Dep{name:"kaspa_archive_utxo_relative_anchor",caps:[.Fs]},',1))
 old=(v/'tests.blood').read_text();(v/'tests.blood').unlink()
 for f in ['prerequisite.blood','controls.blood']+(['native_tests.blood']if mode=='native'else[]):shutil.copyfile(H/f,v/f)
 if mode=='native':
  (v/'current_fixture_helpers.blood').write_text(old.split('test "pure empty public capture refuses"',1)[0])
  # Exact independently reconstructed 32 current captured headers, NOT
  # the full 251 proof pass or current network request.
  with tempfile.TemporaryDirectory(prefix='prior-current32-',dir=os.environ.get('TMPDIR'))as t:
   d=Path(t);runpy.run_path(str(Q/'generate.py'),run_name='previous_current_inputs')['generate'](d,False);shutil.copyfile(d/'capture32.bin',root/'capture32.bin')
  C=P/'pruning-utxo-position-advance-differential';f=json.loads((C/'FIXTURES.json').read_text())
  for n,k in [('headers.bin','header_sha256'),('advance.bin','wire_sha256')]:
   raw=(fixture/n).read_bytes();assert sha(raw)==f[k];(root/n).write_bytes(raw)
  c=P/'scalable-pruning-proof-context'/'checkpoints';raw=(c/'manifest.json').read_bytes();assert sha(raw)=='3c9f27180f065e9f11b58188a94eeedb22a5409285883e89c018a931caca90a5';manifest=json.loads(raw);parts=[]
  for z in manifest['chunks']:
   raw=(c/z['file']).read_bytes();assert sha(raw)==z['sha256'] and len(raw)==z['bytes'];parts.append(b''.join(raw.split()))
  raw=gzip.decompress(base64.b64decode(b''.join(parts),validate=True));assert len(raw)==manifest['raw_bytes'] and sha(raw)==manifest['raw_sha256']=='27a1673fe21f4bb2a01d1c04745a28d48737b0291a0ce3f47992eadd532c70a2';(root/'archive-source.bin').write_bytes(raw)
  # Tiny existing actual separate-process recovery lab (nine files), no
  # new physical store or untrusted re-created active archive marker.
  prior=P/'archive-pruning-position-recovery';proc=json.loads((prior/'PROCESS-VERIFICATION.json').read_text());assert proc['actual_sigkill']==3 and proc['final_revision']==3 and proc['final_point']==402 and proc['final_position']==213
  q=root/'archive-lab';q.mkdir();assert len(proc['final_files'])==9
  for n,pin in proc['final_files'].items():
   x=lab/n;assert x.is_file() and not x.is_symlink();raw=x.read_bytes();assert sha(raw)==pin,n;(q/n).write_bytes(raw)
 else:
  (v/'genesis_fixture_tests.blood').unlink()
 (root/'workspace.blood').write_text('Workspace {members:'+json.dumps(m)+',toolchain:"0.0.22"}\n')
def main():
 p=argparse.ArgumentParser();p.add_argument('--engine',choices=['vm','native','privacy'],required=True);p.add_argument('--fixture',type=Path);p.add_argument('--recovery-lab',type=Path);p.add_argument('--keep',type=Path);x=p.parse_args()
 B=os.environ.get('BLOOD','blood');os.environ.update(BLOOD_OFFLINE='1',BLOOD_TOOLCHAIN_AUTO='0',BLOOD_NO_VERDICT_CACHE='1')
 def run(root):
  root.mkdir();stage(root,x.engine,x.fixture,x.recovery_lab)
  if x.engine=='native':
   m=''.join(f'{sha(p.read_bytes())}  {p.relative_to(root)}\n'for p in sorted(root.rglob('*.blood'))if p.is_file());assert m==(H/'STAGED-SHA256.txt').read_text()
  for cmd in [('check','contract'),('lint','contract')]:subprocess.run([B,*cmd],cwd=root,check=True)
  if x.engine!='privacy':subprocess.run([B,'test','contract','--engine',x.engine,'--timeout','900'],cwd=root,check=True)
  else:
   p=root/'rogue';p.mkdir();m=root/'workspace.blood';m.write_text(m.read_text().replace('"contract"','"contract","rogue"'))
   (p/'package.blood').write_text('Package{name:"rogue",src:".",caps:[.Fs],deps:[Dep{name:"kaspa_tn10_current_pruning_predecessor_contract",caps:[.Fs]}]}\n')
   for code in ['pub fn fake(a:kaspa.tn10_pruning_predecessor.ImportPrerequisite)->kaspa.tn10_pruning_predecessor.ImportPrerequisiteReport{a.report.clone()}','pub fn fake()->kaspa.tn10_pruning_predecessor.CurrentImportPrerequisitePermit{kaspa.tn10_pruning_predecessor.CurrentImportPrerequisitePermit{impossible:[]}}','pub fn fake(mut a:kaspa.tn10_pruning_predecessor.ImportPrerequisite){a.report.current_import_allowed=true}']:
    (p/'rogue.blood').write_text('namespace external.rogue\n'+code+'\n');z=subprocess.run([B,'check','rogue'],cwd=root,capture_output=True,text=True);assert z.returncode!=0 and ('privacy_violation'in z.stdout+z.stderr or 'sealed_'in z.stdout+z.stderr or 'unbound_name'in z.stdout+z.stderr),z.stdout+z.stderr;print('external current import prerequisite bypass refused')
 if x.keep:run(x.keep.resolve())
 else:
  with tempfile.TemporaryDirectory(prefix='blood-current-recovery-contract-',dir=os.environ.get('TMPDIR'))as t:run(Path(t)/'ws')
if __name__=='__main__':main()
