#!/usr/bin/env python3
from pathlib import Path
import argparse,os,sys,runpy,subprocess,tempfile,hashlib,json,shutil,gzip,base64
H=Path(__file__).resolve().parent;P=H.parent;sha=lambda b:hashlib.sha256(b).hexdigest()
def stage(root,mode,anchors):
 for rel,pin in json.loads((H/'BLOOD-SOURCE-PINS.json').read_text()).items():assert sha((P/rel).read_bytes())==pin,rel
 prior=P/'archive-contextual-depth-pruning'
 runpy.run_path(str(prior/'stage.py'),run_name='prior_depth_stage')['stage'](root,native=False)
 g=root/'adapter'
 for f in ['controls.blood','native.blood','expected.blood']:(g/f).unlink()
 for f in ['workflow.blood','controls.blood']+(['native_tests.blood']if mode=='native' or (mode=='privacy' and anchors is not None) else[]):shutil.copyfile(H/f,g/f)
 if mode=='native' or (mode=='privacy' and anchors is not None):
  assert anchors is not None
  prior_virtual=P/'virtual-atomic-chain-commit-differential'
  with tempfile.TemporaryDirectory(prefix='prior-virtual-source-',dir=os.environ.get('TMPDIR'))as t:
   a=Path(t)/'ws';m=runpy.run_path(str(prior_virtual/'run_blood.py'),run_name='prior_virtual_stage')['stage'](a,'native',anchors)
   for n in m:
    q=root/n;assert not q.exists();shutil.copytree(a/n,q)
   for n in ['native_tests.blood','controls.blood']:(root/'relative'/n).unlink()
   auth=root/'archive-pruning-finality-authority'
   for f,src in [(x+'.blood','header')for x in ['header','hash','parse']]+[('work.blood','work')]:
    assert (auth/f).read_bytes()==(root/src/f).read_bytes();(auth/f).unlink()
   p=auth/'package.blood';p.write_text(p.read_text().replace('caps:[]','caps:[]\n deps:[Dep{name:"kaspa_header_parser"},Dep{name:"kaspa_block_work"}]'))
   for f in ['headers.bin',*['anchor-%d.bin'%r for r in [651,655,656,657]]]:shutil.copyfile(a/f,root/f)
   (root/'workspace.blood').write_text('Workspace {members:'+json.dumps(['header','pow','work','adapter',*m])+',toolchain:"0.0.22"}\n')
  q=g/'package.blood';q.write_text(q.read_text().replace('caps:[]','caps:[.Fs]',1).replace('deps:[','deps:[Dep{name:"kaspa_archive_utxo_relative_anchor",caps:[.Fs]},',1))
  for f in ['virtual_notification.blood','link_tests.blood']:shutil.copyfile(H/f,g/f)
  c=P/'scalable-pruning-proof-context'/'checkpoints';m=(c/'manifest.json').read_bytes();assert sha(m)=='3c9f27180f065e9f11b58188a94eeedb22a5409285883e89c018a931caca90a5';m=json.loads(m);parts=[]
  for v in m['chunks']:
   b=(c/v['file']).read_bytes();assert sha(b)==v['sha256'] and len(b)==v['bytes'];parts.append(b''.join(b.split()))
  raw=gzip.decompress(base64.b64decode(b''.join(parts),validate=True));assert len(raw)==m['raw_bytes'] and sha(raw)==m['raw_sha256']=='27a1673fe21f4bb2a01d1c04745a28d48737b0291a0ce3f47992eadd532c70a2'
  (root/'archive-source.bin').write_bytes(raw)
def main():
 a=argparse.ArgumentParser();a.add_argument('--engine',required=True,choices=['vm','native','privacy']);a.add_argument('--keep',type=Path);a.add_argument('--anchors',type=Path);x=a.parse_args()
 B=os.environ.get('BLOOD','blood');os.environ.update(BLOOD_OFFLINE='1',BLOOD_TOOLCHAIN_AUTO='0',BLOOD_NO_VERDICT_CACHE='1')
 subprocess.run([sys.executable,str(H/'generate_blood.py'),'--check'],check=True)
 def run(root):
  root.mkdir();stage(root,x.engine,x.anchors)
  if x.engine=='native' or (x.engine=='privacy' and x.anchors is not None):
   staged=''.join(f'{sha(p.read_bytes())}  {p.relative_to(root)}\n'for p in sorted(root.rglob('*.blood')));assert staged==(H/'STAGED-SHA256.txt').read_text()
  for cmd in [('check','adapter'),('lint','adapter')]:subprocess.run([B,*cmd],cwd=root,check=True)
  if x.engine!='privacy':subprocess.run([B,'test','adapter','--engine',x.engine,'--timeout','600'],cwd=root,check=True)
  else:
   p=root/'rogue';p.mkdir();m=root/'workspace.blood';m.write_text(m.read_text().replace('"adapter"','"adapter","rogue"'))
   (p/'package.blood').write_text('Package{name:"rogue",src:".",caps:[.Fs],deps:[Dep{name:"kaspa_scalable_pruning_proof_context",caps:[.Fs]}]}\n')
   for code in (['pub fn fake(p:kaspa.scalable_proof.PruningMovePlan)->Vec<u64>{p.points.clone()}','pub fn fake(w:kaspa.scalable_proof.PruningWorkflow)->Vec<u64>{w.timestamps.clone()}','pub fn fake(w:kaspa.scalable_proof.PruningWorkflow,s:kaspa.scalable_proof.WorkflowStart)->Result<(),kaspa.scalable_proof.WorkflowError>{kaspa.scalable_proof.pp_start(w,s)}']+(['pub fn fake(s:kaspa.scalable_proof.PendingPruningSignal)->Vec<u8>{s.root.clone()}']if x.anchors is not None else[])):
    (p/'rogue.blood').write_text('namespace external.rogue\n'+code+'\n');z=subprocess.run([B,'check','rogue'],cwd=root,capture_output=True,text=True);assert z.returncode!=0 and ('privacy_violation'in z.stdout+z.stderr or 'sealed_'in z.stdout+z.stderr or 'unbound_name'in z.stdout+z.stderr),z.stdout+z.stderr;print('external pruning workflow bypass refused')
 if x.keep:run(x.keep.resolve())
 else:
  with tempfile.TemporaryDirectory(prefix='blood-pruning-workflow-',dir=os.environ.get('TMPDIR'))as t:run(Path(t)/'ws')
if __name__=='__main__':main()
