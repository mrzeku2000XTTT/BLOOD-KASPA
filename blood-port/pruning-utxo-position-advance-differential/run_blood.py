#!/usr/bin/env python3
from pathlib import Path
import argparse,os,sys,runpy,subprocess,tempfile,hashlib,json,shutil,gzip,base64
H=Path(__file__).resolve().parent;P=H.parent;sha=lambda b:hashlib.sha256(b).hexdigest()
def stage(root,mode,fixture):
 for rel,pin in json.loads((H/'BLOOD-SOURCE-PINS.json').read_text()).items():assert sha((P/rel).read_bytes())==pin,rel
 prior=P/'archive-contextual-depth-pruning';runpy.run_path(str(prior/'stage.py'),run_name='prior_depth_stage')['stage'](root,native=False)
 g=root/'adapter'
 for f in ['controls.blood','native.blood','expected.blood']:(g/f).unlink()
 prior_rel=P/'archive-utxo-relative-anchor'
 with tempfile.TemporaryDirectory(prefix='relative-source-stage-',dir=os.environ.get('TMPDIR'))as t:
  a=Path(t)/'ws';prior=runpy.run_path(str(prior_rel/'verify.py'),run_name='prior_relative_stage');prior['source'](False);prior['stage'](a,False)
  members=json.loads((a/'workspace.blood').read_text().split('members:',1)[1].split(',toolchain:',1)[0])
  for n in members:shutil.copytree(a/n,root/n)
 rel=root/'relative'
 for f in ['tests.blood','vectors_tests.blood']:(rel/f).unlink()
 auth=root/'archive-pruning-finality-authority'
 for f,src in [(x+'.blood','header')for x in ['header','hash','parse']]+[('work.blood','work')]:
  assert (auth/f).read_bytes()==(root/src/f).read_bytes();(auth/f).unlink()
 p=auth/'package.blood';p.write_text(p.read_text().replace('caps:[]','caps:[]\n deps:[Dep{name:"kaspa_header_parser"},Dep{name:"kaspa_block_work"}]'))
 for q,names in [('storage-codec',['package','key']),('storage-value',['package','value'])]:
  d=root/q;d.mkdir();members.append(q)
  for n in names:shutil.copyfile(P/q/(n+'.blood'),d/(n+'.blood'))
 p=rel/'package.blood';p.write_text(p.read_text().replace('deps:[','deps:[Dep{name:"kaspa_utxo_key_codec"},Dep{name:"kaspa_utxo_value_codec"},',1))
 for f in ['position.blood','gold.blood','controls.blood']+(['native_checks.blood']if mode=='native'else[]):shutil.copyfile(H/f,rel/f)
 p=g/'package.blood';p.write_text(p.read_text().replace('caps:[]','caps:[.Fs]',1).replace('deps:[','deps:[Dep{name:"kaspa_archive_utxo_relative_anchor",caps:[.Fs]},',1))
 shutil.copyfile(P/'post-virtual-pruning-workflow-differential/workflow.blood',g/'workflow.blood');shutil.copyfile(H/'workflow_link.blood',g/'workflow_link.blood')
 if mode=='native':
  f=json.loads((H/'FIXTURES.json').read_text())
  for name,k in [('headers.bin','header_sha256'),('advance.bin','wire_sha256')]:
   raw=(fixture/name).read_bytes();assert sha(raw)==f[k];(root/name).write_bytes(raw)
  c=P/'scalable-pruning-proof-context'/'checkpoints';m=(c/'manifest.json').read_bytes();assert sha(m)=='3c9f27180f065e9f11b58188a94eeedb22a5409285883e89c018a931caca90a5';m=json.loads(m);parts=[]
  for v in m['chunks']:
   raw=(c/v['file']).read_bytes();assert sha(raw)==v['sha256'] and len(raw)==v['bytes'];parts.append(b''.join(raw.split()))
  raw=gzip.decompress(base64.b64decode(b''.join(parts),validate=True));assert len(raw)==m['raw_bytes'] and sha(raw)==m['raw_sha256']=='27a1673fe21f4bb2a01d1c04745a28d48737b0291a0ce3f47992eadd532c70a2';(root/'archive-source.bin').write_bytes(raw)
  shutil.copyfile(H/'native_tests.blood',g/'native_tests.blood')
 (root/'workspace.blood').write_text('Workspace {members:'+json.dumps(['header','pow','work','adapter',*members])+',toolchain:"0.0.22"}\n')
def main():
 a=argparse.ArgumentParser();a.add_argument('--engine',required=True,choices=['vm','native','privacy']);a.add_argument('--fixture',type=Path);a.add_argument('--keep',type=Path);x=a.parse_args()
 B=os.environ.get('BLOOD','blood');os.environ.update(BLOOD_OFFLINE='1',BLOOD_TOOLCHAIN_AUTO='0',BLOOD_NO_VERDICT_CACHE='1')
 subprocess.run([sys.executable,str(H/'generate_blood.py'),'--check'],check=True)
 def run(root):
  root.mkdir();stage(root,x.engine,x.fixture)
  if x.engine=='native':
   staged=''.join(f'{sha(p.read_bytes())}  {p.relative_to(root)}\n'for p in sorted(root.rglob('*.blood')) if p.is_file());assert staged==(H/'STAGED-SHA256.txt').read_text()
  for cmd in [('check','adapter'),('lint','adapter')]:subprocess.run([B,*cmd],cwd=root,check=True)
  if x.engine!='privacy':subprocess.run([B,'test','adapter'if x.engine=='native'else'relative','--engine',x.engine,'--timeout','900'],cwd=root,check=True)
  else:
   p=root/'rogue';p.mkdir();m=root/'workspace.blood';m.write_text(m.read_text().replace('"adapter"','"adapter","rogue"'))
   (p/'package.blood').write_text('Package{name:"rogue",src:".",caps:[.Fs],deps:[Dep{name:"kaspa_archive_utxo_relative_anchor",caps:[.Fs]}]}\n')
   for code in ['pub fn fake(p:kaspa.archive_relative_anchor.PositionPlan)->kaspa.archive_relative_anchor.PruningPosition{p.next.clone()}','pub fn fake(p:kaspa.archive_relative_anchor.PruningPosition)->Vec<Vec<u8>>{p.rows.clone()}','pub fn fake(p:kaspa.archive_relative_anchor.PositionCorpus)->Vec<u8>{p.pin.clone()}','pub fn fake()->Vec<u8>{kaspa.archive_relative_anchor.position_corpus_pin()}']:
    (p/'rogue.blood').write_text('namespace external.rogue\n'+code+'\n');z=subprocess.run([B,'check','rogue'],cwd=root,capture_output=True,text=True);assert z.returncode!=0 and ('privacy_violation'in z.stdout+z.stderr or 'sealed_'in z.stdout+z.stderr or 'unbound_name'in z.stdout+z.stderr),z.stdout+z.stderr;print('external pruning position bypass refused')
 if x.keep:run(x.keep.resolve())
 else:
  with tempfile.TemporaryDirectory(prefix='blood-pruning-position-',dir=os.environ.get('TMPDIR'))as t:run(Path(t)/'ws')
if __name__=='__main__':main()
