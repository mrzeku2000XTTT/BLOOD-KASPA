"""Source-only exact integration of configured-genesis body wire diagnostic
and durable isolated-body replay. No archived wire fixture bodies embedded.
"""
import argparse,ast,hashlib,importlib.util,json,re,shutil,sys
from pathlib import Path
H=Path(__file__).resolve().parent;P=H.parent
BASE='6558465cfdcfa4932d756077debcb0336828e5e5cfe0a0ad45bb7315752f5f3b'
PINS={'next-tn10-ibd-body-progression/capture.blood':'5fa41da9a95f4c9407e7abe0a308820764dfdc97045a25791f9b88371ba9f7f5',
 'next-tn10-ibd-body-progression/package.blood':'be1254d07311af35f868fe0a3bdc8912a0c957688f54768b9296d680912b77e0',
 'peer-header-transport/transport/public_fixture.blood':'cf5dccd9694eccacaad6f2d40cfa026f01328fad91bb6f1cf9c0083a6fa060a7',
 'next-tn10-ibd-batch-staging/overlay.py':'4b1fc6918256011429e5b75eba6ce5a0ec221b0dfba4e6499a5434170ae9ce38',
 'next-tn10-ibd-batch-staging/current.blood':'ba955d05c99664bf8a4bf3651ba378c7b519d00409002f459503a8a8b7a2d3dd',
 'next-tn10-ibd-batch-staging/current-package.blood.txt':'0d571dee975bf2b280ccd771661f2d65aeef92d2291872e5233a4faa8d6921ab',
 'next-tn10-ibd-batch-staging/current-command.blood':'eed735ade08af5f5ac8caefbe4b8489ddbe359a97f5d3a6b12e991d0e42c0270'}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def ledger(w):return hashlib.sha256(''.join(f'{sha(p)}  {p.relative_to(w)}\n'for p in sorted(w.rglob('*'))if p.is_file()and not any(q.startswith('.')or q=='__pycache__'for q in p.relative_to(w).parts)).encode()).hexdigest()
def replace(p,a,b):
 t=p.read_text();assert t.count(a)==1,(p,a);p.write_text(t.replace(a,b))
def install(ws):
 assert ledger(ws)==BASE,'Unexpected combined header base'
 for n,x in PINS.items():assert sha(P/n)==x,n
 client=ws/'proof-client';ac=ws/'native-acquire'
 protected=[client/'client.blood',client/'public_connector.blood',client/'trusted_reference.blood',client/'header_reference.blood',ac/'public_progression.blood',ac/'trusted_progression.blood',ac/'header_progression.blood',ac/'archive_range_review.blood']
 old_hashes={str(f.relative_to(ws)):sha(f)for f in protected}
 d=ws/'ibd-body-capture';d.mkdir()
 for n in('capture.blood','package.blood'):shutil.copyfile(P/'next-tn10-ibd-body-progression'/n,d/n)
 # Only the independently pinned configured genesis constant, not
 # surrounding full-block/body response or archived fixtures.
 text=(P/'peer-header-transport/transport/public_fixture.blood').read_text()
 match=re.search(r'fn genesis_wire\(\)->Vec<u8> \{ (\[[^\]]*\]) \}',text);assert match
 g=bytes(ast.literal_eval(match[1]));assert len(g)==161 and hashlib.sha256(g).hexdigest()=='d6621804212c6a52ec0bf7365ef538e4542ab86c90141541ad7c9aa18c8418fb'
 (client/'genesis_nested_header.blood').write_text('namespace kaspa.reference\npriv fn known_genesis_nested_header()->Vec<u8>{'+str(list(g))+'}\n')
 shutil.copyfile(H/'body_reference.blood',client/'body_reference.blood')
 shutil.copyfile(H/'body_progression.blood',ac/'body_progression.blood')
 shutil.copyfile(H/'archive_body_review.blood',ac/'archive_body_review.blood')
 replace(client/'package.blood','deps:[','deps:[Dep{name:"kaspa_tn10_ibd_body_progression"},Dep{name:"kaspa_genesis_bootstrap"},Dep{name:"kaspa_peer_header_transport"},Dep{name:"kaspa_peer_block_body_transport"},')
 replace(ac/'package.blood','deps:[','deps:[Dep{name:"kaspa_tn10_ibd_body_progression"},Dep{name:"kaspa_peer_block_body_transport"},')
 f=ws/'native-node/unified_entry.blood';needle='if cmd==.Some("offline-header-range-review"){return kaspa.tn10_native_acquisition.offline_header_range_review_command()}'
 replace(f,needle,needle+'\n   if cmd==.Some("loopback-body-diagnostic"){return kaspa.tn10_native_acquisition.loopback_body_diagnostic_command()}\n   if cmd==.Some("offline-body-replay-review"){return kaspa.tn10_native_acquisition.offline_body_replay_review_command()}')
 replace(f,' offline-header-range-review LOOKAHEAD_PIN FRAME_BUNDLE SHA',' offline-header-range-review LOOKAHEAD_PIN FRAME_BUNDLE SHA\\n--offline-acquire PREFIX ROSTER SHA loopback-body-diagnostic LOOKAHEAD_PIN PORT --genesis-diagnostic-only\\n--offline-acquire PREFIX ROSTER SHA offline-body-replay-review LOOKAHEAD_PIN FRAME_BUNDLE SHA')
 w=ws/'workspace.blood';q=re.search(r'members:\s*(\[[^\]]*\])\s*,\s*toolchain:',w.read_text());assert q
 members=json.loads(q[1]);assert 'ibd-body-capture'not in members;members+=['ibd-body-capture']
 w.write_text('Workspace { members: '+json.dumps(sorted(members))+', toolchain: "0.0.22" }\n')
 before_batch=ledger(ws)
 batch=P/'next-tn10-ibd-batch-staging/overlay.py';sp=importlib.util.spec_from_file_location('storage_current_batch_overlay',batch);m=importlib.util.module_from_spec(sp);sp.loader.exec_module(m);m.install(ws)
 assert old_hashes=={str(f.relative_to(ws)):sha(f)for f in protected}
 assert before_batch=="afae51cc981d201c440593efadd941a75813fdd73b4b700b80b63f8e9ad98fc0","Unexpected body stage"
 final=ledger(ws);assert final=="f3f790eaae7f828500e7cdd243b2a3f0ddc5e2cad77802fd27f96726a872c1d8","Unexpected combined body/batch source"
 return dict(base_source_ledger=BASE,body_before_batch_source_ledger=before_batch,combined_source_ledger=final,prior_public_trusted_header_paths_unchanged=old_hashes,pinned_inputs=PINS)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('prior',type=Path);p.add_argument('out',type=Path);a=p.parse_args();sys.dont_write_bytecode=True
 assert ledger(a.prior)==BASE;shutil.copytree(a.prior,a.out,ignore=shutil.ignore_patterns('.blood','.git','__pycache__','*.pyc'))
 receipt=install(a.out);assert ledger(a.prior)==BASE;print(json.dumps(receipt,indent=2))
