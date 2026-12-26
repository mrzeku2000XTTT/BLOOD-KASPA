#!/usr/bin/env python3
"""Exact prior population stage and ordered original post-validation projection."""
from pathlib import Path
import argparse,hashlib,runpy,shutil,sys
H=Path(__file__).resolve().parent;P=H.parent;OLD=P/'archive-mempool-preflight';sys.dont_write_bytecode=True
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def stage(root):
 assert sha(OLD/'SOURCE-SHA256.txt')=='6caf939a1be3e60f048f3b4cc26afd181699b68712f65a82146a85f2f6a0ca04'
 assert sha(OLD/'STAGED-SHA256.txt')=='9b3d85502ccdd7472c58de77f9c52730bb3e068f341dccb6fd1e243e0acbe75e'
 for l in (OLD/'SOURCE-SHA256.txt').read_text().splitlines():
  h,n=l.split('  ');assert sha(OLD/n)==h,n
 assert runpy.run_path(str(OLD/'stage.py'),run_name='prior_promotion')['stage'](root)==(OLD/'STAGED-SHA256.txt').read_text()
 for n in ('postflight.blood','postflight_tests.blood'):shutil.copyfile(H/n,root/'mempool'/n)
 return ''.join(f'{sha(p)}  {p.relative_to(root)}\n'for p in sorted(root.rglob('*'))if p.is_file())
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--stage',type=Path,required=True);a.add_argument('--write-pins',action='store_true');o=a.parse_args();o.stage.mkdir(parents=True,exist_ok=True);v=stage(o.stage)
 if o.write_pins:(H/'STAGED-SHA256.txt').write_text(v)
 else:assert v==(H/'STAGED-SHA256.txt').read_text()
 print('exact staged files',len(v.splitlines()),flush=True)
