from pathlib import Path
import hashlib,json,os,runpy,subprocess,argparse,shutil,tempfile,sys
H=Path(__file__).resolve().parent;P=H.parent;R=P.parent;sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();sys.dont_write_bytecode=True
PREV=['archive-pruning-finality-authority','utxo-state','utxo-commitment'];CORE=['anchor.blood','pins.blood','package.blood','vectors_tests.blood','tests.blood']
def stage(w,write):
 w.mkdir();members=[]
 for n in PREV:
  q=w/n;q.mkdir();members.append(n)
  for p in sorted((P/n).glob('*.blood')):
   if 'test'not in p.name and p.name!='fixtures.blood':shutil.copyfile(p,q/p.name)
 q=w/'relative';q.mkdir();members.append('relative')
 for n in CORE:shutil.copyfile(H/n,q/n)
 (w/'workspace.blood').write_text('Workspace {members:'+json.dumps(members)+',toolchain:"0.0.22"}\n')
 s=''.join(f'{sha(p)}  {p.relative_to(w)}\n'for p in sorted(w.rglob('*'))if p.is_file());p=H/'STAGED-SHA256.txt'
 if write:p.write_text(s)
 else:assert p.read_text()==s
 print('stage',len(s.splitlines()),flush=True)
def source(write):
 r=json.load(open(H/'RUST-REFERENCE.json'));f=json.load(open(H/'FIXTURES.json'));files=[R/p for p in r['original_source_pins']]+[R/'testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz',P/'historical-transaction-replay-later/generate_vectors.py',P/'archive-continuous-pruning-advance/source-receipt.json',P/'archive-retention-dependency-schedule/PACKAGE-SHA256.txt',P/'contextual-rust-reference-differential/stage_reference.py'];files += [p for n in PREV for p in (P/n).glob('*.blood')if 'test'not in p.name and p.name!='fixtures.blood'];files += [p for p in H.iterdir()if p.suffix in ('.blood','.py','.rs')]+[H/'FIXTURES.json',H/'RUST-REFERENCE.json'];s=''.join(f'{sha(p)}  {p.relative_to(R)}\n'for p in sorted(set(files)));q=H/'SOURCE-SHA256.txt'
 if write:q.write_text(s)
 else:assert q.read_text()==s
 for p,h in r['original_source_pins'].items():assert sha(R/p)==h
 print('sources',len(s.splitlines()),flush=True)
def main():
 a=argparse.ArgumentParser();a.add_argument('--blood',type=Path,required=True);a.add_argument('--input',type=Path,required=True);a.add_argument('--receipt',type=Path,required=True);a.add_argument('--write-pins',action='store_true');z=a.parse_args();source(z.write_pins);runpy.run_path(str(H/'generate_blood.py'),run_name='prior_vectors')['emit'](False);f=json.load(open(H/'FIXTURES.json'));r=json.load(open(H/'RUST-REFERENCE.json'));assert sha(z.input/'headers.bin')==f['header_sha256']
 with tempfile.TemporaryDirectory(prefix='blood-archive-relative-',dir=os.environ.get('TMPDIR'))as p:
  t=Path(p);w=t/'ws';stage(w,z.write_pins);shutil.copyfile(z.input/'headers.bin',w/'headers.bin');
  for x in f['state_witnesses']:
   n=f"anchor-{x['row']}.bin";assert sha(z.input/n)==x['wire'];shutil.copyfile(z.input/n,w/n)
  cmd=[str(z.blood.resolve(strict=True)),'--db',str(t/'db')];checks=[]
  def step(args,iso=False):
   pre=['unshare','--user','--map-root-user','--net','--pid','--fork','--kill-child=KILL']if iso else [];rr=subprocess.run(pre+cmd+args,cwd=w,capture_output=True,text=True,timeout=900);out=(rr.stdout+rr.stderr).replace(str(w),'<fixture-workspace>').replace(str(t),'<temporary-test-root>');print(out.strip(),flush=True);assert rr.returncode==0,(args,out);checks.append(dict(command=args,rc=rr.returncode,output=out.strip(),private_net_pid=iso))
  step(['check','relative']);step(['lint','relative']);rogue=w/'probe';rogue.mkdir();manifest=w/'workspace.blood';text=manifest.read_text();manifest.write_text(text.replace('"relative"','"relative","probe"'));(rogue/'package.blood').write_text('Package{name:"external_archive_relative_probe",src:".",caps:[.Fs],deps:[Dep{name:"kaspa_archive_utxo_relative_anchor",caps:[.Fs]}]}\n')
  for name,body,witness in [('anchor_records','pub fn replace(mut a:kaspa.archive_relative_anchor.Anchor){a.records=[]}','sealed_field_write'),('edge_parent','pub fn parent(a:kaspa.archive_relative_anchor.Edge)->kaspa.archive_relative_anchor.Receipt{a.parent.clone()}','sealed_field_read'),('resolved_endpoint','pub fn replace(mut a:kaspa.archive_relative_anchor.Resolved){a.endpoint=a.endpoint.clone()}','sealed_field_')]:
   (rogue/'probe.blood').write_text('namespace external.probe\n'+body+'\n');rr=subprocess.run(cmd+['check','probe'],cwd=w,capture_output=True,text=True,timeout=180);out=(rr.stdout+rr.stderr).replace(str(w),'<fixture-workspace>').replace(str(t),'<temporary-test-root>');assert rr.returncode!=0 and witness in out,(name,out);checks.append(dict(command=['external_privacy',name],rc=rr.returncode,expected_denial=witness,output=out.strip()));print('privacy',name,flush=True)
  manifest.write_text(text);shutil.rmtree(rogue);step(['test','relative','--engine','vm','-k','pure','--timeout','180']);step(['test','relative','--engine','native','--release','--show-output','--timeout','600'],True)
  out=dict(scope='Authentic original Custom450 root-bound archival snapshots and exact selected relative diff scheduling only. No actual runtime status, live/current acceptance or state writes.',source_sha256=sha(H/'SOURCE-SHA256.txt'),stage_sha256=sha(H/'STAGED-SHA256.txt'),fixture_sha256=sha(H/'FIXTURES.json'),rust_reference_sha256=sha(H/'RUST-REFERENCE.json'),reference_output_sha256=r['output_sha256'],anchors=f['state_witnesses'],edges=f['edges'],cases=f['cases'],checks=checks,root_bound_archive_only=True,actual_runtime_status=False,current_admission=False,physical_write=False,private_network_pid=True,privacy_denials=3)
  z.receipt.write_text(json.dumps(out,indent=2,sort_keys=True)+'\n')
if __name__=='__main__':main()
