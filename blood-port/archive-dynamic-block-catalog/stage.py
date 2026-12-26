#!/usr/bin/env python3
"""Exact prior read-only cold proof/store plus immutable metadata cache."""
from pathlib import Path
import argparse,hashlib,runpy,shutil,sys
H=Path(__file__).resolve().parent;P=H.parent;OLD=P/'archive-dynamic-joint-cold-reader';sys.dont_write_bytecode=True
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def stage(root,net,smt,record=False):
 for l in (H/'SOURCE-SHA256.txt').read_text().splitlines():
  d,n=l.split('  ');assert sha(P/n)==d,n
 # Precisely reproduce the frozen scope6 production source, then the
 # independently verified prior cold reader overlay.
 m=runpy.run_path(str(P/'archive-dynamic-admission/stage.py'),run_name='prior_admission');m['stage'](root,net,smt,False)
 runpy.run_path(str(P/'archive-dynamic-joint-replay/stage.py'),run_name='prior_joint')['overlay'](root,False)
 runpy.run_path(str(OLD/'stage.py'),run_name='prior_cold')['overlay'](root,False)
 r=root/'dynamic-receiver'
 for n in ('entry.blood','catalog.blood','cache.blood','candidate_status.blood','controls_meta.blood'):shutil.copyfile(H/n,r/n)
 txt=''.join(f'{sha(x)}  {x.relative_to(root)}\n'for x in sorted(root.rglob('*'))if x.is_file());p=H/'STAGED-SHA256.txt'
 if record:p.write_text(txt)
 else:assert p.read_text()==txt
 print('Exact archive block metadata source stage',len(txt.splitlines()),flush=True)
if __name__=='__main__':
 a=argparse.ArgumentParser()
 for n in ('stage','net','smt'):a.add_argument('--'+n,type=Path,required=True)
 a.add_argument('--record',action='store_true');o=a.parse_args()
 for p in (o.stage,o.net,o.smt):p.mkdir()
 stage(o.stage,o.net,o.smt,o.record)
