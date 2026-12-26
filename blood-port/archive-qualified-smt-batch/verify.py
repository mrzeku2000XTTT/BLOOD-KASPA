#!/usr/bin/env python3
from pathlib import Path
import argparse,hashlib,json,runpy,subprocess,os,shutil,tempfile,sys
H=Path(__file__).resolve().parent;P=H.parent;R=P.parent;Q=P/'archive-processed-virtual-commit';S=P/'smt-incremental-batch';A=P/'archive-utxo-relative-anchor';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();sys.dont_write_bytecode=True
def verify(anchors,blood,receipt,write):
 runpy.run_path(str(H/'fixture.py'),run_name='qualified_fixture')['generate'](False)
 q=json.load(open(Q/'FIXTURES.json'));f=json.load(open(H/'FIXTURES.json'));a=json.load(open(A/'FIXTURES.json'));s=json.load(open(S/'VERIFICATION.json'))
 assert sha(Q/'VERIFICATION.json')==f['prior_qualified_receipt']and sha(S/'VERIFICATION.json')==f['prior_smt_receipt']and s['accepted_reference_rows']==412 and s['genuine_archival_steps']==2
 files=[Q/n for n in ('PACKAGE-SHA256.txt','VERIFICATION.json','FIXTURES.json','SOURCE-SHA256.txt','STAGED-SHA256.txt','stage.py','fixture.py')]+[S/n for n in ('PACKAGE-SHA256.txt','VERIFICATION.json','FIXTURES.json','RUST-REFERENCE.json','batch.blood','package.blood')]+[A/'FIXTURES.json']+[H/'FIXTURES.json']+[x for x in H.iterdir()if x.suffix in('.py','.blood')]
 l=''.join(f'{sha(x)}  {x.relative_to(R)}\n'for x in sorted(set(files)));sp=H/'SOURCE-SHA256.txt'
 if write:sp.write_text(l)
 else:assert sp.read_text()==l
 checks=[]
 with tempfile.TemporaryDirectory(prefix='qualified-smt-',dir=os.environ.get('TMPDIR'))as tmp:
  t=Path(tmp);w=t/'ws';i=t/'input';runpy.run_path(str(H/'stage.py'),run_name='new_stage')['stage'](w,write)
  # Reconstruct narrow body bytes from the actual unchanged original source,
  # not a captured prior process artifact; old root witnesses independently
  # pinned to prior archived source. No full prior body/accepted-state replay.
  runpy.run_path(str(Q/'fixture.py'),run_name='prior_fixture')['main'](i,False)
  for name,pin in [('headers.bin',q['header_source'])]+[(f"anchor-{x['row']}.bin",x['wire'])for x in a['state_witnesses']if x['row']in(651,655,656,657)]:
   assert sha(anchors/name)==pin;shutil.copyfile(anchors/name,w/name)
  assert sha(i/'bodies.bin')==f['narrow_wire'];shutil.copyfile(i/'bodies.bin',w/'bodies.bin')
  cmd=[str(blood.resolve()),'--db',str(t/'db')];iso=['unshare','--user','--map-root-user','--net','--pid','--fork','--kill-child=KILL']
  def step(args,isolate=False):
   z=subprocess.run((iso if isolate else [])+cmd+[args[0],'virtual',*args[1:]],cwd=w,capture_output=True,text=True,timeout=1000);out=(z.stdout+z.stderr).replace(str(t),'<temporary-test-root>');print(out.strip(),flush=True);assert z.returncode==0 and str(R)not in out,(args,out);checks.append(dict(command=[args[0],'virtual',*args[1:]],rc=z.returncode,output=out.strip(),private_net_pid=isolate));return out
  step(['check']);assert '0 lint findings'in step(['lint'])
  probe=w/'probe';probe.mkdir();m=w/'workspace.blood';orig=m.read_text();m.write_text(orig.replace('"smt"]','"smt","probe"]'))
  (probe/'package.blood').write_text('Package{name:"external_qualified_smt_probe",src:".",caps:[.Fs],deps:[Dep{name:"kaspa_archive_virtual_parent_selection",caps:[.Fs]},Dep{name:"kaspa_smt_incremental_batch"}]}\n')
  for name,body in [('replace_chain_rows','pub fn fake(mut p:kaspa.archive_virtual_selection.QualifiedSmtPlan){p.chain=[]}'),('replace_source','pub fn fake(mut p:kaspa.archive_virtual_selection.QualifiedSmtPlan){p.source=[]}'),('read_child_rows','pub fn fake(p:kaspa.archive_virtual_selection.QualifiedSmtPlan)->Vec<kaspa.smt_incremental.Row>{p.child.clone()}')]:
   (probe/'probe.blood').write_text('namespace external.qualified_smt\n'+body+'\n');z=subprocess.run(cmd+['check','probe'],cwd=w,capture_output=True,text=True,timeout=180);out=(z.stdout+z.stderr).replace(str(t),'<temporary-test-root>');expect='sealed_field_read'if name.startswith('read')else 'sealed_field_write';assert z.returncode!=0 and expect in out and str(R)not in out,(name,out);checks.append(dict(command=['external_privacy',name],rc=z.returncode,output=out.strip()));print('privacy denial',name,flush=True)
  m.write_text(orig);shutil.rmtree(probe)
  out=step(['test','--engine','vm','-k','pure qualified SMT','--timeout','180'],True);assert 'passed=1 failed=0 skipped=0 refused=0'in out
  out=step(['test','--engine','native','--release','--show-output','--timeout','900'],True);assert 'passed=2 failed=0 skipped=0 refused=0'in out
  z=dict(scope='Opaque qualified archive657 and sealed prior virtual projection consume fresh actual accepted source transitions. Exact original SLO branch/lane/score/metadata bytes match both actual blocks657 and660. Narrow seven bodies, no prior full replay, no current/status/db action.',source_sha256=sha(sp),stage_sha256=sha(H/'STAGED-SHA256.txt'),fixture_sha256=sha(H/'FIXTURES.json'),prior_qualified_receipt=f['prior_qualified_receipt'],prior_smt_receipt=f['prior_smt_receipt'],prior_compiled_original=f['prior_original_rust'],genuine_archival_steps=2,exact_byte_rows=20,actual_rows=f['rows'],wrong_source_root_identity_refusals=9,privacy_denials=3,vm_tests=1,native_tests=2,narrow_wire=f['narrow_wire'],headers=f['headers'],chain_utxo_root=f['state657'],child_utxo_root=f['state660'],chain_sequence=f['sequence657'],child_sequence=f['sequence660'],exact_smt_rows=[dict(row=row,root=x['canonical_root'],row_bytes_sha256=x['rows_sha256'],bytes=x['reference_bytes'],count=x['rows'])for row,x in zip([657,660],f['case']['steps'])],current_admission=False,actual_status_write=False,actual_db_write=False,physical_smt_batch_constructed=True,checks=checks)
  receipt.write_text(json.dumps(z,sort_keys=True,indent=2)+'\n')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--anchors',required=True,type=Path);p.add_argument('--blood',required=True,type=Path);p.add_argument('--receipt',required=True,type=Path);p.add_argument('--write-pins',action='store_true');a=p.parse_args();verify(a.anchors.resolve(),a.blood,a.receipt,a.write_pins)
