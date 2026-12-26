"""Strict original source-only native Blood comparisons. No actual status or
current writes, no prior production files changed."""
from pathlib import Path
import argparse,hashlib,json,os,runpy,subprocess,sys,tempfile,shutil
H=Path(__file__).resolve().parent;P=H.parent;R=P.parent;sys.dont_write_bytecode=True
A=P/'archive-official-order-ibd-preparation';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def sources(write=False):
 assert sha(A/'PACKAGE-SHA256.txt')=='954025d402b6bed177b0d9d2cb147b024c954fa733aa8dd5801cdaebd652615c'
 for l in (A/'PACKAGE-SHA256.txt').read_text().splitlines():h,n=l.split('  ');assert sha(A/n)==h,n
 runpy.run_path(str(A/'stage.py'),run_name='previous_sources')['sources'](False)
 r=json.load(open(H/'RUST-REFERENCE.json'))
 for p,h in r['source_pins'].items():assert sha(R/p)==h,p
 files=[A/'PACKAGE-SHA256.txt',A/'SOURCE-SHA256.txt',A/'STAGED-SHA256.txt',A/'stage.py',P/'archive-pruning-proof-descriptor-builder/source-receipt.json',P/'pruning-proof-rust-reference-differential/VERIFICATION.json',P/'trusted-cover-rust-reference-differential/VERIFICATION.json',P/'post-pruning-header-rust-differential/VERIFICATION.json',P/'contextual-rust-reference-differential/stage_reference.py',P/'scalable-pruning-proof-context/checkpoints/manifest.json',P/'scalable-pruning-proof-context/checkpoints/archive.000.b64',P/'scalable-pruning-proof-context/checkpoints/archive.001.b64',R/'testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz']+[R/p for p in r['source_pins']]
 files += [x for x in H.glob('*')if x.is_file() and x.suffix in ('.py','.rs','.blood')]+[H/'RUST-REFERENCE.json']
 text=''.join(f'{sha(x)}  {x.relative_to(R)}\n'for x in sorted(set(files)));q=H/'SOURCE-SHA256.txt'
 if write:q.write_text(text)
 else:assert q.read_text()==text
 print('source pins',len(text.splitlines()),flush=True)
def stage(root,cur,write=False):
 runpy.run_path(str(A/'stage.py'),run_name='previous_stage')['stage'](root,cur,False)
 w=root/'workspace.blood';members=json.loads(w.read_text().split('members:',1)[1].split(',toolchain:',1)[0]);x=root/'retention';x.mkdir();members.append('retention')
 for n in ('contract.blood','pins.blood','package.blood','tests.blood','reference_vectors_tests.blood'):shutil.copyfile(H/n,x/n)
 w.write_text('Workspace {members:'+json.dumps(members)+',toolchain:"0.0.22"}\n')
 q=H/'STAGED-SHA256.txt';text=''.join(f'{sha(x)}  {x.relative_to(root)}\n'for x in sorted(root.rglob('*'))if x.is_file())
 if write:q.write_text(text)
 else:assert q.read_text()==text
 print('exact staged source',len(text.splitlines()),flush=True)
def main():
 p=argparse.ArgumentParser();p.add_argument('--blood',type=Path,required=True);p.add_argument('--rust-stage',type=Path,required=True);p.add_argument('--receipt',type=Path,required=True);p.add_argument('--write-pins',action='store_true');a=p.parse_args();r=json.load(open(a.rust_stage/'report.json'))
 runpy.run_path(str(H/'generate_blood.py'),run_name='exact_vectors')['gen'](a.rust_stage/'report.json',False);sources(a.write_pins)
 with tempfile.TemporaryDirectory(prefix='blood-retention-model-',dir=os.environ.get('TMPDIR')or H.parent.parent)as s:
  t=Path(s);w=t/'ws';stage(w,t/'cur',a.write_pins);(w/'archive.bin').write_bytes(runpy.run_path(str(H/'fixture.py'),run_name='exact_archive')['source']())
  cmd=[str(a.blood.resolve(strict=True)),'--db',str(t/'db')];checks=[]
  def step(args,isolated=False):
   pre=['unshare','--user','--map-root-user','--net','--pid','--fork','--kill-child=KILL']if isolated else []
   rr=subprocess.run(pre+cmd+args,cwd=w,capture_output=True,text=True,timeout=600);out=(rr.stdout+rr.stderr).replace(str(w),'<fixture-workspace>').replace(str(t),'<temporary-test-root>');print(out.strip(),flush=True);assert rr.returncode==0,(args,out);checks.append(dict(command=args,rc=rr.returncode,output=out.strip(),private_net_namespace=isolated))
  step(['check','retention']);step(['lint','retention']);rogue=w/'probe';rogue.mkdir();manifest=w/'workspace.blood';text=manifest.read_text();manifest.write_text(text.replace('"retention"','"retention","probe"'))
  (rogue/'package.blood').write_text('Package{name:"kaspa_external_status_role_probe",src:".",caps:[.Fs],deps:[Dep{name:"kaspa_archive_trusted_status_retention_contract",caps:[.Fs]}]}\n')
  for n,body,witness in [('read_private_role_set','pub fn fake(r:kaspa.trusted_status.Roles)->Vec<kaspa.trusted_status.Role>{r.all.clone()}','sealed_field_read'),('replace_private_role_set','pub fn fake(mut r:kaspa.trusted_status.Roles){r.all=[]}','sealed_field_write')]:
   (rogue/'probe.blood').write_text('namespace external.forgery\n'+body+'\n');rr=subprocess.run(cmd+['check','probe'],cwd=w,capture_output=True,text=True,timeout=180);out=(rr.stdout+rr.stderr).replace(str(w),'<fixture-workspace>').replace(str(t),'<temporary-test-root>');assert rr.returncode!=0 and witness in out,(n,out);checks.append(dict(command=['external_privacy',n],rc=rr.returncode,expected_denial=witness,output=out.strip()));print('privacy denial',n,flush=True)
  manifest.write_text(text);shutil.rmtree(rogue);step(['test','retention','--engine','vm','-k','pure','--timeout','180']);step(['test','retention','--engine','native','--release','--show-output','--timeout','300'],True)
  out=dict(scope='Actual original source compact descriptor and trusted cover roles, explicitly hypothetical modeled statuses and validation callback outcomes; no physical prune/DB commit, actual status, network, current/adoption.',rust_reference_sha256=sha(H/'RUST-REFERENCE.json'),source_manifest_sha256=sha(H/'SOURCE-SHA256.txt'),stage_manifest_sha256=sha(H/'STAGED-SHA256.txt'),blood_vectors_sha256=sha(H/'reference_vectors_tests.blood'),checks=checks,roles=r['roles'],modeled_dispatches=r['dispatch_cases'],dispatch_digest=r['dispatch_digest'],modeled_visited_and_nonvisited_rows=sum(x['modeled_projection_rows']for x in r['roles']),original_repeat_exact=True,original_private_network_pid_namespace=True,actual_runtime_status=False,actual_retention=False,current_admission=False,physical_db_write=False,privacy_denials=2)
  a.receipt.write_text(json.dumps(out,indent=2)+'\n')
if __name__=='__main__':main()
