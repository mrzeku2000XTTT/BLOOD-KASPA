"""Fresh staged native archive structural order verification.
Only actual previously captured phase evidence, no live transport."""
from pathlib import Path
import argparse,hashlib,json,os,runpy,subprocess,sys,tempfile,shutil
H=Path(__file__).resolve().parent;sys.dont_write_bytecode=True
sha=lambda b:hashlib.sha256(b).hexdigest()
def main():
 a=argparse.ArgumentParser();a.add_argument('--blood',type=Path,required=True);a.add_argument('--write-pins',action='store_true');a.add_argument('--input-dir',type=Path);a.add_argument('--receipt',type=Path,required=True);o=a.parse_args()
 v=runpy.run_path(str(H/'stage.py'),run_name='strict_official_stage');v['sources'](o.write_pins)
 f=runpy.run_path(str(H/'generate.py'),run_name='strict_official_inputs')
 with tempfile.TemporaryDirectory(prefix='blood-archive-official-order-',dir=os.environ.get('TMPDIR')or H.parent.parent)as t:
  t=Path(t);w=t/'ws';i=t/'inputs';i.mkdir();f['gen'](i,False,o.input_dir);v['stage'](w,t/'current',o.write_pins)
  for p in i.glob('*.bin'):shutil.copyfile(p,w/p.name)
  cmd=[str(o.blood.resolve(strict=True)),'--db',str(t/'db')];checks=[]
  def step(args,isolated=False):
   prefix=['unshare','--user','--map-root-user','--net','--pid','--fork','--kill-child=KILL']if isolated else []
   r=subprocess.run(prefix+cmd+args,cwd=w,capture_output=True,text=True,timeout=600);out=(r.stdout+r.stderr).replace(str(w),'<fixture-workspace>').replace(str(t),'<temporary-test-root>');print(out.strip(),flush=True)
   assert r.returncode==0,(args,out);checks.append(dict(command=args,rc=r.returncode,output=out.strip(),private_net_namespace=isolated))
  step(['check','official']);step(['lint','official'])
  rogue=w/'probe';rogue.mkdir();manifest=w/'workspace.blood';text=manifest.read_text();manifest.write_text(text.replace('"official"','"official","probe"'))
  (rogue/'package.blood').write_text('Package{name:"kaspa_official_order_external_probe",src:".",caps:[.Fs],deps:[Dep{name:"kaspa_archive_official_order_ibd_preparation",caps:[.Fs]}]}\n')
  probes=[
   ('read_private_state','pub fn fake(s:kaspa.archive_official_order.State)->kaspa.archive_official_order.Report{s.r.clone()}','sealed_field_read'),
   ('mutation_to_fake_done','pub fn fake(mut s:kaspa.archive_official_order.State,r:kaspa.archive_official_order.Report){s.r=r}','sealed_field_write')]
  for name,body,witness in probes:
   (rogue/'probe.blood').write_text('namespace external.forgery\n'+body+'\n')
   r=subprocess.run(cmd+['check','probe'],cwd=w,capture_output=True,text=True,timeout=180);out=(r.stdout+r.stderr).replace(str(w),'<fixture-workspace>').replace(str(t),'<temporary-test-root>')
   assert r.returncode!=0 and witness in out,(name,out)
   checks.append(dict(command=['external_privacy',name],rc=r.returncode,expected_denial=witness,output=out.strip()));print('external denial',name,flush=True)
  manifest.write_text(text);shutil.rmtree(rogue)
  step(['test','official','--engine','vm','-k','pure','--timeout','180'])
  step(['test','official','--engine','native','--release','--show-output','--timeout','300'],True)
  d=json.load(open(H/'FIXTURES.json'))
  out=dict(scope='Actual prior local laboratory-order phase groups individually checked, original official-order structure in source-only archival branches. Actual earlier captured range320 refuses relay-antipast bound. The actual configured TN10 genesis local positive is separate; cannot authorize Custom450 archival candidate. No current MLS, adoption, staged commit or peer.',compiler='Blood 0.0.22',
   source_manifest_sha256=sha((H/'SOURCE-SHA256.txt').read_bytes()),staged_manifest_sha256=sha((H/'STAGED-SHA256.txt').read_bytes()),fixture_manifest_sha256=sha((H/'FIXTURES.json').read_bytes()),checks=checks,
   phase_groups=d['phase_groups'],actual_prior_capture_sha256=d['original_capture_sha256'],source_rosters={k:{q:r[q]for q in ('high','range_count','range_digest','antipast_count','antipast_digest')}for k,r in d['source_rosters'].items()},
   original_mergeset_size_limit=64,original_antipast_traversal_bound=256,actual_header_range320=dict(captured_headers=115,missing_relay_antipast=338,refusal='AntipastTraversalBound',archive_boundary_reviewed=False,smt_verified=False,utxo_verified=False),
   archive_only_structural_positives=[dict(high=655,source_header_rows=448,source_antipast_rows=[652,653,654,656,657],phase_order=[1,2,3,4,5,6,7,8]),dict(high=657,source_header_rows=453,source_antipast_rows=[],phase_order=[1,2,3,5,6,7,8])],
   each_positive=dict(actual_prior_proof_frames=256,actual_prior_trusted_frames=56,metadata_rows=77,trusted_full_bodies=7,trusted_header_tail=43,smt_before_utxo=True,smt_lanes=1,smt_root=d['pins']['smt_root'],sequence=d['pins']['sequence'],utxo_rows=198,utxo_root=d['pins']['utxo_root'],typed_state=d['pins']['state'],actual_official_order_network_capture=False,source_staged_only=True,official_staging_commit=False),
   local_genesis_positive_only=True,archive_uses_current_genesis_defender=False,current_mls_compared=False,current_adoption=False,live_peers=False,state_write=False,official_staging_commit=False,
   negative_assertions=['missing original source/phase inputs','wrong archived current epoch','stale clock and timeout','wrong response route','wrong direction','early UTXO before source stage or SMT','wrong source antipast roster','premature archive boundary','corrupt SMT lane','corrupt UTXO chunk','actual captured range320 bound338>256','post-terminal stage attempt','current adoption refused'])
  o.receipt.write_text(json.dumps(out,indent=2)+'\n')
if __name__=='__main__':main()
