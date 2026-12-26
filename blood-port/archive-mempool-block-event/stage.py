#!/usr/bin/env python3
"""Exact prior population stage and ordered original post-validation projection."""
from pathlib import Path
import argparse,hashlib,runpy,shutil,sys
H=Path(__file__).resolve().parent;P=H.parent;OLD=P/'archive-mempool-postflight';sys.dont_write_bytecode=True
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def stage(root):
 assert sha(OLD/'SOURCE-SHA256.txt')=='da04527b8315817e94e0287a562905d1907a346f586df0a681d6faec12abc37f'
 assert sha(OLD/'STAGED-SHA256.txt')=='0dfd9d87701c9c9070add2bf4790cb22dabc4bb1f6a6a857558be501e6e6ae9e'
 for l in (OLD/'SOURCE-SHA256.txt').read_text().splitlines():
  h,n=l.split('  ');assert sha(OLD/n)==h,n
 assert runpy.run_path(str(OLD/'stage.py'),run_name='prior_promotion')['stage'](root)==(OLD/'STAGED-SHA256.txt').read_text()
 REV=P/'archive-mempool-revalidation';assert sha(REV/'SOURCE-SHA256.txt')=='475754f79208fbb476890fa659b90cd05321bdf425f0fd2544bbc494ee8f391b'
 for l in (REV/'SOURCE-SHA256.txt').read_text().splitlines():
  h,n=l.split('  ');assert sha(REV/n)==h,n
 shutil.copyfile(REV/'revalidation.blood',root/'mempool'/'revalidation.blood')
 for n in ('block_event.blood','block_event_tests.blood'):shutil.copyfile(H/n,root/'mempool'/n)
 return ''.join(f'{sha(p)}  {p.relative_to(root)}\n'for p in sorted(root.rglob('*'))if p.is_file())
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--stage',type=Path,required=True);a.add_argument('--write-pins',action='store_true');o=a.parse_args();o.stage.mkdir(parents=True,exist_ok=True);v=stage(o.stage)
 if o.write_pins:(H/'STAGED-SHA256.txt').write_text(v)
 else:assert v==(H/'STAGED-SHA256.txt').read_text()
 print('exact staged files',len(v.splitlines()),flush=True)
