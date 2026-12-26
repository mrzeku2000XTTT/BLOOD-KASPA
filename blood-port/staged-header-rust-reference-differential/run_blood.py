"""Strict fresh native differential against compiled original source results.
Staged test-only extension; prior production source never altered."""
from pathlib import Path
import argparse,hashlib,json,os,runpy,subprocess,sys,tempfile,shutil
H=Path(__file__).resolve().parent;P=H.parent;R=P.parent;sys.dont_write_bytecode=True
B=P/'archive-staged-header-commit-diagnostic';A=P/'archive-official-order-ibd-preparation';C=P/'contextual-rust-reference-differential';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def sources(write=False):
 for l in (B/'PACKAGE-SHA256.txt').read_text().splitlines():h,n=l.split('  ');assert sha(B/n)==h,n
 assert sha(B/'VERIFICATION.json')=='7dd4c5eba618e0d4d70f5e73dcfeed4c6ec743dd47b71cbfb2174381864e9739'
 r=json.load(open(H/'RUST-REFERENCE.json'))
 for p,h in r['original_pins'].items():assert sha(R/p)==h,p
 runpy.run_path(str(B/'stage.py'),run_name='previous_sources')['sources'](False)
 files=[B/'PACKAGE-SHA256.txt',B/'SOURCE-SHA256.txt',B/'STAGED-SHA256.txt',B/'FIXTURES.json',B/'VERIFICATION.json',B/'stage.py',B/'ledger.blood',B/'tests.blood',A/'FIXTURES.json',A/'PACKAGE-SHA256.txt',C/'reference.rs',C/'stage_reference.py',P/'archive-trusted-witness-loopback/FIXTURES.json']+[R/p for p in r['original_pins']]+[R/'testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz']
 files += [x for x in H.glob('*')if x.is_file()and x.suffix in ('.rs','.py','.blood')]+[H/'RUST-REFERENCE.json']
 text=''.join(f'{sha(x)}  {x.relative_to(R)}\n'for x in sorted(set(files)));q=H/'SOURCE-SHA256.txt'
 if write:q.write_text(text)
 else:assert q.read_text()==text
 print('source pins',len(text.splitlines()),flush=True)
def stage(root,cur,write=False):
 runpy.run_path(str(B/'stage.py'),run_name='previous_stage')['stage'](root,cur,False)
 for x in ('native_tests.blood','reference_vectors.blood'):shutil.copyfile(H/x,root/'staged'/('differential_'+x if x.endswith('_tests.blood') else 'reference_vectors_tests.blood'))
 q=H/'STAGED-SHA256.txt';text=''.join(f'{sha(x)}  {x.relative_to(root)}\n'for x in sorted(root.rglob('*'))if x.is_file())
 if write:q.write_text(text)
 else:assert q.read_text()==text
 print('exact staged source',len(text.splitlines()),flush=True)
def main():
 p=argparse.ArgumentParser();p.add_argument('--blood',type=Path,required=True);p.add_argument('--rust-stage',type=Path,required=True);p.add_argument('--input-dir',type=Path);p.add_argument('--receipt',type=Path,required=True);p.add_argument('--write-pins',action='store_true');a=p.parse_args()
 r=json.load(open(a.rust_stage/'report.json'));vr=runpy.run_path(str(H/'generate_blood.py'),run_name='exact_original_vectors')['gen'];vr(a.rust_stage/'report.json',False);sources(a.write_pins)
 with tempfile.TemporaryDirectory(prefix='blood-original-staged-diff-',dir=os.environ.get('TMPDIR')or H.parent.parent)as s:
  t=Path(s);w=t/'ws';i=t/'input';i.mkdir();runpy.run_path(str(A/'generate.py'),run_name='previous_exact_inputs')['gen'](i,False,a.input_dir);stage(w,t/'cur',a.write_pins)
  for x in i.glob('*.bin'):shutil.copyfile(x,w/x.name)
  cmd=[str(a.blood.resolve(strict=True)),'--db',str(t/'db')];checks=[]
  def step(args,isolated=False):
   pre=['unshare','--user','--map-root-user','--net','--pid','--fork','--kill-child=KILL']if isolated else []
   rr=subprocess.run(pre+cmd+args,cwd=w,capture_output=True,text=True,timeout=600);out=(rr.stdout+rr.stderr).replace(str(w),'<fixture-workspace>').replace(str(t),'<temporary-test-root>');print(out.strip(),flush=True);assert rr.returncode==0,(args,out);checks.append(dict(command=args,rc=rr.returncode,output=out.strip(),private_net_namespace=isolated))
  step(['check','staged']);step(['lint','staged'])
  step(['test','staged','--engine','vm','-k','compiled original Rust timestamp','--timeout','180'])
  step(['test','staged','--engine','native','--release','--show-output','-k','compiled original Rust','--timeout','300'],True)
  rec=dict(scope='Compiled original Rust archive-only exact selected methods against complete original header source, and fresh Blood0.0.22 native differential. No actual runtime status, DB/staging commit, network or current authority.',rust_reference_sha256=sha(H/'RUST-REFERENCE.json'),source_manifest_sha256=sha(H/'SOURCE-SHA256.txt'),stage_manifest_sha256=sha(H/'STAGED-SHA256.txt'),vector_sha256=sha(H/'reference_vectors.blood'),blood_source_production_unchanged=True,checks=checks,original_rows=r['actual_original_rows'],original_sample_rows=r['original_sample_rows'],original_sample_digest=r['sample_digest'],original_result_sha256=r['result_sha256'],original_repeat_exact=r['deterministic_original_repeat'],complete_ledger_records=906,all_canonical_rows=658,antipast=r['antipast'],model=r['model'],cases=r['cases'],timestamp_controls=r['timestamp_controls'],actual_captured_high320_stage_refused=True,partial_gate_difference='Exact original low-level stage guard rejects HST655 with PointVsHeaderTip; Blood phase-aware guard reports IncompleteRange before calling it; both refuse.',actual_status=False,actual_staging_commit=False,current_admission=False,network=False,state_write=False)
  a.receipt.write_text(json.dumps(rec,indent=2)+'\n')
if __name__=='__main__':main()
