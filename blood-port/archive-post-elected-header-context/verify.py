from pathlib import Path
import argparse,hashlib,json,os,runpy,subprocess,shutil,tempfile,sys
H=Path(__file__).resolve().parent;P=H.parent;R=P.parent;A=P/'archive-virtual-parent-selection';G=P/'archive-virtual-candidate-guard';C=P/'contextual-rust-reference-differential';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();sys.dont_write_bytecode=True
COPIES={'pow-validation/pow.blood':'post_pow_fixed.blood','pow-validation/target.blood':'post_target.blood','archive-continuous-pruning-advance/windows.blood':'post_windows.blood','archive-continuous-pruning-advance/coloring.blood':'post_coloring.blood'}
def stage(w,write):
 runpy.run_path(str(G/'verify.py'),run_name='prior_candidate_guard_stage')['stage_archive'](w);q=w/'virtual';(q/'archive_tests.blood').unlink();(q/'archive_vectors.blood').unlink()
 for n in ('post_elected.blood','vectors.blood','tests.blood'):shutil.copyfile(H/n,q/('post_'+n if n in ('vectors.blood','tests.blood')else n))
 for n,d in COPIES.items():shutil.copyfile(P/n,q/d)
 text=''.join(f'{sha(x)}  {x.relative_to(w)}\n'for x in sorted(w.rglob('*'))if x.is_file());q=H/'STAGED-SHA256.txt';q.write_text(text)if write else None
 if not write:assert q.read_text()==text
 print('staged',len(text.splitlines()),flush=True)
def source(write):
 f=json.load(open(H/'FIXTURES.json'));r=json.load(open(H/'RUST-REFERENCE.json'));assert sha(G/'PACKAGE-SHA256.txt')==f['prior_guard']and sha(A/'PACKAGE-SHA256.txt')==f['prior_virtual'];runpy.run_path(str(G/'verify.py'),run_name='prior_guard_source')['source'](False);files=[R/x for x in r['source_pins']]+[R/'testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz',A/'PACKAGE-SHA256.txt',A/'RUST-REFERENCE.json',A/'fixture.py',G/'PACKAGE-SHA256.txt',G/'SOURCE-SHA256.txt',G/'STAGED-SHA256.txt',G/'verify.py',C/'reference.rs',C/'stage_reference.py',P/'pow-validation/generate.py',P/'genesis-prefix-seq-replay/generate.py',H/'FIXTURES.json',H/'RUST-REFERENCE.json']+[P/x for x in COPIES]+[x for x in H.iterdir()if x.suffix in ('.blood','.py','.rs')];s=''.join(f'{sha(x)}  {x.relative_to(R)}\n'for x in sorted(set(files)));q=H/'SOURCE-SHA256.txt';q.write_text(s)if write else None
 if not write:assert q.read_text()==s
 for k,v in r['source_pins'].items():assert sha(R/k)==v
 print('source pins',len(s.splitlines()),flush=True)
def main():
 p=argparse.ArgumentParser();p.add_argument('--blood',type=Path,required=True);p.add_argument('--input',type=Path,required=True);p.add_argument('--receipt',type=Path,required=True);p.add_argument('--write-pins',action='store_true');z=p.parse_args();source(z.write_pins);runpy.run_path(str(H/'generate_blood.py'),run_name='expected')['emit'](False);f=json.load(open(H/'FIXTURES.json'));r=json.load(open(H/'RUST-REFERENCE.json'));a=json.load(open(P/'archive-utxo-relative-anchor/FIXTURES.json'));assert sha(z.input/'headers.bin')==f['header_pin'];checks=[]
 with tempfile.TemporaryDirectory(prefix='blood-post-elected-',dir=os.environ.get('TMPDIR'))as p:
  t=Path(p);w=t/'ws';stage(w,z.write_pins);shutil.copyfile(z.input/'headers.bin',w/'headers.bin');
  for x in a['state_witnesses']:
   n=f"anchor-{x['row']}.bin";assert sha(z.input/n)==x['wire'];shutil.copyfile(z.input/n,w/n)
  cmd=[str(z.blood.resolve(strict=True)),'--db',str(t/'db')]
  def step(args,iso=False):
   pre=['unshare','--user','--map-root-user','--net','--pid','--fork','--kill-child=KILL']if iso else [];rr=subprocess.run(pre+cmd+[args[0],'virtual',*args[1:]],cwd=w,capture_output=True,text=True,timeout=900);out=(rr.stdout+rr.stderr).replace(str(t),'<temporary-test-root>');print(out.strip(),flush=True);assert rr.returncode==0,(args,out);checks.append(dict(command=[args[0],'virtual',*args[1:]],rc=rr.returncode,output=out.strip(),private_net_pid=iso))
  step(['check']);step(['lint']);probe=w/'probe';probe.mkdir();m=w/'workspace.blood';old=m.read_text();m.write_text(old.replace('"virtual"','"virtual","probe"'));(probe/'package.blood').write_text('Package{name:"external_post_context_probe",src:".",caps:[.Fs],deps:[Dep{name:"kaspa_archive_virtual_parent_selection",caps:[.Fs]}]}\n')
  for name,body,expected in [('replace_levels','pub fn fake(mut p:kaspa.archive_virtual_selection.PostContext){p.levels=[]}','sealed_field_write'),('read_levels','pub fn fake(p:kaspa.archive_virtual_selection.PostContext)->u64{p.levels.len()}','sealed_field_read')]:
   (probe/'probe.blood').write_text('namespace external.probe\n'+body+'\n');rr=subprocess.run(cmd+['check','probe'],cwd=w,capture_output=True,text=True,timeout=180);out=(rr.stdout+rr.stderr).replace(str(t),'<temporary-test-root>');assert rr.returncode!=0 and expected in out,(name,out);checks.append(dict(command=['external_privacy',name],rc=rr.returncode,output=out.strip()));print('privacy denial',name,flush=True)
  m.write_text(old);shutil.rmtree(probe);step(['test','--engine','vm','-k','pure','--timeout','180']);step(['test','--engine','native','--release','--show-output','--timeout','600'],True)
  b=dict(scope='Exact original complete post-PoW method applied to six actual archival elected siblings and ten explicit diagnostic mutations/point-order controls. Actual fixed header hash proof values (archive skip-PoW), complete source history only, no runtime/current status or cache writes.',source_sha256=sha(H/'SOURCE-SHA256.txt'),stage_sha256=sha(H/'STAGED-SHA256.txt'),fixture_sha256=sha(H/'FIXTURES.json'),rust_reference_sha256=sha(H/'RUST-REFERENCE.json'),original_output_sha256=r['out_sha256'],ordered_parent_sha256=r['levels_sha256'],fixed_proof_sha256=f['proof_wire_sha256'],cases=r['cases'],checks=checks,actual_status=False,actual_window_cache_write=False,current_admission=False,physical_write=False,private_network_pid=True,privacy_denials=2);z.receipt.write_text(json.dumps(b,indent=2,sort_keys=True)+'\n')
if __name__=='__main__':main()
