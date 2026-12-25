"""Pin the completed combined loopback stage, add snapshot and public route.

Only operates on a disposable copy. No fixture server or recorded frames
are added to the production consumer. No public endpoint is dialed.
"""
import argparse,hashlib,importlib.util,json,re,shutil,sys
from pathlib import Path
from transport_factor import factor
H=Path(__file__).resolve().parent;P=H.parent
BASE='2750d1ce54a3b1b621aa75e9fc7a54c4400a93615d4e1cfe2b154a13ac9c45b4'
PINS={
 'next-tn10-public-proof-policy/policy.blood':'1a3d4db1f9cc0136fa008cd991167cb29ad991ffebc02e21250f9e14edc4a739',
 'next-tn10-public-proof-policy/package.blood':'8a5a808068d09df9cd9b3950f77503574b8254a4fa95c53c6ea86a371fb6c037',
 'next-tn10-proof-snapshot-gate/overlay.py':'12ea85e319b0a6989693976dd75bbd383f79e0484c2e5aded5cfdc69d4301220',
 'next-tn10-proof-snapshot-gate/runtime_hook.blood':'82d8a8f7a55c44a54292d9f628b37f5655b996b565ace95e3af7e8363246648c',
 'next-tn10-public-proof-discovery/discovery.blood':'81d20cf4e1980e538268635f454e20eeeddc9017931dad49b5ff3d0397195ce6',
 'next-tn10-public-proof-discovery/package.blood':'020f6386777078d231fd79229999198251480672f7bdbc9734b8f8289e37c6e6'}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def ledger(w):return hashlib.sha256(''.join(f'{sha(p)}  {p.relative_to(w)}\n'for p in sorted(w.rglob('*'))if p.is_file()and not any(q.startswith('.')or q=='__pycache__'for q in p.relative_to(w).parts)).encode()).hexdigest()
def replace(p,a,b):
 t=p.read_text();assert t.count(a)==1,(p,a);p.write_text(t.replace(a,b))
def install(ws):
 assert ledger(ws)==BASE,'Unexpected combined base'
 for n,x in PINS.items():assert sha(P/n)==x,n
 file=P/'next-tn10-proof-snapshot-gate/overlay.py';sp=importlib.util.spec_from_file_location('snapshot_binding_overlay',file);m=importlib.util.module_from_spec(sp);sp.loader.exec_module(m);m.install(ws)
 snapshot_ledger=ledger(ws)
 assert snapshot_ledger=="965cd4738295df47c58580eb85c11301965abcf60e2a54c91e343cb11cd6eb24","Unexpected snapshot stage"
 for name,source,names in [('public-policy','next-tn10-public-proof-policy',('policy.blood','package.blood')),('public-discovery','next-tn10-public-proof-discovery',('discovery.blood','package.blood'))]:
  d=ws/name;d.mkdir()
  for n in names:shutil.copyfile(P/source/n,d/n)
 client=ws/'proof-client';ac=ws/'native-acquire'
 factor(client)
 shutil.copyfile(H/'public_connector.blood',client/'public_connector.blood')
 shutil.copyfile(H/'public_progression.blood',ac/'public_progression.blood')
 for pkg in (client/'package.blood',ac/'package.blood'):
  replace(pkg,'deps:[','deps:[Dep{name:"kaspa_tn10_public_proof_policy"},')
 f=ws/'native-node/unified_entry.blood';needle='if cmd==.Some("loopback-proof-progression"){return kaspa.tn10_native_acquisition.loopback_proof_progression_command()}'
 replace(f,needle,needle+'\n   if cmd==.Some("public-proof-once"){return kaspa.tn10_native_acquisition.public_proof_once_command()}')
 replace(f,' loopback-proof-progression LOOKAHEAD_PIN LOCATOR SHA PORT MODE (literal loopback only)',' loopback-proof-progression LOOKAHEAD_PIN LOCATOR SHA PORT MODE (literal loopback only)\\n--offline-acquire PREFIX ROSTER SHA public-proof-once LOOKAHEAD_PIN LOCATOR SHA ALLOWLIST SHA HOST PORT MODE --approve-one-proof-request')
 w=ws/'workspace.blood';t=w.read_text();q=re.search(r'members:\s*(\[[^\]]*\])\s*,\s*toolchain:',t);assert q
 members=json.loads(q[1]);assert not {'public-policy','public-discovery'}&set(members);members+=['public-policy','public-discovery']
 w.write_text('Workspace { members: '+json.dumps(sorted(members))+', toolchain: "0.0.22" }\n')
 final=ledger(ws);assert final=="f213ef835e877b8fe1170740fe4eacbc2c2fdfed7e5f597b1899fe0599c6735a","Unexpected combined source stage"
 return dict(base_source_ledger=BASE,snapshot_source_ledger=snapshot_ledger,combined_source_ledger=final,pinned_integration_inputs=PINS)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('prior',type=Path);p.add_argument('out',type=Path);a=p.parse_args();sys.dont_write_bytecode=True
 assert ledger(a.prior)==BASE;shutil.copytree(a.prior,a.out,ignore=shutil.ignore_patterns('.blood','.git','__pycache__','*.pyc'))
 receipt=install(a.out);assert ledger(a.prior)==BASE;print(json.dumps(receipt,indent=2))
