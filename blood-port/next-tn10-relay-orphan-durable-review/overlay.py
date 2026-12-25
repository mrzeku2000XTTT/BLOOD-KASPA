#!/usr/bin/env python3
"""Reproduce the exact checked source-only composite, no node build."""
from pathlib import Path
import hashlib,json,re,shutil,sys
H=Path(__file__).resolve().parent
BASE='fb26092b4aef4a9cd48ec2339a0bae052bd0fcd55ab2a8a686124581b889725e'
FINAL='1bccf5511ead770d8c95738bf330d858269818062263ebb47c2f91fd09b7df8f'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def ledger(w):return hashlib.sha256(''.join(f'{sha(p)}  {p.relative_to(w)}\n'for p in sorted(w.rglob('*'))if p.is_file()and not any(q.startswith('.')or q=='__pycache__'for q in p.relative_to(w).parts)).encode()).hexdigest()
def install(ws,scheduler):
 assert ledger(ws)==BASE
 expected={'package.blood':'cc28e82cc9ffeb08ad5ef9666a7141dfda9e5175c3ff7700df4c76ca225e5d58','staging.blood':'2cbc30ffe123da6125262b0faffeba7d7dbd16bf7e5b58f97cea59b9dc119d3e','current.blood':'c2d194274c2449a9310cba2ca8d7a407febb8f530d9031f7c3e5aacb1e5a755d'}
 assert sha(scheduler/'scheduler.blood')=='f19b73ffe92984b407c9863d94b2ed9237bbf7f78e2a4e7defe027f9722ea4b7'
 assert sha(scheduler/'package.blood')=='a4f345b0af22eb62892f46b53e127fbc100015b33d7631dbaec97630ca08b019'
 d=ws/'relay-durable';d.mkdir()
 for n,v in expected.items():
  assert sha(H/n)==v;shutil.copyfile(H/n,d/n)
 a=ws/'relay-dependency';a.mkdir();shutil.copyfile(scheduler/'scheduler.blood',a/'scheduler.blood')
 s=(scheduler/'package.blood').read_text().replace('caps:[]','caps:[.Fs]').replace('Dep{name:"kaspa_tn10_relay_orphan_progression"}','Dep{name:"kaspa_tn10_relay_orphan_progression",caps:[.Fs]}').replace('Dep{name:"kaspa_tn10_local_predecessor_authority"}','Dep{name:"kaspa_tn10_local_predecessor_authority",caps:[.Fs]}')
 p=a/'package.blood';p.write_text(s);assert sha(p)=='a3c4fc0e91833f9266a1abb7ec7a95451dad5f391fae4d36ae86e252ef1d6d86'
 p=ws/'workspace.blood';s=p.read_text();m=re.search(r'members:\s*(\[[^\]]*\])\s*,\s*toolchain:',s);members=json.loads(m[1])+['relay-dependency','relay-durable'];p.write_text('Workspace{members:'+json.dumps(sorted(set(members)))+',toolchain:"0.0.22"}\n')
 assert ledger(ws)==FINAL
if __name__=='__main__':
 original,out,scheduler=map(Path,sys.argv[1:]);assert ledger(original)==BASE
 shutil.copytree(original,out,ignore=shutil.ignore_patterns('.blood','.git','__pycache__','*.pyc'));install(out,scheduler)
 assert ledger(original)==BASE;print(FINAL)
