from pathlib import Path
import argparse,hashlib,json,os,runpy,shutil,subprocess,tempfile,sys
H=Path(__file__).resolve().parent;P=H.parent;R=P.parent;C=P/'archive-cold-header-admission';F=P/'archive-continuous-pruning-full';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();sys.dont_write_bytecode=True
def source(write):
 prior=runpy.run_path(str(C/'verify.py'),run_name='prior_cold_source');prior['source'](False);f=json.load(open(H/'FIXTURES.json'));ref=json.load(open(H/'RUST-REFERENCE.json'));s=runpy.run_path(str(H/'stage.py'),run_name='new_stage')
 for k,h in ref['source_pins'].items():assert sha(R/k)==h
 rec=json.load(open(F/'checkpoints/manifest.json'))['files']['source-receipt.json'];assert rec['sha256']==f['source_receipt_sha256']
 paths=[R/k for k in ref['source_pins']]+[P/k for k in s['COPIES']]+[C/'PACKAGE-SHA256.txt',C/'SOURCE-SHA256.txt',C/'STAGED-SHA256.txt',C/'FIXTURES.json',C/'RUST-REFERENCE.json',C/'verify.py',P/'archive-utxo-relative-anchor/FIXTURES.json',F/'checkpoints/manifest.json',*[F/'checkpoints'/x['file']for x in rec['chunks']],P/'historical-transaction-replay-later/generate_vectors.py',P/'block-body-validation/generate.py',P/'cli-replay/replay_go_bodies.py',P/'archive-continuous-pruning-advance/source-receipt.json',R/'testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz',R/'consensus/core/src/config/params.rs',H/'FIXTURES.json',H/'RUST-REFERENCE.json']+[x for x in H.iterdir()if x.suffix in('.py','.blood','.rs')]
 text=''.join(f'{sha(x)}  {x.relative_to(R)}\n'for x in sorted(set(paths)));p=H/'SOURCE-SHA256.txt'
 if write:p.write_text(text)
 else:assert p.read_text()==text
 runpy.run_path(str(H/'generate_tests.py'),run_name='new_vectors')['emit'](False)
def main():
 p=argparse.ArgumentParser();p.add_argument('--input',type=Path,required=True);p.add_argument('--anchors',type=Path,required=True);p.add_argument('--current',type=Path,required=True);p.add_argument('--blood',type=Path,required=True);p.add_argument('--receipt',type=Path,required=True);p.add_argument('--write-pins',action='store_true');a=p.parse_args();source(a.write_pins)
 f=json.load(open(H/'FIXTURES.json'));ref=json.load(open(H/'RUST-REFERENCE.json'));c=json.load(open(C/'FIXTURES.json'));old=json.load(open(P/'archive-utxo-relative-anchor/FIXTURES.json'));checks=[]
 with tempfile.TemporaryDirectory(prefix='blood-cold-body-',dir=os.environ.get('TMPDIR'))as d:
  t=Path(d);w=t/'ws';runpy.run_path(str(H/'stage.py'),run_name='new_stage')['stage'](w,a.write_pins)
  for n,loc,pin in [('headers.bin',a.anchors,old['header_sha256']),('bodies.bin',a.input,f['body_wire_sha256']),('current.bin',a.current,c['current_wire_sha256'])]:
   assert sha(loc/n)==pin;shutil.copyfile(loc/n,w/n)
  for x in old['state_witnesses']:
   n=f"anchor-{x['row']}.bin";assert sha(a.anchors/n)==x['wire'];shutil.copyfile(a.anchors/n,w/n)
  cmd=[str(a.blood.resolve(strict=True)),'--db',str(t/'db')]
  def step(args,iso=False):
   pre=['unshare','--user','--map-root-user','--net','--pid','--fork','--kill-child=KILL']if iso else [];r=subprocess.run(pre+cmd+[args[0],'virtual',*args[1:]],cwd=w,capture_output=True,text=True,timeout=1000);out=(r.stdout+r.stderr).replace(str(t),'<temporary-test-root>');print(out.strip(),flush=True);assert r.returncode==0,(args,out);checks.append(dict(command=[args[0],'virtual',*args[1:]],rc=r.returncode,output=out.strip(),private_net_pid=iso));return out
  step(['check']);assert '0 lint findings' in step(['lint'])
  q=w/'probe';q.mkdir();m=w/'workspace.blood';before=m.read_text();m.write_text(before.replace('"virtual"','"virtual","probe"'));(q/'package.blood').write_text('Package{name:"external_cold_body_probe",src:".",caps:[.Fs],deps:[Dep{name:"kaspa_archive_virtual_parent_selection",caps:[.Fs]}]}\n')
  for n,body,expected in [('write_processed','pub fn fake(mut a:kaspa.archive_virtual_selection.Processed,b:kaspa.archive_virtual_selection.Predecessor){a.predecessor=b.clone()}','sealed_field_write'),('read_status','pub fn fake(p:kaspa.archive_virtual_selection.Predecessor)->u64{p.row}','sealed_field_read'),('forge_queue','pub fn fake(mut q:kaspa.archive_virtual_selection.BodyQueue){q.rows=[]}','sealed_field_write')]:
   (q/'probe.blood').write_text('namespace external.probe\n'+body+'\n');r=subprocess.run(cmd+['check','probe'],cwd=w,capture_output=True,text=True,timeout=180);out=(r.stdout+r.stderr).replace(str(t),'<temporary-test-root>');assert r.returncode!=0 and expected in out,(n,out);checks.append(dict(command=['external_privacy',n],rc=r.returncode,output=out.strip()));print('privacy denial',n,flush=True)
  m.write_text(before);shutil.rmtree(q);step(['test','--engine','vm','-k','pure','--timeout','180']);step(['test','--engine','native','--release','--show-output','--timeout','900'],True)
  r=dict(scope='Actual original archival six cold header/body/narrow accepted state transitions using explicit skip-PoW lab context and derived actual sealed parent body/state evidence; exact original body ordering differential. All251 actual TN10 headers blocked before body due missing authenticated statuses. No live or physical writes.',source_sha256=sha(H/'SOURCE-SHA256.txt'),stage_sha256=sha(H/'STAGED-SHA256.txt'),fixture_sha256=sha(H/'FIXTURES.json'),reference_sha256=sha(H/'RUST-REFERENCE.json'),original_output_sha256=ref['output_sha256'],prior_full_source_receipt=f['source_receipt_sha256'],body_source_rows=660,predecessor_root_base_count=3,predecessor_transitions=7,incoming_narrow_transitions=6,native_narrow_transitions=13,body_controls=14,current_headers_blocked=251,current_parent_status_missing_refs=393,physical_status_authenticated=False,current_admission=False,actual_status_write=False,actual_state_write=False,private_net_pid=True,privacy_denials=3,checks=checks)
  a.receipt.write_text(json.dumps(r,indent=2,sort_keys=True)+'\n')
if __name__=='__main__':main()
