#!/usr/bin/env python3
"""Exact frozen p602 proof/storage with separate local-only archive query."""
from pathlib import Path
import argparse,hashlib,runpy,shutil,sys,json
H=Path(__file__).resolve().parent;P=H.parent;OLD=P/'archive-p602-durable-replay';sys.dont_write_bytecode=True
sha=lambda x:hashlib.sha256(x.read_bytes()).hexdigest()
def stage(root,net,smt,p602,record=False):
 for l in (H/'SOURCE-SHA256.txt').read_text().splitlines():
  d,n=l.split('  ');assert sha(P/n)==d,n
 runpy.run_path(str(OLD/'stage.py'),run_name='prior_p602_stage')['stage'](root,net,smt,p602,False)
 shutil.copyfile(H/'storage_reader.blood',root/'shards/p602_storage_reader.blood');shutil.copyfile(H/'offline_gate.blood',root/'p602-join/offline_p602_gate.blood')
 a=root/'p602-offline-reader';a.mkdir()
 for n in ('package.blood','query.blood'):shutil.copyfile(H/n,a/n)
 w=root/'workspace.blood';members=json.loads(w.read_text().split('members:',1)[1].split(',toolchain:',1)[0])
 for key in ('smt-live-client','smt-live-server','p602-client','p602-server'):
  members.remove(key);shutil.rmtree(root/key)
 members.append('p602-offline-reader');w.write_text('Workspace{members:'+json.dumps(members)+',toolchain:"0.0.22"}\n')
 ledger=''.join(f'{sha(x)}  {x.relative_to(root)}\n'for x in sorted(root.rglob('*'))if x.is_file());f=H/'STAGED-SHA256.txt'
 if record:f.write_text(ledger)
 else:assert f.read_text()==ledger
 print('exact prior p602 proof and offline reader source',len(ledger.splitlines()),'staged files',flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for n in ('stage','network-stage','smt-stage','p602-stage'):p.add_argument('--'+n,type=Path,required=True)
 p.add_argument('--record',action='store_true');a=p.parse_args()
 for q in (a.stage,a.network_stage,a.smt_stage,a.p602_stage):q.mkdir(parents=True)
 stage(a.stage,a.network_stage,a.smt_stage,a.p602_stage,a.record)
