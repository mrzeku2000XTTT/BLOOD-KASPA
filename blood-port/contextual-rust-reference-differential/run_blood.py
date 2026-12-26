#!/usr/bin/env python3
"""Small standalone test stage with byte-identical prior numeric source."""
from pathlib import Path
import argparse,hashlib,os,shutil,subprocess,sys,tempfile
H=Path(__file__).resolve().parent;P=H.parent
a=argparse.ArgumentParser();a.add_argument('--rust-stage',type=Path,required=True);a.add_argument('--engine',choices=['vm','native','check'],required=True);x=a.parse_args()
B=os.environ.get('BLOOD','blood');os.environ.update(BLOOD_OFFLINE='1',BLOOD_TOOLCHAIN_AUTO='0',BLOOD_NO_VERDICT_CACHE='1')
subprocess.run([sys.executable,str(H/'generate_blood.py'),'--check','--rust-stage',str(x.rust_stage.resolve())],check=True)
pins={
 'archive-context-windows/windows.blood':'bc29bf134f276d3b8159060f1226a2eac67c590eab599ec7ea7dc1b0498414f7',
 'difficulty/target.blood':'ce91d6971e207b63b5f5c91feda9f7270a96c8748bbd291ebbdc5a66b0c0205d',
 'block-work/work.blood':'5c418d94e7578945f7abe131e58c5fae0db32b6834169774c5f460a176998f29',
 'ghostdag-bounded-archive/coloring.blood':'03a4dfd390c1cf70ed0ed1c28931efa3b93f6bb1506bfac7fccfcfb872ee99a5'}
for rel,pin in pins.items():assert hashlib.sha256((P/rel).read_bytes()).hexdigest()==pin,rel
with tempfile.TemporaryDirectory(prefix='blood-contextual-diff-',dir=os.environ.get('TMPDIR')) as tmp:
 root=Path(tmp);members=['target','work','dag','window','adapter']
 names=['kaspa_compact_target','kaspa_block_work','kaspa_ghostdag_bounded_archive','kaspa_archive_context_windows','kaspa_contextual_diff_test']
 paths=[None]*5
 for i,member in enumerate(members):
  d=root/member;d.mkdir();paths[i]=d
  deps=[] if i<3 else (names[:3] if i==3 else [names[0],names[1],names[3]])
  (d/'package.blood').write_text('Package {name:"'+names[i]+'", src:".", caps:[], deps:['+','.join('Dep{name:"'+n+'"}'for n in deps)+']}\n')
 for i,rel in enumerate(['difficulty/target.blood','block-work/work.blood','ghostdag-bounded-archive/coloring.blood','archive-context-windows/windows.blood']):
  shutil.copyfile(P/rel,paths[i]/Path(rel).name)
 for f in ['helpers.blood','small_tests.blood']+(['large_tests.blood']if x.engine!='vm' else []):shutil.copyfile(H/f,paths[-1]/f)
 (root/'workspace.blood').write_text('Workspace {members:['+','.join('"'+q+'"'for q in members)+'], toolchain:"0.0.22"}\n')
 for cmd in [('check','adapter'),('lint','adapter')]+([('test','adapter','--engine',x.engine,'--timeout','300')]if x.engine!='check' else []):
  subprocess.run([B,*cmd],cwd=root,check=True)
