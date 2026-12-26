#!/usr/bin/env python3
"""Reuse exact prior archive pool and root fixture, no transport or disk replay."""
from pathlib import Path
import argparse,hashlib,json,runpy,shutil,sys
H=Path(__file__).resolve().parent;P=H.parent;OLD=P/'tn10-mempool-readonly-rpc';sys.dont_write_bytecode=True
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def stage(root):
 # exact previous stage and manifests
 pins={'stage_archive.py':'464ad7ef0af8fafd14fa6ec9331c19291bbc9a67f3a591261c5cabe7ebeed1cf','ARCHIVE-STAGED-SHA256.txt':'b8c5e503ecad1eb205679ff43493dfd718e9736a41f034ae9b7c7b9474ef8fe1','SOURCE-SHA256.txt':'32e55edf68b3186ef6d80ef9a0d0b7288a6068942b93282c5cd5734ae5768286'}
 for n,h in pins.items():assert sha(OLD/n)==h,n
 for line in (OLD/'SOURCE-SHA256.txt').read_text().splitlines():
  h,n=line.split('  ');assert sha(OLD/n)==h,n
 assert runpy.run_path(str(OLD/'stage_archive.py'),run_name='priority_prior_archive')['stage'](root)==(OLD/'ARCHIVE-STAGED-SHA256.txt').read_text()
 shutil.rmtree(root/'rpc')
 for n in ('fixture_pool_view.blood','pool_test_factory.blood'):(root/'mempool'/n).unlink()
 for n in ('priority.blood','priority_tests.blood'):shutil.copyfile(H/n,root/'mempool'/n)
 (root/'workspace.blood').write_text('Workspace {members:'+json.dumps(sorted(p.name for p in root.iterdir()if p.is_dir()))+',toolchain:"0.0.22"}\n')
 return ''.join(f'{sha(p)}  {p.relative_to(root)}\n'for p in sorted(root.rglob('*'))if p.is_file())
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--stage',type=Path,required=True);a.add_argument('--write-pins',action='store_true');o=a.parse_args();o.stage.mkdir(parents=True,exist_ok=True);v=stage(o.stage)
 if o.write_pins:(H/'STAGED-SHA256.txt').write_text(v)
 else:assert v==(H/'STAGED-SHA256.txt').read_text()
 print('exact staged files',len(v.splitlines()),flush=True)
