#!/usr/bin/env python3
"""Exact previous lifecycle/priority source stage plus bounded RBF review."""
from pathlib import Path
import argparse,hashlib,runpy,shutil,sys
H=Path(__file__).resolve().parent;P=H.parent;OLD=P/'archive-mempool-expiration';sys.dont_write_bytecode=True
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def stage(root):
 assert sha(OLD/'SOURCE-SHA256.txt')=='4a00345685e3128b22310c5e49d414557ea84a0e83b0afc4d94dd744e66a86ba'
 assert sha(OLD/'STAGED-SHA256.txt')=='95905f8f1c5c7a9395823eb30534cf1956961531366b4eb372922a6da174a689'
 for l in (OLD/'SOURCE-SHA256.txt').read_text().splitlines():
  h,n=l.split('  ');assert sha(OLD/n)==h,n
 assert runpy.run_path(str(OLD/'stage.py'),run_name='prior_expiry')['stage'](root)==(OLD/'STAGED-SHA256.txt').read_text()
 for n in ('rbf_review.blood','rbf_tests.blood'):shutil.copyfile(H/n,root/'mempool'/n)
 return ''.join(f'{sha(p)}  {p.relative_to(root)}\n'for p in sorted(root.rglob('*'))if p.is_file())
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--stage',type=Path,required=True);a.add_argument('--write-pins',action='store_true');o=a.parse_args();o.stage.mkdir(parents=True,exist_ok=True);v=stage(o.stage)
 if o.write_pins:(H/'STAGED-SHA256.txt').write_text(v)
 else:assert v==(H/'STAGED-SHA256.txt').read_text()
 print('exact staged files',len(v.splitlines()),flush=True)
