#!/usr/bin/env python3
"""Exact prior population stage plus read-only original admission preflight."""
from pathlib import Path
import argparse,hashlib,runpy,shutil,sys
H=Path(__file__).resolve().parent;P=H.parent;OLD=P/'archive-orphan-population-policy';sys.dont_write_bytecode=True
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def stage(root):
 assert sha(OLD/'SOURCE-SHA256.txt')=='8976966426e1e42c21fd8678cff768f6fabff06f8824dff2ad35bf1dd6a49088'
 assert sha(OLD/'STAGED-SHA256.txt')=='47db3c92c512c5490db766aa759e4e0c53ef7112e8609f4ac8184c0a6481a2dd'
 for l in (OLD/'SOURCE-SHA256.txt').read_text().splitlines():
  h,n=l.split('  ');assert sha(OLD/n)==h,n
 assert runpy.run_path(str(OLD/'stage.py'),run_name='prior_promotion')['stage'](root)==(OLD/'STAGED-SHA256.txt').read_text()
 RBF=P/'archive-rbf-policy';assert sha(RBF/'SOURCE-SHA256.txt')=='2b0c869157016c8838804aecfea93c751fb6ab8d19db6cfddc9eba1ad1a2f622'
 for l in (RBF/'SOURCE-SHA256.txt').read_text().splitlines():
  h,n=l.split('  ');assert sha(RBF/n)==h,n
 shutil.copyfile(RBF/'rbf_review.blood',root/'mempool'/'rbf_review.blood')
 for n in ('preflight.blood','preflight_tests.blood'):shutil.copyfile(H/n,root/'mempool'/n)
 return ''.join(f'{sha(p)}  {p.relative_to(root)}\n'for p in sorted(root.rglob('*'))if p.is_file())
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--stage',type=Path,required=True);a.add_argument('--write-pins',action='store_true');o=a.parse_args();o.stage.mkdir(parents=True,exist_ok=True);v=stage(o.stage)
 if o.write_pins:(H/'STAGED-SHA256.txt').write_text(v)
 else:assert v==(H/'STAGED-SHA256.txt').read_text()
 print('exact staged files',len(v.splitlines()),flush=True)
