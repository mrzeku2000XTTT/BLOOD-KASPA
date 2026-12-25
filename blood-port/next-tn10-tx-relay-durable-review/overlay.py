#!/usr/bin/env python3
"""Reproduce the checked typed bridge source stage, no node binary or network."""
from pathlib import Path
import hashlib,json,re,shutil,sys
H=Path(__file__).resolve().parent
BASE='fb26092b4aef4a9cd48ec2339a0bae052bd0fcd55ab2a8a686124581b889725e'
FINAL='2d9002000bf4fa0a1cce0a4d6e2f5623938e2120588443068f2772790653e4c4'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def ledger(w):return hashlib.sha256(''.join(f'{sha(p)}  {p.relative_to(w)}\n'for p in sorted(w.rglob('*'))if p.is_file()and not any(q.startswith('.')or q=='__pycache__'for q in p.relative_to(w).parts)).encode()).hexdigest()
def install(ws,acquisition):
 assert ledger(ws)==BASE
 expected={'package.blood':'3aec4492b19077a9f1d53241afd631c750a4f5e6492e5d792e4f661cedddc165','staging.blood':'1a1ad0b1d099892f925a6a999873a4f7fac5f5e9bb3980fb333aab75292077e6','current.blood':'61abe88b835d493e88e1d348b54cb23e51db79ef0bd75fa8b665864082606726'}
 assert sha(acquisition/'txrelay.blood')=='1bb6d744bfcec3b456e5c237bec6d978d3165d72c3faf57ebc0e754302ada7b5'
 assert sha(acquisition/'package.blood')=='a1f4763896565189e5997d428090f49d3a9046dc809bc853d06f9cb96cbeb7ed'
 d=ws/'tx-relay-durable';d.mkdir()
 for n,v in expected.items():
  assert sha(H/n)==v;shutil.copyfile(H/n,d/n)
 q=ws/'tx-relay-capture';q.mkdir();shutil.copyfile(acquisition/'txrelay.blood',q/'txrelay.blood')
 s=(acquisition/'package.blood').read_text().replace('caps:[]','caps:[.Fs]').replace('Dep{name:"kaspa_tn10_local_predecessor_authority"}','Dep{name:"kaspa_tn10_local_predecessor_authority",caps:[.Fs]}')
 p=q/'package.blood';p.write_text(s);assert sha(p)=='000208af4617f0e47a8eebb35f1c4454309b5ffc6dbe4963f26936a4574556d5'
 p=ws/'workspace.blood';m=re.search(r'members:\s*(\[[^\]]*\])\s*,\s*toolchain:',p.read_text());members=json.loads(m[1])+['tx-relay-capture','tx-relay-durable'];p.write_text('Workspace{members:'+json.dumps(sorted(set(members)))+',toolchain:"0.0.22"}\n')
 assert ledger(ws)==FINAL
if __name__=='__main__':
 original,out,acquisition=map(Path,sys.argv[1:]);assert ledger(original)==BASE
 shutil.copytree(original,out,ignore=shutil.ignore_patterns('.blood','.git','__pycache__','*.pyc'));install(out,acquisition)
 assert ledger(original)==BASE;print(FINAL)
