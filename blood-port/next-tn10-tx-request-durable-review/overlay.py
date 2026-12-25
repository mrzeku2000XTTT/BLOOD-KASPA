#!/usr/bin/env python3
"""Reproduce source-only typed lifecycle/retention composite, no binary."""
from pathlib import Path
import hashlib,json,re,shutil,sys
H=Path(__file__).resolve().parent
BASE='2d9002000bf4fa0a1cce0a4d6e2f5623938e2120588443068f2772790653e4c4'
FINAL='d328bd4c5809491e78d0f1cd3c764c48c8c09c6ec706ce464026afbb3a183529'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def ledger(w):return hashlib.sha256(''.join(f'{sha(p)}  {p.relative_to(w)}\n'for p in sorted(w.rglob('*'))if p.is_file()and not any(q.startswith('.')or q=='__pycache__'for q in p.relative_to(w).parts)).encode()).hexdigest()
def install(ws,life):
 assert ledger(ws)==BASE
 expected={'package.blood':'89fff6352bd74fba4928c8e20af22a14a7114cdf0a5cd78f8e8cc8b0d4641c22','staging.blood':'b687be4ac0b525bc621e6c8dab2fcafea8fd3b4fcd8f39f9c53e470f8afceb29','current.blood':'3978eacfa8f19ecb6319c39525ee2fc0272643815341e6ccb7fbfa75e0d1fac9'}
 assert sha(life/'lifecycle.blood')=='6a31788ae92372d89c79f7d4322289c099c2cd6f52a88936610fe6bb6e3a7c02'
 assert sha(life/'package.blood')=='dc3b17f7a41d1172163ece710f2316bc0243148d09ec73c7b13d55daa84e68f9'
 d=ws/'tx-request-durable';d.mkdir()
 for n,x in expected.items():assert sha(H/n)==x;shutil.copyfile(H/n,d/n)
 q=ws/'tx-request-life';q.mkdir();shutil.copyfile(life/'lifecycle.blood',q/'lifecycle.blood')
 s=(life/'package.blood').read_text().replace('caps:[]','caps:[.Fs]').replace('Dep{name:"kaspa_tn10_tx_relay_progression"}','Dep{name:"kaspa_tn10_tx_relay_progression",caps:[.Fs]}').replace('Dep{name:"kaspa_tn10_local_predecessor_authority"}','Dep{name:"kaspa_tn10_local_predecessor_authority",caps:[.Fs]}')
 p=q/'package.blood';p.write_text(s);assert sha(p)=='211ac3219e44053aced7d3f12074bc2965873931fc1c510283a0ba90105cfd7f'
 p=ws/'workspace.blood';m=re.search(r'members:\s*(\[[^\]]*\])\s*,\s*toolchain:',p.read_text());members=json.loads(m[1])+['tx-request-life','tx-request-durable'];p.write_text('Workspace{members:'+json.dumps(sorted(set(members)))+',toolchain:"0.0.22"}\n')
 assert ledger(ws)==FINAL
if __name__=='__main__':
 original,out,life=map(Path,sys.argv[1:]);assert ledger(original)==BASE
 shutil.copytree(original,out,ignore=shutil.ignore_patterns('.blood','.git','__pycache__','*.pyc'));install(out,life)
 assert ledger(original)==BASE;print(FINAL)
