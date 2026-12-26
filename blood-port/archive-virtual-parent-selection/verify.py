from pathlib import Path
import hashlib,json,os,runpy,subprocess,argparse,shutil,tempfile,sys
H=Path(__file__).resolve().parent;P=H.parent;R=P.parent;sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();sys.dont_write_bytecode=True;A=P/'archive-utxo-relative-anchor';G=P/'ghostdag-rust-reference-differential';COLOR=P/'scalable-pruning-proof-context/coloring.blood'
def stage(w,write=False):
 runpy.run_path(str(A/'verify.py'),run_name='prior_anchor_stage')['stage'](w,False);m=w/'workspace.blood';members=json.loads(m.read_text().split('members:',1)[1].split(',toolchain:',1)[0]);q=w/'color';q.mkdir();assert sha(COLOR)=='935754914b47713b25c3bcc37b37d3bb7cab563e50a2e59db4b161d8bc2304b8';shutil.copyfile(COLOR,q/'coloring.blood');shutil.copyfile(H/'coloring-package.blood.entry',q/'package.blood');members.append('color');q=w/'virtual';q.mkdir();members.append('virtual')
 for n in ('selection.blood','package.blood','vectors.blood','tests.blood'):shutil.copyfile(H/n,q/n)
 m.write_text('Workspace {members:'+json.dumps(members)+',toolchain:"0.0.22"}\n');text=''.join(f'{sha(p)}  {p.relative_to(w)}\n'for p in sorted(w.rglob('*'))if p.is_file());q=H/'STAGED-SHA256.txt';q.write_text(text)if write else None
 if not write:assert q.read_text()==text
 print('staged files',len(text.splitlines()),flush=True)
def source(write):
 r=json.load(open(H/'RUST-REFERENCE.json'));f=json.load(open(H/'FIXTURES.json'));assert sha(A/'PACKAGE-SHA256.txt')==f['prior_anchor_package'];runpy.run_path(str(A/'verify.py'),run_name='prior_anchor_sources')['source'](False);assert sha(G/'reference.rs')==r['prior_reference']and sha(G/'stage_reference.py')==r['prior_stage'];files=[R/k for k in r['source_pins']]+[R/'testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz',A/'PACKAGE-SHA256.txt',A/'SOURCE-SHA256.txt',A/'STAGED-SHA256.txt',A/'FIXTURES.json',A/'VERIFICATION.json',A/'verify.py',G/'reference.rs',G/'stage_reference.py',COLOR,H/'coloring-package.blood.entry',H/'FIXTURES.json',H/'RUST-REFERENCE.json']+[x for x in H.iterdir()if x.suffix in ('.blood','.py','.rs')];text=''.join(f'{sha(p)}  {p.relative_to(R)}\n'for p in sorted(set(files)));p=H/'SOURCE-SHA256.txt';p.write_text(text)if write else None
 if not write:assert p.read_text()==text
 for k,v in r['source_pins'].items():assert sha(R/k)==v
 print('source pins',len(text.splitlines()),flush=True)
def main():
 a=argparse.ArgumentParser();a.add_argument('--blood',type=Path,required=True);a.add_argument('--input',type=Path,required=True);a.add_argument('--receipt',type=Path,required=True);a.add_argument('--write-pins',action='store_true');z=a.parse_args();source(z.write_pins);runpy.run_path(str(H/'generate_blood.py'),run_name='prior_vectors')['emit'](False);f=json.load(open(H/'FIXTURES.json'));r=json.load(open(H/'RUST-REFERENCE.json'));assert sha(z.input/'headers.bin')==f['header_sha256'];prior=json.load(open(A/'FIXTURES.json'))
 with tempfile.TemporaryDirectory(prefix='blood-archive-virtual-parents-',dir=os.environ.get('TMPDIR'))as p:
  t=Path(p);w=t/'ws';stage(w,z.write_pins);shutil.copyfile(z.input/'headers.bin',w/'headers.bin');
  for x in prior['state_witnesses']:
   n=f"anchor-{x['row']}.bin";assert sha(z.input/n)==x['wire'];shutil.copyfile(z.input/n,w/n)
  cmd=[str(z.blood.resolve(strict=True)),'--db',str(t/'db')];checks=[]
  def step(args,iso=False):
   pre=['unshare','--user','--map-root-user','--net','--pid','--fork','--kill-child=KILL']if iso else [];rr=subprocess.run(pre+cmd+args,cwd=w,capture_output=True,text=True,timeout=900);out=(rr.stdout+rr.stderr).replace(str(w),'<fixture-workspace>').replace(str(t),'<temporary-test-root>');print(out.strip(),flush=True);assert rr.returncode==0,(args,out);checks.append(dict(command=args,rc=rr.returncode,output=out.strip(),private_net_pid=iso))
  step(['check','virtual']);step(['lint','virtual']);q=w/'probe';q.mkdir();manifest=w/'workspace.blood';text=manifest.read_text();manifest.write_text(text.replace('"virtual"','"virtual","probe"'));(q/'package.blood').write_text('Package{name:"external_archive_virtual_probe",src:".",caps:[.Fs],deps:[Dep{name:"kaspa_archive_virtual_parent_selection",caps:[.Fs]}]}\n')
  for name,body,witness in [('mutate_election','pub fn replace(mut a:kaspa.archive_virtual_selection.Election){a.report.current_admission=true}','sealed_field_'),('mutate_context','pub fn replace(mut a:kaspa.archive_virtual_selection.Context){a.md=[]}','sealed_field_write')]:
   (q/'probe.blood').write_text('namespace external.probe\n'+body+'\n');rr=subprocess.run(cmd+['check','probe'],cwd=w,capture_output=True,text=True,timeout=180);out=(rr.stdout+rr.stderr).replace(str(w),'<fixture-workspace>').replace(str(t),'<temporary-test-root>');assert rr.returncode!=0 and witness in out,(name,out);checks.append(dict(command=['external_privacy',name],rc=rr.returncode,expected_denial=witness,output=out.strip()));print('privacy',name,flush=True)
  manifest.write_text(text);shutil.rmtree(q);step(['test','virtual','--engine','vm','-k','pure','--timeout','180']);step(['test','virtual','--engine','native','--release','--show-output','--timeout','600'],True)
  out=dict(scope='Original full public source modeled complete header/body-tip selection; true archive root-anchor state resolution, no runtime status, actual virtual commit, current authority, or writes.',source_sha256=sha(H/'SOURCE-SHA256.txt'),stage_sha256=sha(H/'STAGED-SHA256.txt'),fixture_sha256=sha(H/'FIXTURES.json'),rust_reference_sha256=sha(H/'RUST-REFERENCE.json'),reference_output_sha256=r['reference_output_sha256'],cases=r['cases'],checks=checks,canonical_equivalents=f['canonical_equivalents'],actual_runtime_status=False,actual_virtual_utxo_commit=False,current_admission=False,physical_write=False,private_network_pid=True,privacy_denials=2)
  z.receipt.write_text(json.dumps(out,indent=2,sort_keys=True)+'\n')
if __name__=='__main__':main()
