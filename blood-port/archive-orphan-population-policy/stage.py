#!/usr/bin/env python3
"""Exact prior rooted promotion stage and new population comparison."""
from pathlib import Path
import argparse,hashlib,runpy,shutil,sys
H=Path(__file__).resolve().parent;P=H.parent;OLD=P/'archive-orphan-promotion';sys.dont_write_bytecode=True
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def stage(root):
 assert sha(OLD/'SOURCE-SHA256.txt')=='cc3a9b6650764b661e1fa659737efe3d855778d48ad8413bd60937c4857e863a'
 assert sha(OLD/'STAGED-SHA256.txt')=='f8a526cb5c17df83e85639cf5473808ef786303699d79e3e33747eaa26df3b95'
 for l in (OLD/'SOURCE-SHA256.txt').read_text().splitlines():
  h,n=l.split('  ');assert sha(OLD/n)==h,n
 assert runpy.run_path(str(OLD/'stage.py'),run_name='prior_promotion')['stage'](root)==(OLD/'STAGED-SHA256.txt').read_text()
 # Compile LifePoint/LifePriority/ordering from the frozen policy module,
 # not its larger earlier test package or extra native toolchains.
 LIFE=P/'archive-mempool-expiration';assert sha(LIFE/'SOURCE-SHA256.txt')=='4a00345685e3128b22310c5e49d414557ea84a0e83b0afc4d94dd744e66a86ba'
 for l in (LIFE/'SOURCE-SHA256.txt').read_text().splitlines():
  h,n=l.split('  ');assert sha(LIFE/n)==h,n
 shutil.copyfile(LIFE/'expiry.blood',root/'mempool'/'expiry.blood')
 for n in ('population.blood','population_tests.blood'):shutil.copyfile(H/n,root/'mempool'/n)
 return ''.join(f'{sha(p)}  {p.relative_to(root)}\n'for p in sorted(root.rglob('*'))if p.is_file())
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--stage',type=Path,required=True);a.add_argument('--write-pins',action='store_true');o=a.parse_args();o.stage.mkdir(parents=True,exist_ok=True);v=stage(o.stage)
 if o.write_pins:(H/'STAGED-SHA256.txt').write_text(v)
 else:assert v==(H/'STAGED-SHA256.txt').read_text()
 print('exact staged files',len(v.splitlines()),flush=True)
