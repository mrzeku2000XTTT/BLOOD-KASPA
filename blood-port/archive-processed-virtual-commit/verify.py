from pathlib import Path
import argparse,hashlib,json,runpy,subprocess,os,shutil,tempfile,sys
H=Path(__file__).resolve().parent;P=H.parent;R=P.parent;B=P/'archive-cold-body-state-admission';V=P/'virtual-atomic-chain-commit-differential';C=P/'archive-cold-header-admission';A=P/'archive-utxo-relative-anchor';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();sys.dont_write_bytecode=True
def source(write):
 runpy.run_path(str(B/'verify.py'),run_name='prior_body_source')['source'](False);f=json.load(open(H/'FIXTURES.json'));r=json.load(open(H/'RUST-REFERENCE.json'))
 assert sha(B/'PACKAGE-SHA256.txt')==f['prior_body_package'] and sha(B/'VERIFICATION.json')==f['prior_body_receipt'] and sha(V/'FIXTURES.json')==f['prior_commit_fixture'] and sha(V/'SOURCE-SHA256.txt')==f['prior_commit_source'] and sha(A/'FIXTURES.json')==f['prior_anchor']
 for line in (V/'SOURCE-SHA256.txt').read_text().splitlines():
  h,n=line.split('  ',1);assert sha(V/n)==h
 prior=json.load(open(V/'BLOOD-SOURCE-PINS.json'))
 for k,h in prior.items():assert sha(P/k)==h
 for k,h in r['source_pins'].items():assert sha(R/k)==h
 files=[R/k for k in r['source_pins']]+[P/k for k in prior]+[V/'SOURCE-SHA256.txt',V/'FIXTURES.json',V/'VERIFICATION.json',V/'BLOOD-SOURCE-PINS.json',V/'RUST-SOURCE-PINS.json',V/'commit.blood',V/'gold.blood',B/'PACKAGE-SHA256.txt',B/'SOURCE-SHA256.txt',B/'STAGED-SHA256.txt',B/'VERIFICATION.json',B/'body_pipeline.blood',B/'roster.blood',B/'vectors.blood',B/'stage.py',C/'FIXTURES.json',A/'FIXTURES.json',P/'historical-transaction-replay-later/generate_vectors.py',R/'testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz',H/'FIXTURES.json',H/'RUST-REFERENCE.json']+[x for x in H.iterdir()if x.suffix in('.py','.blood','.rs')];s=''.join(f'{sha(x)}  {x.relative_to(R)}\n'for x in sorted(set(files)));p=H/'SOURCE-SHA256.txt'
 if write:p.write_text(s)
 else:assert p.read_text()==s
 runpy.run_path(str(H/'generate_vectors.py'),run_name='vectors')['gen'](False)
def main():
 p=argparse.ArgumentParser();p.add_argument('--input',type=Path,required=True);p.add_argument('--anchors',type=Path,required=True);p.add_argument('--current',type=Path,required=True);p.add_argument('--blood',type=Path,required=True);p.add_argument('--receipt',type=Path,required=True);p.add_argument('--write-pins',action='store_true');a=p.parse_args();source(a.write_pins)
 f=json.load(open(H/'FIXTURES.json'));r=json.load(open(H/'RUST-REFERENCE.json'));c=json.load(open(C/'FIXTURES.json'));old=json.load(open(A/'FIXTURES.json'));checks=[]
 with tempfile.TemporaryDirectory(prefix='blood-processed-virtual-',dir=os.environ.get('TMPDIR'))as d:
  t=Path(d);w=t/'ws';runpy.run_path(str(H/'stage.py'),run_name='new_stage')['stage'](w,a.write_pins)
  for n,loc,pin in [('headers.bin',a.anchors,old['header_sha256']),('bodies.bin',a.input,f['wire_sha256']),('current.bin',a.current,c['current_wire_sha256'])]:
   assert sha(loc/n)==pin;shutil.copyfile(loc/n,w/n)
  for x in old['state_witnesses']:
   if x['row']not in (651,655,656,657):continue
   n=f"anchor-{x['row']}.bin";assert sha(a.anchors/n)==x['wire'];shutil.copyfile(a.anchors/n,w/n)
  cmd=[str(a.blood.resolve(strict=True)),'--db',str(t/'db')]
  def step(args,iso=False):
   pre=['unshare','--user','--map-root-user','--net','--pid','--fork','--kill-child=KILL']if iso else [];r=subprocess.run(pre+cmd+[args[0],'virtual',*args[1:]],cwd=w,capture_output=True,text=True,timeout=1000);out=(r.stdout+r.stderr).replace(str(t),'<temporary-test-root>');print(out.strip(),flush=True);assert r.returncode==0,(args,out);checks.append(dict(command=[args[0],'virtual',*args[1:]],rc=r.returncode,output=out.strip(),private_net_pid=iso));return out
  step(['check']);assert '0 lint findings' in step(['lint'])
  q=w/'probe';q.mkdir();m=w/'workspace.blood';before=m.read_text();m.write_text(before.replace('"value"]','"value","probe"]') if '"value"]'in before else before.replace('"key","value"]','"key","value","probe"]'))
  (q/'package.blood').write_text('Package{name:"external_next_virtual_probe",src:".",caps:[.Fs],deps:[Dep{name:"kaspa_archive_virtual_parent_selection",caps:[.Fs]},Dep{name:"kaspa_active_sequence_state"}]}\n')
  for n,body,expected in [('write_qualified','pub fn fake(mut a:kaspa.archive_virtual_selection.Qualified,p:kaspa.archive_virtual_selection.Processed){a.processed=p.clone()}','sealed_field_write'),('read_plan','pub fn fake(p:kaspa.archive_virtual_selection.VirtualCommit)->kaspa.archive_relative_anchor.CommitPlan{p.plan.clone()}','sealed_field_read'),('forge_lanes','pub fn fake(mut b:kaspa.active_sequence.Branch){b.markers=[]}','sealed_field_write')]:
   (q/'probe.blood').write_text('namespace external.probe\n'+body+'\n');r2=subprocess.run(cmd+['check','probe'],cwd=w,capture_output=True,text=True,timeout=180);out=(r2.stdout+r2.stderr).replace(str(t),'<temporary-test-root>');assert r2.returncode!=0 and expected in out,(n,out);checks.append(dict(command=['external_privacy',n],rc=r2.returncode,output=out.strip()));print('privacy denial',n,flush=True)
  m.write_text(before);shutil.rmtree(q);step(['test','--engine','vm','-k','pure','--timeout','180']);step(['test','--engine','native','--release','--show-output','--timeout','900'],True)
  z=dict(scope='Actual original narrow seven-body reauthentication of Processed657, source-fixed equal-state lane snapshot rebound from656 to655, real 655→657 and 657→660 state/sequence transitions, chain qualification and exact earlier immutable 656→657 virtual commit plan. Semantic original batch/ordered failure differential, no current authority or actual writes.',source_sha256=sha(H/'SOURCE-SHA256.txt'),stage_sha256=sha(H/'STAGED-SHA256.txt'),fixture_sha256=sha(H/'FIXTURES.json'),reference_sha256=sha(H/'RUST-REFERENCE.json'),original_output_sha256=r['output_sha256'],body_wire_bytes=f['wire_size'],body_rows=7,native_narrow_state_transitions=2,actual_virtual_child_matches=[660,661],qualification_controls=7,virtual_order_controls=3,prior_251_current_source_reused=True,new_current_recheck_rows=1,current_admission=False,actual_status_write=False,actual_state_write=False,physical_smt_build=False,privacy_denials=3,private_net_pid=True,checks=checks)
  a.receipt.write_text(json.dumps(z,sort_keys=True,indent=2)+'\n')
if __name__=='__main__':main()
