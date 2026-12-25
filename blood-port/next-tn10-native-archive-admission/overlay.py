"""Source-only isolated archive admission integration (stage 25).
Verify exact prior release and separately frozen component source ledgers.
No current state or network effects.
"""
from pathlib import Path
import hashlib,json,re,shutil,sys,argparse,subprocess
H=Path(__file__).resolve().parent
BASE='d8a08bb7fc58f822e8acd8a90997021bf690068dac5759f5a764b6e42b63ed12'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def ledger(w):return hashlib.sha256(''.join(f'{sha(p)}  {p.relative_to(w)}\n'for p in sorted(w.rglob('*'))if p.is_file()and not any(q.startswith('.')or q=='__pycache__'for q in p.relative_to(w).parts)).encode()).hexdigest()
def rep(p,a,b):
 s=p.read_text();assert s.count(a)==1,(p,a);p.write_text(s.replace(a,b))
def install(ws,root,repo):
 assert ledger(ws)==BASE
 prev={str(f.relative_to(ws)):sha(f)for f in sorted(ws.rglob('*.blood'))}
 q=root/'reachability/next-tn10-historical-consensus-qualification';v=root/'validation/next-tn10-historical-block-admission';d=root/'storage/next-tn10-archive-admission-storage'
 # Exact pins written after agents' actual qualification/storage verification.
 pins=json.loads((H/'component-pins.json').read_text())
 for k,p,files in (('qualification',q,pins['qualification']),('validation',v,pins['validation']),('storage',d,pins['storage'])):
  for name,digest in files.items():assert sha(p/name)==digest,(k,name)
 subprocess.run([sys.executable,'-B',str(q/'overlay.py'),str(ws),'--repo',str(repo),'--validation',str(v)],check=True,stdout=subprocess.DEVNULL)
 subprocess.run([sys.executable,'-B',str(d/'overlay.py'),str(ws)],check=True,stdout=subprocess.DEVNULL)
 ac=ws/'native-acquire'
 for n in ('fixture_reader.blood','archive_progression.blood'):shutil.copyfile(H/n,ac/n)
 names=('kaspa_historical_indexed_state_replay','kaspa_utxo_state','kaspa_utxo_value_codec','kaspa_next_tn10_historical_block_admission','kaspa_historical_consensus_qualification')
 deps=''.join('Dep{name:"'+n+'"},'for n in names)+'Dep{name:"kaspa_archive_indexed_persistent_state",caps:[.Fs]},'
 rep(ac/'package.blood','deps:[','deps:['+deps)
 f=ws/'native-node/unified_entry.blood';needle='if cmd==.Some("offline-tx-mempool-review"){return kaspa.tn10_native_acquisition.offline_tx_mempool_review_command()}'
 rep(f,needle,needle+'\n   if cmd==.Some("offline-archive-admission"){return kaspa.tn10_native_acquisition.offline_archive_admission_command()}')
 rep(f,' offline-tx-mempool-review LOOKAHEAD_PIN OWNER_A OWNER_B ARCHIVE_FILE SHA BUNDLE SHA [retain|recover PATH --diagnostic-pair-only]',' offline-tx-mempool-review LOOKAHEAD_PIN OWNER_A OWNER_B ARCHIVE_FILE SHA BUNDLE SHA [retain|recover PATH --diagnostic-pair-only]\\n--offline-acquire PREFIX ROSTER SHA offline-archive-admission LOOKAHEAD_PIN ARCHIVE_FILE SHA [initialize|stage|commit|reopen-parent|reopen PATH --archive-diagnostic-only]')
 changed=sorted(n for n,x in prev.items()if sha(ws/n)!=x)
 expected=['archive-disk/index.blood','archive-disk/package.blood','historical/archive_roster.blood','native-acquire/package.blood','native-node/unified_entry.blood','workspace.blood']
 assert changed==expected,changed
 return {'previousLedger':BASE,'newLedger':ledger(ws),'previousUnchanged':len(prev)-len(changed),'changed':changed,'componentPins':pins}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('prior',type=Path);p.add_argument('root',type=Path);p.add_argument('repo',type=Path);p.add_argument('out',type=Path);a=p.parse_args();sys.dont_write_bytecode=True
 assert ledger(a.prior)==BASE;shutil.copytree(a.prior,a.out,ignore=shutil.ignore_patterns('.blood','.git','__pycache__','*.pyc'));r=install(a.out,a.root,a.repo);assert ledger(a.prior)==BASE;print(json.dumps(r,indent=2))
