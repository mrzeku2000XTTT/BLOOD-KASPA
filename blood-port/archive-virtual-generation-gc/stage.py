#!/usr/bin/env python3
"""Exact original virtual-atomic-commit source, replace entry only and add
bounded private controlled GC. No previous source, writer, or data edited."""
from pathlib import Path
import argparse,hashlib,runpy,shutil,sys
H=Path(__file__).resolve().parent;P=H.parent;OLD=P/'archive-virtual-atomic-commit';sys.dont_write_bytecode=True
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def stage(root,net,smt,record=False):
 for l in (H/'SOURCE-SHA256.txt').read_text().splitlines():
  d,n=l.split('  ');assert sha(P/n)==d,n
 runpy.run_path(str(OLD/'stage.py'),run_name='prior_virtual_commit')['stage'](root,net,smt,False)
 d=root/'dynamic-receiver'
 for n in ('entry.blood','gc.blood','retention_ledger.blood','controls_gc.blood'):shutil.copyfile(H/n,d/n)
 txt=''.join(f'{sha(x)}  {x.relative_to(root)}\n'for x in sorted(root.rglob('*'))if x.is_file());p=H/'STAGED-SHA256.txt'
 if record:p.write_text(txt)
 else:assert p.read_text()==txt
 print('Exact combined virtual GC stage',len(txt.splitlines()),flush=True)
if __name__=='__main__':
 a=argparse.ArgumentParser()
 for n in ('stage','net','smt'):a.add_argument('--'+n,type=Path,required=True)
 a.add_argument('--record',action='store_true');o=a.parse_args()
 for p in (o.stage,o.net,o.smt):p.mkdir()
 stage(o.stage,o.net,o.smt,o.record)
