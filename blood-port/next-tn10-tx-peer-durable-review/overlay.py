#!/usr/bin/env python3
"""Reproduce source-only current paired checkpoint composite, no binary."""
from pathlib import Path
import hashlib,json,re,shutil,sys
H=Path(__file__).resolve().parent
BASE='d328bd4c5809491e78d0f1cd3c764c48c8c09c6ec706ce464026afbb3a183529'
FINAL='8f9b00acd9280a7e222021335362d32a3fb16a60b7bdb69d92830a39e8373077'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def ledger(w):return hashlib.sha256(''.join(f'{sha(p)}  {p.relative_to(w)}\n'for p in sorted(w.rglob('*'))if p.is_file()and not any(q.startswith('.')or q=='__pycache__'for q in p.relative_to(w).parts)).encode()).hexdigest()
def install(ws,acq):
 assert ledger(ws)==BASE
 expected={'package.blood':'b75f541cba190a5749f19834d5220cd618c3b1a9b50d40a41a19a3d881de04b7','staging.blood':'07508772b02b1ed932b45f143b443ed139646de4e74e3fffe8314e6e0ed799d4','current.blood':'6c562703818d8b8395f2ccca1d5a8af6f34d95824126ba48f7f9715723dbbcf1'}
 assert sha(acq/'peer_selection.blood')=='65f42e3cb9131307db2151109486bbe30e1627e9465f60d8463eb1210d1af055'
 assert sha(acq/'package.blood')=='c9d224aea1674dc945a8995fcad82355e2712e97b3cae51b748d3477d7358d82'
 d=ws/'tx-peer-durable';d.mkdir()
 for n,h in expected.items():assert sha(H/n)==h;shutil.copyfile(H/n,d/n)
 q=ws/'tx-peer-selection';q.mkdir();shutil.copyfile(acq/'peer_selection.blood',q/'peer_selection.blood')
 s=(acq/'package.blood').read_text().replace('caps:[]','caps:[.Fs]')
 for n in ('kaspa_tn10_tx_relay_request_lifecycle','kaspa_tn10_tx_relay_progression','kaspa_tn10_local_predecessor_authority'):s=s.replace('Dep{name:"'+n+'"}','Dep{name:"'+n+'",caps:[.Fs]}')
 p=q/'package.blood';p.write_text(s);assert sha(p)=='f4678ea626b17c37f5db52cc0141122017ed8a837c38e00233d2de8103a75f97'
 p=ws/'workspace.blood';m=re.search(r'members:\s*(\[[^\]]*\])\s*,\s*toolchain:',p.read_text());members=json.loads(m[1])+['tx-peer-selection','tx-peer-durable'];p.write_text('Workspace{members:'+json.dumps(sorted(set(members)))+',toolchain:"0.0.22"}\n')
 assert ledger(ws)==FINAL
if __name__=='__main__':
 original,out,acq=map(Path,sys.argv[1:]);assert ledger(original)==BASE
 shutil.copytree(original,out,ignore=shutil.ignore_patterns('.blood','.git','__pycache__','*.pyc'));install(out,acq)
 assert ledger(original)==BASE;print(FINAL)
