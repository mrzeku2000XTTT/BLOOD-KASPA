"""Source-only isolated archive sibling reorg integration.
No current consensus, network or existing state edits.
"""
from pathlib import Path
import hashlib,json,shutil,sys,argparse,subprocess
H=Path(__file__).resolve().parent
BASE='5d8c988e5db5dab37da33014124baec128be160f466dd2db599334a2cffc429e'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def ledger(w):return hashlib.sha256(''.join(f'{sha(p)}  {p.relative_to(w)}\n'for p in sorted(w.rglob('*'))if p.is_file()and not any(q.startswith('.')or q=='__pycache__'for q in p.relative_to(w).parts)).encode()).hexdigest()
def rep(p,a,b):
 s=p.read_text();assert s.count(a)==1,(p,a);p.write_text(s.replace(a,b))
def install(ws,root):
 assert ledger(ws)==BASE
 prev={str(f.relative_to(ws)):sha(f)for f in sorted(ws.rglob('*.blood'))}
 q=root/'reachability/next-tn10-archive-selected-sibling-reorg';d=root/'storage/next-tn10-archive-sibling-reorg-storage';pins=json.loads((H/'component-pins.json').read_text())
 for k,p in [('reorg',q),('storage',d)]:
  for name,digest in pins[k].items():assert sha(p/name)==digest,(k,name)
 for p in (q,d):subprocess.run([sys.executable,'-B',str(p/'overlay.py'),str(ws)],check=True,stdout=subprocess.DEVNULL)
 ac=ws/'native-acquire'
 for n in ('sibling_reader.blood','reorg_report.blood','reorg_progression.blood','reorg_disk_progression.blood'):shutil.copyfile(H/n,ac/n)
 rep(ac/'package.blood','deps:[','deps:[Dep{name:"kaspa_virtual_reorg_archive"},Dep{name:"kaspa_virtual_sequence_archive"},')
 f=ws/'native-node/unified_entry.blood';needle='if cmd==.Some("offline-archive-admission"){return kaspa.tn10_native_acquisition.offline_archive_admission_command()}'
 rep(f,needle,needle+'\n   if cmd==.Some("offline-archive-reorg"){return kaspa.tn10_native_acquisition.offline_archive_reorg_command()}')
 rep(f,' offline-archive-admission LOOKAHEAD_PIN ARCHIVE_FILE SHA [initialize|stage|commit|reopen-parent|reopen PATH --archive-diagnostic-only]',' offline-archive-admission LOOKAHEAD_PIN ARCHIVE_FILE SHA [initialize|stage|commit|reopen-parent|reopen PATH --archive-diagnostic-only]\\n--offline-acquire PREFIX ROSTER SHA offline-archive-reorg LOOKAHEAD_PIN ARCHIVE_FILE SHA [initialize|stage|commit|reopen-old|reopen PATH --archive-reorg-diagnostic-only]')
 changed=sorted(n for n,x in prev.items()if sha(ws/n)!=x)
 assert changed==['archive-disk/index.blood','archive-disk/package.blood','native-acquire/package.blood','native-node/unified_entry.blood','q-qualify/package.blood','q-qualify/qualification.blood'],changed
 return {'previousLedger':BASE,'newLedger':ledger(ws),'previousUnchanged':len(prev)-len(changed),'changed':changed,'componentPins':pins}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('prior',type=Path);p.add_argument('root',type=Path);p.add_argument('out',type=Path);a=p.parse_args();sys.dont_write_bytecode=True
 assert ledger(a.prior)==BASE;shutil.copytree(a.prior,a.out,ignore=shutil.ignore_patterns('.blood','.git','__pycache__','*.pyc'));r=install(a.out,a.root);assert ledger(a.prior)==BASE;print(json.dumps(r,indent=2))
