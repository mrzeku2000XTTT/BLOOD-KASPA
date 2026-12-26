from pathlib import Path
import argparse,hashlib,json,os,runpy,subprocess,sys,tempfile,shutil
H=Path(__file__).resolve().parent;P=H.parent;R=P.parent;sys.dont_write_bytecode=True
B=P/'archive-trusted-status-retention-contract';A=P/'archive-official-order-ibd-preparation';C=P/'contextual-rust-reference-differential';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def sources(write=False):
 assert sha(B/'PACKAGE-SHA256.txt')=='2662fa3e104cd5e88d049b91a6df91f7111a8ccaf914ca0ad939975c44893a59'
 for l in (B/'PACKAGE-SHA256.txt').read_text().splitlines():h,n=l.split('  ');assert sha(B/n)==h,n
 runpy.run_path(str(B/'verify.py'),run_name='previous_source_check')['sources'](False);r=json.load(open(H/'RUST-REFERENCE.json'))
 for p,h in r['source_pins'].items():assert sha(R/p)==h,p
 files=[B/'PACKAGE-SHA256.txt',B/'SOURCE-SHA256.txt',B/'STAGED-SHA256.txt',B/'contract.blood',B/'fixture.py',B/'RUST-REFERENCE.json',B/'VERIFICATION.json',B/'verify.py',A/'PACKAGE-SHA256.txt',A/'FIXTURES.json',C/'reference.rs',C/'stage_reference.py',P/'trusted-cover-rust-reference-differential/VERIFICATION.json',R/'testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz']+[R/p for p in r['source_pins']]
 files += [x for x in H.glob('*')if x.is_file()and x.suffix in ('.py','.rs','.blood')]+[H/'RUST-REFERENCE.json'];text=''.join(f'{sha(x)}  {x.relative_to(R)}\n'for x in sorted(set(files)));q=H/'SOURCE-SHA256.txt'
 if write:q.write_text(text)
 else:assert q.read_text()==text
 print('source pins',len(text.splitlines()),flush=True)
def stage(root,cur,write=False):
 runpy.run_path(str(B/'verify.py'),run_name='previous_stage')['stage'](root,cur,False)
 w=root/'workspace.blood';members=json.loads(w.read_text().split('members:',1)[1].split(',toolchain:',1)[0]);x=root/'schedule';x.mkdir();members.append('schedule')
 for n in ('schedule.blood','package.blood','pins.blood','tests.blood','reference_vectors_tests.blood'):shutil.copyfile(H/n,x/n)
 w.write_text('Workspace {members:'+json.dumps(members)+',toolchain:"0.0.22"}\n');q=H/'STAGED-SHA256.txt';text=''.join(f'{sha(x)}  {x.relative_to(root)}\n'for x in sorted(root.rglob('*'))if x.is_file())
 if write:q.write_text(text)
 else:assert q.read_text()==text
 print('exact staged source',len(text.splitlines()),flush=True)
def main():
 p=argparse.ArgumentParser();p.add_argument('--blood',type=Path,required=True);p.add_argument('--rust-stage',type=Path,required=True);p.add_argument('--input-dir',type=Path);p.add_argument('--receipt',type=Path,required=True);p.add_argument('--write-pins',action='store_true');a=p.parse_args();r=json.load(open(a.rust_stage/'report.json'));runpy.run_path(str(H/'generate_blood.py'),run_name='exact_vectors')['gen'](a.rust_stage/'report.json',False);sources(a.write_pins)
 with tempfile.TemporaryDirectory(prefix='blood-original-retention-schedule-',dir=os.environ.get('TMPDIR')or H.parent.parent)as s:
  t=Path(s);w=t/'ws';i=t/'input';i.mkdir();runpy.run_path(str(A/'generate.py'),run_name='exact_inputs')['gen'](i,False,a.input_dir);stage(w,t/'cur',a.write_pins)
  for n in ('archive.bin','headers.bin'):shutil.copyfile(i/n,w/n)
  cmd=[str(a.blood.resolve(strict=True)),'--db',str(t/'db')];checks=[]
  def step(args,isolated=False):
   pre=['unshare','--user','--map-root-user','--net','--pid','--fork','--kill-child=KILL']if isolated else [];rr=subprocess.run(pre+cmd+args,cwd=w,capture_output=True,text=True,timeout=600);out=(rr.stdout+rr.stderr).replace(str(w),'<fixture-workspace>').replace(str(t),'<temporary-test-root>');print(out.strip(),flush=True);assert rr.returncode==0,(args,out);checks.append(dict(command=args,rc=rr.returncode,output=out.strip(),private_net_namespace=isolated))
  step(['check','schedule']);step(['lint','schedule']);rogue=w/'probe';rogue.mkdir();manifest=w/'workspace.blood';text=manifest.read_text();manifest.write_text(text.replace('"schedule"','"schedule","probe"'));(rogue/'package.blood').write_text('Package{name:"kaspa_external_retention_schedule_probe",src:".",caps:[.Fs],deps:[Dep{name:"kaspa_archive_retention_dependency_schedule",caps:[.Fs]}]}\n')
  for n,body,witness in [('forged_ready','pub fn fake(mut p:kaspa.retention_schedule.Plan){p.model_ready=true}','sealed_field_write'),('read_private_roles','pub fn fake(c:kaspa.retention_schedule.Context)->u64{c.point}','sealed_field_read')]:
   (rogue/'probe.blood').write_text('namespace external.forgery\n'+body+'\n');rr=subprocess.run(cmd+['check','probe'],cwd=w,capture_output=True,text=True,timeout=180);out=(rr.stdout+rr.stderr).replace(str(w),'<fixture-workspace>').replace(str(t),'<temporary-test-root>');assert rr.returncode!=0 and witness in out,(n,out);checks.append(dict(command=['external_privacy',n],rc=rr.returncode,expected_denial=witness,output=out.strip()));print('privacy denial',n,flush=True)
  manifest.write_text(text);shutil.rmtree(rogue);step(['test','schedule','--engine','vm','-k','pure','--timeout','180']);step(['test','schedule','--engine','native','--release','--show-output','--timeout','300'],True)
  out=dict(scope='Original complete historical source, explicit hypothetical retained bodies/status and selected-path diff callbacks (no accepted state). Actual original sync-request selection and deterministic task queue/relative virtual method comparison; no network, physical DB/current writes or adoption.',reference_sha256=sha(H/'RUST-REFERENCE.json'),source_manifest_sha256=sha(H/'SOURCE-SHA256.txt'),stage_manifest_sha256=sha(H/'STAGED-SHA256.txt'),vectors_sha256=sha(H/'reference_vectors_tests.blood'),checks=checks,body_schedule_cases=len(r['body_cases']),virtual_control_cases=len(r['virtual_cases']),header_geometry_cases=[dict(point=x['point'],high=x['high'],geometry_candidates=len(x['needed']),external_direct_geometry=x['external'],trusted=x['trusted'])for x in r['header_geometry']],body_summary=[dict(case=x['case'],point=x['point'],high=x['high'],cutoff=x['cutoff'],mode=x['mode'],gate=x['gate'],ordinary=len(x['original_missing']),trusted=x['trusted_restore'],queue=x['queue'],queue_digest=x['queue_digest'])for x in r['body_cases']],virtual_cases=r['virtual_cases'],original_repeat_exact=True,original_private_network_pid_namespace=True,actual_status=False,actual_utxo_authority=False,current_admission=False,actual_db_write=False,network=False,privacy_denials=2)
  a.receipt.write_text(json.dumps(out,indent=2)+'\n')
if __name__=='__main__':main()
