#!/usr/bin/env python3
"""Retain prior exact native dynamic receiver proof/graph code but no network entry."""
from pathlib import Path
import hashlib,runpy,shutil,json,argparse,sys
H=Path(__file__).resolve().parent;P=H.parent;D=P/'archive-live-dynamic-receiver';sys.dont_write_bytecode=True
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def stage(root,net,smt,record=False):
 for l in (H/'SOURCE-SHA256.txt').read_text().splitlines():
  d,n=l.split('  ');assert sha(P/n)==d,n
 old=runpy.run_path(str(D/'stage.py'),run_name='frozen_dynamic_stage');old['sources'](False);old['stage'](root,net,smt,False)
 r=root/'dynamic-receiver';(r/'entry.blood').unlink()
 for n in ('entry.blood','package.blood','replay.blood','disk.blood','controls.blood'):shutil.copyfile(H/n,r/n)
 w=root/'workspace.blood';members=json.loads(w.read_text().split('members:',1)[1].split(',toolchain:',1)[0])
 for n in ('smt-live-client','smt-live-server'):
  if n in members:members.remove(n);shutil.rmtree(root/n)
 w.write_text('Workspace{members:'+json.dumps(members)+',toolchain:"0.0.22"}\n')
 ledger=''.join(f'{sha(x)}  {x.relative_to(root)}\n'for x in sorted(root.rglob('*'))if x.is_file());f=H/'STAGED-SHA256.txt'
 if record:f.write_text(ledger)
 else:assert f.read_text()==ledger
 print('Exact dynamic recorded candidate journal source files',len(ledger.splitlines()),flush=True)
if __name__=='__main__':
 a=argparse.ArgumentParser()
 for x in ('stage','net','smt'):a.add_argument('--'+x,type=Path,required=True)
 a.add_argument('--record',action='store_true');o=a.parse_args()
 for p in (o.stage,o.net,o.smt):p.mkdir(parents=True)
 stage(o.stage,o.net,o.smt,o.record)
