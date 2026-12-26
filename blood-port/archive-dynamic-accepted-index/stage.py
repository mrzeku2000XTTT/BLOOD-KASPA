#!/usr/bin/env python3
"""Apply exactly the independently verified retained-acceptance proof/History
portion of the sibling RPC stage to the prior cold body-index workspace.
No RPC or transport source from that stage is copied."""
from pathlib import Path
import argparse,hashlib,runpy,shutil,sys
H=Path(__file__).resolve().parent;P=H.parent;OLD=P/'archive-dynamic-body-index';A=P/'archive-dynamic-joint-rpc-acceptance';sys.dont_write_bytecode=True
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def patch_proof(root):
 # Use only the pinned prior exact typed proof patch, not RPC or sockets.
 runpy.run_path(str(A/'stage.py'),run_name='prior_retained_acceptance')['retain_acceptance'](root)
 assert sha(root/'integrated/replay.blood')=='ac8a5ac04dd9559c0c04f0a31e8a89e171b528536f55146f0274e9465882745f'
 assert sha(root/'bridge/bridge.blood')=='055feb90d0595beb77b2460c473fe9c1c4fcf4736f4074cab70f4a15a20db9cb'
def stage(root,net,smt,record=False):
 for l in (H/'SOURCE-SHA256.txt').read_text().splitlines():
  d,n=l.split('  ');assert sha(P/n)==d,n
 runpy.run_path(str(OLD/'stage.py'),run_name='prior_body')['stage'](root,net,smt,False)
 patch_proof(root)
 r=root/'dynamic-receiver'
 for n in ('entry.blood','accepted_index.blood','accepted_disk.blood','controls_accepted.blood'):shutil.copyfile(H/n,r/n)
 txt=''.join(f'{sha(x)}  {x.relative_to(root)}\n'for x in sorted(root.rglob('*'))if x.is_file());p=H/'STAGED-SHA256.txt'
 if record:p.write_text(txt)
 else:assert p.read_text()==txt
 print('Exact archival accepted source+selected index stage',len(txt.splitlines()),flush=True)
if __name__=='__main__':
 a=argparse.ArgumentParser()
 for n in ('stage','net','smt'):a.add_argument('--'+n,type=Path,required=True)
 a.add_argument('--record',action='store_true');o=a.parse_args()
 for p in (o.stage,o.net,o.smt):p.mkdir()
 stage(o.stage,o.net,o.smt,o.record)
