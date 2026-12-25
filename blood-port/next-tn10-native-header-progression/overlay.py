"""Pin full trusted-progression source; add only actual localhost header diagnostic."""
import argparse,hashlib,json,re,shutil,sys
from pathlib import Path
H=Path(__file__).resolve().parent;P=H.parent
BASE='d3a6173247e11ba020f897458f8f970b40811e87819493828253c9ddc162be05'
PINS={'next-tn10-ibd-header-progression/capture.blood':'c16c92427456ffa402df16979c7903f4cba07f29e488170a935941d6b3753c3e',
 'next-tn10-ibd-header-progression/package.blood':'1ba9836b44ab26a7a5e2635b3ce6b1a7945359502a4f4ba1254dd907f6556ad6'}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def ledger(w):return hashlib.sha256(''.join(f'{sha(p)}  {p.relative_to(w)}\n'for p in sorted(w.rglob('*'))if p.is_file()and not any(q.startswith('.')or q=='__pycache__'for q in p.relative_to(w).parts)).encode()).hexdigest()
def replace(p,a,b):
 t=p.read_text();assert t.count(a)==1,(p,a);p.write_text(t.replace(a,b))
def install(ws):
 assert ledger(ws)==BASE,'Unexpected combined trusted base'
 for n,x in PINS.items():assert sha(P/n)==x,n
 client=ws/'proof-client';ac=ws/'native-acquire'
 protected=[client/'client.blood',client/'public_connector.blood',client/'trusted_reference.blood',ac/'public_progression.blood',ac/'trusted_progression.blood']
 old_hashes={str(f.relative_to(ws)):sha(f)for f in protected}
 d=ws/'ibd-header-capture';d.mkdir()
 for n in('capture.blood','package.blood'):shutil.copyfile(P/'next-tn10-ibd-header-progression'/n,d/n)
 shutil.copyfile(H/'header_reference.blood',client/'header_reference.blood')
 shutil.copyfile(H/'header_progression.blood',ac/'header_progression.blood')
 shutil.copyfile(H/'archive_range_review.blood',ac/'archive_range_review.blood')
 replace(client/'package.blood','deps:[','deps:[Dep{name:"kaspa_tn10_ibd_header_progression"},Dep{name:"kaspa_peer_ibd_session"},Dep{name:"kaspa_peer_sync_messages"},')
 replace(ac/'package.blood','deps:[','deps:[Dep{name:"kaspa_tn10_ibd_header_progression"},Dep{name:"kaspa_peer_sync_messages"},')
 f=ws/'native-node/unified_entry.blood';needle='if cmd==.Some("loopback-trusted-diagnostic"){return kaspa.tn10_native_acquisition.loopback_trusted_diagnostic_command()}'
 replace(f,needle,needle+'\n   if cmd==.Some("loopback-header-diagnostic"){return kaspa.tn10_native_acquisition.loopback_header_diagnostic_command()}\n   if cmd==.Some("offline-header-range-review"){return kaspa.tn10_native_acquisition.offline_header_range_review_command()}')
 replace(f,' loopback-trusted-diagnostic LOOKAHEAD_PIN LOCATOR SHA PORT --genesis-diagnostic-only',' loopback-trusted-diagnostic LOOKAHEAD_PIN LOCATOR SHA PORT --genesis-diagnostic-only\\n--offline-acquire PREFIX ROSTER SHA loopback-header-diagnostic LOOKAHEAD_PIN PORT --genesis-diagnostic-only\\n--offline-acquire PREFIX ROSTER SHA offline-header-range-review LOOKAHEAD_PIN FRAME_BUNDLE SHA')
 w=ws/'workspace.blood';t=w.read_text();q=re.search(r'members:\s*(\[[^\]]*\])\s*,\s*toolchain:',t);assert q
 members=json.loads(q[1]);assert 'ibd-header-capture'not in members;members+=['ibd-header-capture']
 w.write_text('Workspace { members: '+json.dumps(sorted(members))+', toolchain: "0.0.22" }\n')
 assert old_hashes=={str(f.relative_to(ws)):sha(f)for f in protected}
 final=ledger(ws);assert final=="6558465cfdcfa4932d756077debcb0336828e5e5cfe0a0ad45bb7315752f5f3b","Unexpected final header source stage"
 return dict(base_source_ledger=BASE,combined_source_ledger=final,prior_public_and_trusted_paths_unchanged=old_hashes,pinned_capture_source=PINS)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('prior',type=Path);p.add_argument('out',type=Path);a=p.parse_args();sys.dont_write_bytecode=True
 assert ledger(a.prior)==BASE;shutil.copytree(a.prior,a.out,ignore=shutil.ignore_patterns('.blood','.git','__pycache__','*.pyc'))
 receipt=install(a.out);assert ledger(a.prior)==BASE;print(json.dumps(receipt,indent=2))
