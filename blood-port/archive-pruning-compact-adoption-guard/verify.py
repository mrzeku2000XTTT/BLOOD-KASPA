"""Exact replay of guard, including external compile privacy/type denials."""
from pathlib import Path
import argparse,hashlib,json,os,runpy,subprocess,sys,tempfile,shutil
H=Path(__file__).resolve().parent;sys.dont_write_bytecode=True
sha=lambda x:hashlib.sha256(x).hexdigest()
def main():
 a=argparse.ArgumentParser();a.add_argument('--blood',type=Path,required=True);a.add_argument('--write-pins',action='store_true');a.add_argument('--transition-input',type=Path);a.add_argument('--multi-input',type=Path);a.add_argument('--receipt',type=Path,required=True);o=a.parse_args()
 v=runpy.run_path(str(H/'stage.py'),run_name='guard_strict_stage');v['sources'](o.write_pins)
 with tempfile.TemporaryDirectory(prefix='blood-archive-guard-',dir=os.environ.get('TMPDIR')or H.parent.parent)as t:
  t=Path(t);w=t/'ws';w.mkdir();i=o.transition_input or t/'inputs';A=H.parent/'archive-authenticated-pruning-transition'
  if not o.transition_input:
   args=[sys.executable,str(A/'generate.py'),'--emit',str(i)]
   if o.multi_input:args+=['--multi-input',str(o.multi_input)]
   subprocess.run(args,check=True,timeout=600)
  v['stage'](w,o.write_pins)
  pins=json.load(open(A/'FIXTURES.json'))['pins']
  for f,k in [('archive.bin','source'),('defender.bin','defender_file'),('candidate.bin','candidate_file'),('def-context.bin','def_smt_context'),('cand-context.bin','cand_smt_context')]:
   data=(i/f).read_bytes();assert sha(data)==pins[k],f;(w/f).write_bytes(data)
  cmd=[str(o.blood.resolve(strict=True)),'--db',str(t/'db')];checks=[]
  def step(args):
   r=subprocess.run(cmd+args,cwd=w,capture_output=True,text=True,timeout=600);out=(r.stdout+r.stderr).replace(str(w),'<fixture-workspace>');print(out.strip(),flush=True)
   assert r.returncode==0,(args,out);checks.append(dict(command=args,rc=r.returncode,output=out.strip()))
  step(['check','guard']);step(['lint','guard'])
  rogue=w/'probe';rogue.mkdir();manifest=w/'workspace.blood';text=manifest.read_text();manifest.write_text(text.replace('"guard"','"guard","probe"'))
  (rogue/'package.blood').write_text('Package{name:"kaspa_compact_guard_external_probe",src:".",caps:[.Fs],deps:[Dep{name:"kaspa_archive_pruning_compact_adoption_guard",caps:[.Fs]}]}\n')
  probes=[
   ('compact_read','pub fn fake(h:kaspa.archive_pruning_guard.CompactDecision)->bool{h.r.compact_adoption_allowed}','sealed_field_read'),
   ('compact_forge','pub fn fake(r:kaspa.archive_pruning_guard.CompactReport)->kaspa.archive_pruning_guard.CompactDecision{kaspa.archive_pruning_guard.CompactDecision{r:r}}','privacy_violation'),
   ('local_forge','pub fn fake(r:kaspa.archive_pruning_guard.LocalReport)->kaspa.archive_pruning_guard.LocalProjectionReview{kaspa.archive_pruning_guard.LocalProjectionReview{r:r}}','privacy_violation'),
   ('scope_substitution','pub fn fake(r:kaspa.archive_pruning_guard.LocalProjectionReview){kaspa.archive_pruning_guard.request_compact_adoption(r)}','type_mismatch')]
  for name,body,witness in probes:
   (rogue/'probe.blood').write_text('namespace external.forgery\n'+body+'\n')
   r=subprocess.run(cmd+['check','probe'],cwd=w,capture_output=True,text=True,timeout=180);out=r.stdout+r.stderr
   assert r.returncode!=0 and witness in out,(name,out)
   checks.append(dict(command=['external_privacy',name],rc=r.returncode,expected_denial=witness,output=out.strip()));print('external denial',name,flush=True)
  manifest.write_text(text);shutil.rmtree(rogue)
  step(['test','guard','--engine','vm','-k','pure','--timeout','180'])
  step(['test','guard','--engine','native','--release','--show-output','--timeout','300'])
  d=json.load(open(H/'ORACLE.json'))
  out=dict(scope='Original compact p402→602 actual received/independently reconstructed wire rejected by exact compiled original Rust MLS comparison. Favorable full retained-source original archival projection is separate local evidence only, never a positive compact adoption. No current or state writes.',
   compiler='Blood 0.0.22',source_manifest_sha256=sha((H/'SOURCE-SHA256.txt').read_bytes()),staged_manifest_sha256=sha((H/'STAGED-SHA256.txt').read_bytes()),oracle_sha256=sha((H/'ORACLE.json').read_bytes()),checks=checks,
   original_rust_compact_comparison_sha256=d['compiled_original_comparison_sha256'],original_rust_compact_cases=d['comparisons'],actual_p602_compact_response_frames=256,
   reconstructed_original_p402_compact_response_frames=256,previous_actual_p602_transcript_total_events=263,local_full_projection_comparison=d['local_full_projection_comparison'],
   local_full_projection_transition=d['local_full_projection_transition'],local_full_projection_requires_original_authority=True,local_full_projection_can_override_compact=False,
   compact_forward_adoption=False,compact_reverse_adoption=False,current_activation=False,consensus_state_write=False,live_peer_requests=False,historical_peer_capture=False,
   negative_assertions=['altered actual challenger capture','swapped compact evidence files','missing original source','missing challenger bytes','missing original context for separate favorable local projection','missing original predecessor state','compact forward refusal before and after local full projection review','compact current refusal','local projection forbidden compact adoption','local projection forbidden current adoption'])
  o.receipt.write_text(json.dumps(out,indent=2)+'\n')
if __name__=='__main__':main()
