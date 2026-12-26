"""Native current predecessor input contract with actual source, independent pins."""
from pathlib import Path
import argparse,hashlib,json,os,runpy,subprocess,sys,tempfile,shutil
H=Path(__file__).resolve().parent;P=H.parent;sys.dont_write_bytecode=True
sha=lambda x:hashlib.sha256(x).hexdigest()
def main():
 a=argparse.ArgumentParser();a.add_argument('--blood',type=Path,required=True);a.add_argument('--write-pins',action='store_true');a.add_argument('--receipt',type=Path,required=True);o=a.parse_args()
 v=runpy.run_path(str(H/'stage.py'),run_name='current_contract_stage');v['sources'](o.write_pins)
 gen=runpy.run_path(str(H/'generate.py'),run_name='current_contract_fixtures')
 with tempfile.TemporaryDirectory(prefix='blood-current-predecessor-',dir=os.environ.get('TMPDIR')or H.parent.parent)as t:
  t=Path(t);w=t/'ws';w.mkdir();i=t/'inputs';i.mkdir();gen['generate'](i,False);v['stage'](w,o.write_pins)
  for f in i.glob('*.bin'):shutil.copyfile(f,w/f.name)
  a=P/'scalable-pruning-proof-context';subprocess.run([sys.executable,str(a/'materialize.py')],check=True,timeout=120)
  p=a/'archive-source.bin';assert sha(p.read_bytes())=='27a1673fe21f4bb2a01d1c04745a28d48737b0291a0ce3f47992eadd532c70a2';shutil.copyfile(p,w/p.name)
  cmd=[str(o.blood.resolve(strict=True)),'--db',str(t/'db')];checks=[]
  def step(args):
   r=subprocess.run(cmd+args,cwd=w,capture_output=True,text=True,timeout=600);out=(r.stdout+r.stderr).replace(str(w),'<fixture-workspace>').replace(str(t),'<temporary-test-root>');print(out.strip(),flush=True)
   assert r.returncode==0,(args,out);checks.append(dict(command=[x.replace(str(w),'<fixture-workspace>').replace(str(t),'<temporary-test-root>') for x in args],rc=r.returncode,output=out.strip()))
  step(['check','contract']);step(['lint','contract'])
  rogue=w/'probe';rogue.mkdir();manifest=w/'workspace.blood';text=manifest.read_text();manifest.write_text(text.replace('"contract"','"contract","probe"'))
  (rogue/'package.blood').write_text('Package{name:"kaspa_current_predecessor_external_probe",src:".",caps:[.Fs],deps:[Dep{name:"kaspa_tn10_current_pruning_predecessor_contract",caps:[.Fs]},Dep{name:"kaspa_scalable_pruning_proof_context",caps:[.Fs]}]}\n')
  probes=[
   ('forge_ordinary','pub fn fake(w:kaspa.scalable_proof.WireGeometry)->kaspa.tn10_pruning_predecessor.OrdinaryDefender{kaspa.tn10_pruning_predecessor.OrdinaryDefender{geometry:w,point:[],selected_tip:[]}}','privacy_violation'),
   ('read_genesis_base','pub fn fake(g:kaspa.tn10_pruning_predecessor.GenesisDefender)->kaspa.scalable_proof.CurrentBase{g.base.clone()}','sealed_field_read'),
   ('write_observation','pub fn fake(mut o:kaspa.tn10_pruning_predecessor.Observation,r:kaspa.tn10_pruning_predecessor.ObservationReport){o.r=r}','sealed_field_write'),
   ('archive_as_current','pub fn fake(g:kaspa.scalable_proof.ArchivedCompactProof,o:kaspa.tn10_pruning_predecessor.Observation,p:[u8]){kaspa.tn10_pruning_predecessor.requirements(p,o,.Some(g))}','type_mismatch')]
  for name,body,witness in probes:
   (rogue/'probe.blood').write_text('namespace external.forgery\n'+body+'\n')
   r=subprocess.run(cmd+['check','probe'],cwd=w,capture_output=True,text=True,timeout=180);out=(r.stdout+r.stderr).replace(str(w),'<fixture-workspace>').replace(str(t),'<temporary-test-root>')
   assert r.returncode!=0 and witness in out,(name,out)
   checks.append(dict(command=['external_privacy',name],rc=r.returncode,expected_denial=witness,output=out.strip()));print('external denial',name,flush=True)
  manifest.write_text(text);shutil.rmtree(rogue)
  step(['test','contract','--engine','vm','-k','pure','--timeout','180'])
  step(['test','contract','--engine','native','--release','--show-output','--timeout','300'])
  f=json.load(open(H/'FIXTURES.json'))
  out=dict(scope='Actual original archived public fixed-target header capture32/251, genuine isolated reference configured-genesis proof, and exact original compact archive MLS refusal. Current non-genesis local processing defender unavailable; no import or state writes.',
   compiler='Blood 0.0.22',source_manifest_sha256=sha((H/'SOURCE-SHA256.txt').read_bytes()),staged_manifest_sha256=sha((H/'STAGED-SHA256.txt').read_bytes()),fixture_manifest_sha256=sha((H/'FIXTURES.json').read_bytes()),checks=checks,
   cases=f['cases'],genuine_genesis_proof_levels=251,genesis_scope_only=True,actual_capture_fixed_target_counts=[32,251],ordinary_local_predecessor_available=False,
   current_point_proof_available=False,current_local_tip_status_authenticated=False,current_local_tip_work_authenticated=False,current_pruning_history_authenticated=False,
   trusted_data_available=False,staged_current_consensus=False,compact_archive_forward_refused=True,current_activation=False,state_write=False,live_peer_requests=False,
   negative_assertions=['missing actual original input','wrong source pin','32/251 current capture as processing history','missing current local proof','actual genesis substituted for observed non-genesis declared point','missing claimed current local tip','captured relay used as authenticated local tip','genesis proof/tip cannot issue ordinary defender','missing current challenger proof','genesis proof as current challenger','cropped proof with actual current fixed-target header fails genuine MLS geometry','original archive compact p402→602 cannot serve current defender'])
  o.receipt.write_text(json.dumps(out,indent=2)+'\n')
if __name__=='__main__':main()
