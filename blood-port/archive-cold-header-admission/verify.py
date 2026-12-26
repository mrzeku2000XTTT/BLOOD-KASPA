from pathlib import Path
import argparse,hashlib,json,os,runpy,shutil,subprocess,tempfile,sys
H=Path(__file__).resolve().parent;P=H.parent;R=P.parent;A=P/'archive-post-elected-header-context';B=P/'tn10-header-bundle-context';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
sys.dont_write_bytecode=True
def stage(w,write):
 runpy.run_path(str(H/'check_stage.py'),run_name='new_stage')['stage'](w)
 s=''.join(f'{sha(x)}  {x.relative_to(w)}\n'for x in sorted(w.rglob('*'))if x.is_file());p=H/'STAGED-SHA256.txt';p.write_text(s)if write else None
 if not write:assert p.read_text()==s
def source(write):
 runpy.run_path(str(A/'verify.py'),run_name='prior_source')['source'](False);f=json.load(open(H/'FIXTURES.json'));r=json.load(open(H/'RUST-REFERENCE.json'));assert sha(A/'PACKAGE-SHA256.txt')==f['prior_post'];assert sha(B/'source-receipt.json')==f['current_proof_receipt_sha256'];assert sha(B/'public-header-bundle.json.gz')==f['current_source_sha256'];assert sha(A/'RUST-REFERENCE.json')==r['prior_reference_sha256']
 for k,h in r['source_pins'].items():assert sha(R/k)==h
 paths=[R/k for k in r['source_pins']]+[A/'PACKAGE-SHA256.txt',A/'SOURCE-SHA256.txt',A/'STAGED-SHA256.txt',A/'RUST-REFERENCE.json',A/'FIXTURES.json',A/'verify.py',A/'run_reference.py',B/'source-receipt.json',B/'public-header-bundle.json.gz',B/'pow_oracle.py',P/'live-header-fixtures/fixtures/tn10-getblocks.json',H/'FIXTURES.json',H/'RUST-REFERENCE.json',R/'testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz',R/'consensus/core/src/config/params.rs',R/'consensus/core/src/config/bps.rs',R/'consensus/core/src/constants.rs',R/'testing/integration/src/consensus_integration_tests.rs']+[p for p in H.iterdir()if p.suffix in('.py','.blood','.rs')];s=''.join(f'{sha(x)}  {x.relative_to(R)}\n'for x in sorted(set(paths)));p=H/'SOURCE-SHA256.txt';p.write_text(s)if write else None
 if not write:assert p.read_text()==s
 runpy.run_path(str(H/'generate_tests.py'),run_name='new_vectors')['emit'](False)
def main():
 p=argparse.ArgumentParser();p.add_argument('--input',type=Path,required=True);p.add_argument('--anchors',type=Path,required=True);p.add_argument('--blood',type=Path,required=True);p.add_argument('--receipt',type=Path,required=True);p.add_argument('--write-pins',action='store_true');a=p.parse_args();source(a.write_pins);f=json.load(open(H/'FIXTURES.json'));r=json.load(open(H/'RUST-REFERENCE.json'));anchors=json.load(open(P/'archive-utxo-relative-anchor/FIXTURES.json'))
 checks=[]
 with tempfile.TemporaryDirectory(prefix='blood-cold-header-',dir=os.environ.get('TMPDIR'))as d:
  t=Path(d);w=t/'ws';stage(w,a.write_pins);assert sha(a.input/'current.bin')==f['current_wire_sha256'];shutil.copyfile(a.input/'current.bin',w/'current.bin');assert sha(a.anchors/'headers.bin')==f['archive_header_sha256'];shutil.copyfile(a.anchors/'headers.bin',w/'headers.bin');
  for x in anchors['state_witnesses']:
   n=f"anchor-{x['row']}.bin";assert sha(a.anchors/n)==x['wire'];shutil.copyfile(a.anchors/n,w/n)
  cmd=[str(a.blood.resolve(strict=True)),'--db',str(t/'db')]
  def step(args,iso=False):
   pre=['unshare','--user','--map-root-user','--net','--pid','--fork','--kill-child=KILL'] if iso else [];v=subprocess.run(pre+cmd+[args[0],'virtual',*args[1:]],cwd=w,capture_output=True,text=True,timeout=1000);out=(v.stdout+v.stderr).replace(str(t),'<temporary-test-root>');print(out.strip(),flush=True);assert v.returncode==0,(args,out);checks.append(dict(command=[args[0],'virtual',*args[1:]],rc=v.returncode,output=out.strip(),private_net_pid=iso));return out
  step(['check']);assert '0 lint findings' in step(['lint'])
  probe=w/'probe';probe.mkdir();m=w/'workspace.blood';old=m.read_text();m.write_text(old.replace('"virtual"','"virtual","probe"'));(probe/'package.blood').write_text('Package{name:"external_cold_header_probe",src:".",caps:[.Fs],deps:[Dep{name:"kaspa_archive_virtual_parent_selection",caps:[.Fs]}]}\n')
  for name,body,expected in [('read_cache','pub fn fake(p:kaspa.archive_virtual_selection.PostContext)->u64{p.cache.frames.len()}','sealed_field_read'),('replace_cache','pub fn fake(mut p:kaspa.archive_virtual_selection.PostContext){p.headers=[]}','sealed_field_write')]:
   (probe/'probe.blood').write_text('namespace external.probe\n'+body+'\n');v=subprocess.run(cmd+['check','probe'],cwd=w,capture_output=True,text=True,timeout=180);out=(v.stdout+v.stderr).replace(str(t),'<temporary-test-root>');assert v.returncode!=0 and expected in out,(name,out);checks.append(dict(command=['external_privacy',name],rc=v.returncode,output=out.strip()));print('privacy denial',name,flush=True)
  m.write_text(old);shutil.rmtree(probe);step(['test','--engine','vm','-k','pure','--timeout','180']);step(['test','--engine','native','--release','--show-output','--timeout','900'],True)
  v=dict(scope='Read-only Blood header task admission decisions: actual original six skip-PoW archival siblings and explicit model status/queue/payload/mutation controls; compare exact compiled original cold header processor. Actual 251 captured TN10 fixed PoW all pass target, missing authenticated parent statuses. No actual admitted status, no public peers or state writes.',fixture_sha256=sha(H/'FIXTURES.json'),source_sha256=sha(H/'SOURCE-SHA256.txt'),stage_sha256=sha(H/'STAGED-SHA256.txt'),rust_reference_sha256=sha(H/'RUST-REFERENCE.json'),original_output_sha256=r['out_sha256'],current_pow_transcript_sha256=f['current_pow_transcript_sha256'],archive_cases=28,archival_canonical_siblings=6,strict_pow_refusals_siblings=6,actual_current_headers=251,current_direct_refs=393,current_direct_refs_with_captured_bytes=385,current_rows_all_parent_bytes_captured=247,current_missing_status_refs=393,current_admission=False,actual_status_write=False,body_bytes_verified=False,persisted_status_authenticated=False,private_network_pid=True,privacy_denials=2,checks=checks)
  a.receipt.write_text(json.dumps(v,indent=2,sort_keys=True)+'\n')
if __name__=='__main__':main()
