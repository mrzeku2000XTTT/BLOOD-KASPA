from pathlib import Path
import hashlib,json,os,runpy,subprocess,argparse,shutil,tempfile,sys
H=Path(__file__).resolve().parent;P=H.parent;R=P.parent;A=P/'archive-virtual-parent-selection';D=P/'archive-contextual-depth-pruning';G=P/'ghostdag-rust-reference-differential';RED=P/'ghostdag-red-virtual-filter';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();sys.dont_write_bytecode=True
def stage_archive(w):
 runpy.run_path(str(A/'verify.py'),run_name='prior_virtual_stage')['stage'](w,False);q=w/'virtual'
 # Newly additive owner-package source, with prior immutable implementation.
 for n in ('archive.blood','archive_vectors.blood','archive_tests.blood'):shutil.copyfile(H/n,q/n)
 for n in ('tests.blood',): (q/n).unlink() # avoid repeating prior tests here
 return 'virtual'
def stage_generic(w):
 w.mkdir();runpy.run_path(str(D/'stage.py'),run_name='prior_depth_stage')['stage'](w,native=False);q=w/'adapter';
 for n in ('controls.blood','native.blood','expected.blood'):(q/n).unlink()
 shutil.copyfile(RED/'filter.blood',q/'filter.blood');shutil.copyfile(G/'bounded_virtual.blood',q/'bounded_virtual.blood');s=(RED/'controls.blood').read_text();(q/'test_keys.blood').write_text(s[:s.index('test "complete graph and missing relation refusals"')]);shutil.copyfile(H/'generic.blood',q/'generic.blood');shutil.copyfile(H/'generic_tests.blood',q/'generic_tests.blood');return 'adapter'
def source(write):
 f=json.load(open(H/'FIXTURES.json'));r=json.load(open(H/'RUST-REFERENCE.json'));assert sha(A/'PACKAGE-SHA256.txt')==f['prior_package'];runpy.run_path(str(A/'verify.py'),run_name='prior_virtual_sources')['source'](False);files=[R/k for k in r['source_pins']]+[A/'PACKAGE-SHA256.txt',A/'SOURCE-SHA256.txt',A/'STAGED-SHA256.txt',A/'reference_tail.rs',A/'verify.py',A/'fixture.py',A/'RUST-REFERENCE.json',G/'reference.rs',G/'stage_reference.py',G/'bounded_virtual.blood',RED/'source-receipt.json',RED/'filter.blood',RED/'controls.blood',D/'stage.py',D/'depth.blood',H/'FIXTURES.json',H/'RUST-REFERENCE.json']+[R/'testing/integration/testdata/dags'/m['name']for m in f['models']if m['kind'].startswith('original')]+[x for x in H.iterdir()if x.suffix in ('.py','.blood','.rs')];s=''.join(f'{sha(x)}  {x.relative_to(R)}\n'for x in sorted(set(files)));p=H/'SOURCE-SHA256.txt';p.write_text(s)if write else None
 if not write:assert p.read_text()==s
 for k,v in r['source_pins'].items():assert sha(R/k)==v
 print('source pins',len(s.splitlines()),flush=True)
def main():
 p=argparse.ArgumentParser();p.add_argument('--blood',type=Path,required=True);p.add_argument('--input',type=Path,required=True);p.add_argument('--receipt',type=Path,required=True);p.add_argument('--write-pins',action='store_true');z=p.parse_args();source(z.write_pins);runpy.run_path(str(H/'generate_blood.py'),run_name='guard_vectors')['emit'](False);f=json.load(open(H/'FIXTURES.json'));r=json.load(open(H/'RUST-REFERENCE.json'));a=json.load(open(P/'archive-utxo-relative-anchor/FIXTURES.json'));assert sha(z.input/'headers.bin')==f['prior']['header_sha256'];checks=[]
 with tempfile.TemporaryDirectory(prefix='blood-virtual-candidate-guard-',dir=os.environ.get('TMPDIR'))as p:
  t=Path(p);ws=t/'archive';g=t/'generic';at=stage_archive(ws);gt=stage_generic(g);text=''.join(f'{sha(x)}  {x.relative_to(t)}\n'for w in [ws,g]for x in sorted(w.rglob('*'))if x.is_file());q=H/'STAGED-SHA256.txt';q.write_text(text)if z.write_pins else None
  if not z.write_pins:assert q.read_text()==text
  shutil.copyfile(z.input/'headers.bin',ws/'headers.bin');
  for x in a['state_witnesses']:
   n=f"anchor-{x['row']}.bin";assert sha(z.input/n)==x['wire'];shutil.copyfile(z.input/n,ws/n)
  def step(w,target,args,iso=False):
   cmd=[str(z.blood.resolve(strict=True)),'--db',str(t/('db-'+w.name))];pre=['unshare','--user','--map-root-user','--net','--pid','--fork','--kill-child=KILL']if iso else [];rr=subprocess.run(pre+cmd+[args[0],target,*args[1:]],cwd=w,capture_output=True,text=True,timeout=900);out=(rr.stdout+rr.stderr).replace(str(t),'<temporary-test-root>');print(w.name,out.strip(),flush=True);assert rr.returncode==0,(args,out);checks.append(dict(workspace=w.name,command=[args[0],target,*args[1:]],rc=rr.returncode,output=out.strip(),private_net_pid=iso))
  step(ws,at,['check']);step(ws,at,['lint']);step(g,gt,['check']);step(g,gt,['lint']);probe=ws/'probe';probe.mkdir();manifest=ws/'workspace.blood';old=manifest.read_text();manifest.write_text(old.replace('"virtual"','"virtual","probe"'));(probe/'package.blood').write_text('Package{name:"external_virtual_guard_probe",src:".",caps:[.Fs],deps:[Dep{name:"kaspa_archive_virtual_parent_selection",caps:[.Fs]}]}\n');(probe/'probe.blood').write_text('namespace external.forgery\npub fn fake(r:kaspa.archive_virtual_selection.ModelReview)->kaspa.archive_virtual_selection.Election{kaspa.archive_virtual_selection.Election{report:r,selected:r}}\n');cmd=[str(z.blood.resolve(strict=True)),'--db',str(t/'db-archive'),'check','probe'];rr=subprocess.run(cmd,cwd=ws,capture_output=True,text=True,timeout=180);out=(rr.stdout+rr.stderr).replace(str(t),'<temporary-test-root>');assert rr.returncode!=0 and 'priv struct literal' in out,out;checks.append(dict(command=['external_model_to_election_denied'],rc=rr.returncode,output=out.strip()));manifest.write_text(old);shutil.rmtree(probe)
  step(ws,at,['test','--engine','vm','-k','pure','--timeout','180']);step(g,gt,['test','--engine','vm','--timeout','180']);step(ws,at,['test','--engine','native','--release','--show-output','--timeout','600'],True);step(g,gt,['test','--engine','native','--release','--show-output','--timeout','600'],True)
  out=dict(scope='Explicit hypothetical known-disqualified/finality controls on exact original source anchors, original small topology reduced depth and synthetic budget model. Four partial original post-PoW geometry checks only (not PMT/indirect/PoW/body/current).',source_sha256=sha(H/'SOURCE-SHA256.txt'),stage_sha256=sha(H/'STAGED-SHA256.txt'),fixture_sha256=sha(H/'FIXTURES.json'),rust_reference_sha256=sha(H/'RUST-REFERENCE.json'),reference_output_sha256=r['result_sha256'],archive_cases=r['archive_cases'],models=r['models'],checks=checks,actual_status=False,current_admission=False,state_write=False,virtual_commit=False,privacy_denials=1)
  z.receipt.write_text(json.dumps(out,indent=2,sort_keys=True)+'\n')
if __name__=='__main__':main()
