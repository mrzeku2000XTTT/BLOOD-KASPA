#!/usr/bin/env python3
"""Read-only future actual owner integration plan; no stage or compile.
This larger graph is NOT the current rootless capability-free test target.
"""
from pathlib import Path
import argparse,hashlib,json,ast
sha=lambda b:hashlib.sha256(b).hexdigest()
def read(path,h):
 b=path.read_bytes();assert sha(b)==h,path;return b
def main():
 p=argparse.ArgumentParser()
 for n in ('stage','ledger','footprint','parent-plan','notify-proposal'):p.add_argument('--'+n,type=Path,required=True)
 a=p.parse_args();ledger=read(a.ledger,'2b6501d23f4540f5f3ed2e6e47d2515734879ec900943fe275e174f2add857ab');base={n:h for h,n in (l.split('  ',1)for l in ledger.decode().splitlines())};assert len(base)==475
 j=json.loads(read(a.footprint/'proposal/SEGMENTATION.json','324896879e762c5d93a9ce1274944b94743f26d7fa54bd627f27bf9b5af92fc5'))
 parent=json.loads(read(a.parent_plan,'eaad842cffa2184c2798142e03cea18c5fbe054279d9a9e682671593b661dd8d'));g=parent['static_dependency_graph'];out=set()
 def visit(n):
  if n in out:return
  out.add(n)
  for d in g[n]:visit(d)
 visit('kaspa_node_rpc_genesis_parity');assert len(out)==64 and set(j['archive_driver_packages'])-out=={'kaspa_archive_fixture_rpc_front'} and not out-set(j['archive_driver_packages'])
 dirs=sorted(j['archive_driver_packages'][n] for n in out)
 files={}
 for n,h in j['archive_driver_src_hashes'].items():
  if n=='workspace.blood' or n.startswith('archive-fixture-front/'):continue
  assert base[n]==h
  files[n]=read(a.stage/n,h)
 files['workspace.blood']=('Workspace { members: '+json.dumps(dirs)+', toolchain: "0.0.22" }\n').encode()
 proposal=read(a.notify_proposal/'PACKAGE-SHA256.txt','102e2fd3cb52fe6c4f0921d0522484f94c4c83cc5e3abd252f1078f5f07b4500')
 for line in proposal.decode().splitlines():
  h,n=line.split('  ',1)
  if n in ('notify_controls.blood','notify_state_tests.blood','notify_wire_tests.blood'):
   dst='rpc-parity/'+n;assert dst not in files;files[dst]=read(a.notify_proposal/n,h)
 assert len(files)==209 and all(b'.Net' not in b for p,b in files.items() if p.endswith('/package.blood'))
 print(json.dumps({'scope':'future actual existing rpc-parity owner tests appended; no dispatch registration or current authority','source_only_no_materialization':True,'packages':64,'files':len(files),'bytes':sum(map(len,files.values())),'sha256':{n:sha(b)for n,b in sorted(files.items())},'caps':'existing owner retains its prior Fs-only dependency closure; no new capabilities, not rootless pure minimal gate','current_dispatch_unchanged':True,'current_listener_registration':False,'notes':'after minimum pure test succeeds and approved higher-cap serial slot, check/lint actual owner plus six tests; keep old exact genesis/current route refusals regression distinct; no listener/build/runtime in this plan'},indent=2,sort_keys=True))
if __name__=='__main__':main()
