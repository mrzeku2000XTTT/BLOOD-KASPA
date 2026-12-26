#!/usr/bin/env python3
"""Exact upstream rooted archive fixture stage plus bounded actual acceptance promotion."""
from pathlib import Path
import argparse,hashlib,runpy,shutil,sys
H=Path(__file__).resolve().parent;P=H.parent;OLD=P/'archive-mempool-priority-sequence';sys.dont_write_bytecode=True
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def stage(root):
 assert sha(OLD/'SOURCE-SHA256.txt')=='e2eb95173fc1a1ff53d0418947a34434f3aa3d3d9c26c9a365c935b7d0166abe'
 assert sha(OLD/'STAGED-SHA256.txt')=='5462c092c3a38dc61e81fafdfc1b4262017afffaffd0b74fb30c399bd7fa76c5'
 for l in (OLD/'SOURCE-SHA256.txt').read_text().splitlines():
  h,n=l.split('  ');assert sha(OLD/n)==h,n
 assert runpy.run_path(str(OLD/'stage.py'),run_name='prior_archive_priority')['stage'](root)==(OLD/'STAGED-SHA256.txt').read_text()
 for n in ('promotion.blood','promotion_tests.blood'):shutil.copyfile(H/n,root/'mempool'/n)
 return ''.join(f'{sha(p)}  {p.relative_to(root)}\n'for p in sorted(root.rglob('*'))if p.is_file())
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--stage',type=Path,required=True);a.add_argument('--write-pins',action='store_true');o=a.parse_args();o.stage.mkdir(parents=True,exist_ok=True);v=stage(o.stage)
 if o.write_pins:(H/'STAGED-SHA256.txt').write_text(v)
 else:assert v==(H/'STAGED-SHA256.txt').read_text()
 print('exact staged files',len(v.splitlines()),flush=True)
