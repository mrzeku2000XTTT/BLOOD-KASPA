from pathlib import Path
import hashlib,json,re,shutil,sys,argparse,subprocess
H=Path(__file__).resolve().parent
BASE='2dc763d53332d6204e236b97d83ddd20ac92ad5eacbe20db71b73a58436e9a28'
PINS=[
 ('tx-peer-selection','acquire/next-tn10-tx-relay-peer-selection',{'peer_selection.blood':'65f42e3cb9131307db2151109486bbe30e1627e9465f60d8463eb1210d1af055','package.blood':'c9d224aea1674dc945a8995fcad82355e2712e97b3cae51b748d3477d7358d82'}),
 ('orphan-tx-dependency','acquire/next-tn10-orphan-tx-dependency-review',{'orphan_dependency.blood':'fc91a1f168f7c5799e88ddaafb22d19d4fea8cc1ec1b4cdec9d0cc304521972f','package.blood':'733f6e742b19b4b8c86434d25a92607ea0bc7478d6012f7fbbecab0b30cccc38'}),
 ('mempool-revalidation','acquire/next-tn10-mempool-revalidation-review',{'revalidation.blood':'c6cb19bd99fa50bdf5625cc851a4c25f313bdcad2e00a1359e116724e94632f4','package.blood':'d674e0f90a72ed7a257b632eda46b36a0fac5ed33b8611a1c1f21b8ee55e0f5e'}),
 ('tx-request-durable','storage/next-tn10-tx-request-durable-review',{'current.blood':'3978eacfa8f19ecb6319c39525ee2fc0272643815341e6ccb7fbfa75e0d1fac9','staging.blood':'b687be4ac0b525bc621e6c8dab2fcafea8fd3b4fcd8f39f9c53e470f8afceb29','package.blood':'89fff6352bd74fba4928c8e20af22a14a7114cdf0a5cd78f8e8cc8b0d4641c22'}),
 ('tx-peer-durable','storage/next-tn10-tx-peer-durable-review',{'current.blood':'6c562703818d8b8395f2ccca1d5a8af6f34d95824126ba48f7f9715723dbbcf1','staging.blood':'07508772b02b1ed932b45f143b443ed139646de4e74e3fffe8314e6e0ed799d4','package.blood':'b75f541cba190a5749f19834d5220cd618c3b1a9b50d40a41a19a3d881de04b7'})]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def ledger(w):return hashlib.sha256(''.join(f'{sha(p)}  {p.relative_to(w)}\n'for p in sorted(w.rglob('*'))if p.is_file()and not any(q.startswith('.')or q=='__pycache__'for q in p.relative_to(w).parts)).encode()).hexdigest()
def rep(p,a,b):
 s=p.read_text();assert s.count(a)==1,(p,a);p.write_text(s.replace(a,b))
def install(ws,root):
 assert ledger(ws)==BASE
 prev={str(f.relative_to(ws)):sha(f)for f in sorted(ws.rglob('*.blood'))}
 for name,d,pins in PINS:
  src=root/d;dst=ws/name;dst.mkdir()
  for n,pin in pins.items():assert sha(src/n)==pin,n;shutil.copyfile(src/n,dst/n)
  if name in ('tx-peer-selection','orphan-tx-dependency','mempool-revalidation'):
   f=dst/'package.blood';rep(f,'caps:[]','caps:[.Fs]')
   for dep in ('kaspa_tn10_local_predecessor_authority','kaspa_tn10_tx_relay_request_lifecycle','kaspa_tn10_tx_relay_progression'):
    rep(f,'Dep{name:"'+dep+'"}','Dep{name:"'+dep+'",caps:[.Fs]}')
   if name=='mempool-revalidation':rep(f,'Dep{name:"kaspa_tn10_orphan_tx_dependency_review"}','Dep{name:"kaspa_tn10_orphan_tx_dependency_review",caps:[.Fs]}')
 script=root/'acquire/next-tn10-mempool-revalidation-review/apply_orphan_provenance.py';assert sha(script)=='af981ab7923d5f502aa10bf143530365db22d55794e8cb14fe824ba174179573'
 p=ws/'orphan-tx-dependency/orphan_dependency.blood';subprocess.run([sys.executable,'-B',str(script),str(p),str(p)],check=True,stdout=subprocess.DEVNULL);assert sha(p)=='0158f24f30eba998d2dbe6e74770aa1df8c76af5911564c2b96871b0d7b3aad7'
 ac=ws/'native-acquire'
 for n in ('archive_provenance.blood','mempool_bundle.blood','mempool_progression.blood'):shutil.copyfile(H/n,ac/n)
 deps=''.join('Dep{name:"'+n+'",caps:[.Fs]},'for n in ('kaspa_tn10_tx_relay_peer_selection','kaspa_tn10_orphan_tx_dependency_review','kaspa_tn10_mempool_revalidation_review','kaspa_tn10_tx_request_durable_review','kaspa_tn10_tx_peer_durable_review'))
 rep(ac/'package.blood','deps:[','deps:['+deps)
 f=ws/'native-node/unified_entry.blood';needle='if cmd==.Some("offline-tx-relay-review"){return kaspa.tn10_native_acquisition.offline_tx_relay_review_command()}'
 rep(f,needle,needle+'\n   if cmd==.Some("offline-tx-mempool-review"){return kaspa.tn10_native_acquisition.offline_tx_mempool_review_command()}')
 rep(f,' offline-tx-relay-review LOOKAHEAD_PIN OWNER BUNDLE SHA [retain|recover PATH --diagnostic-pair-only]',' offline-tx-relay-review LOOKAHEAD_PIN OWNER BUNDLE SHA [retain|recover PATH --diagnostic-pair-only]\\n--offline-acquire PREFIX ROSTER SHA offline-tx-mempool-review LOOKAHEAD_PIN OWNER_A OWNER_B ARCHIVE_FILE SHA BUNDLE SHA [retain|recover PATH --diagnostic-pair-only]')
 w=ws/'workspace.blood';m=re.search(r'members:\s*(\[[^\]]*\])\s*,\s*toolchain:',w.read_text());names=json.loads(m[1]);names += [p[0]for p in PINS];w.write_text('Workspace { members: '+json.dumps(sorted(names))+', toolchain: "0.0.22" }\n')
 changed=sorted(n for n,x in prev.items()if sha(ws/n)!=x);assert changed==['native-acquire/package.blood','native-node/unified_entry.blood','workspace.blood']
 return {'previousLedger':BASE,'newLedger':ledger(ws),'previousUnchanged':len(prev)-len(changed),'changed':changed,'componentPins':PINS,'orphanProvenanceOverlay':sha(script),'scopedOrphanSource':sha(p)}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('prior',type=Path);p.add_argument('root',type=Path);p.add_argument('out',type=Path);a=p.parse_args();sys.dont_write_bytecode=True
 assert ledger(a.prior)==BASE;shutil.copytree(a.prior,a.out,ignore=shutil.ignore_patterns('.blood','.git','__pycache__','*.pyc'));r=install(a.out,a.root);assert ledger(a.prior)==BASE;print(json.dumps(r,indent=2))
