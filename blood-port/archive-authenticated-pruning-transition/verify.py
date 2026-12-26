"""Strict original source regen, isolated native offline type-state and
external semantic privacy denials. No sockets or actual archive state writer."""
from pathlib import Path
import argparse,hashlib,json,os,runpy,subprocess,sys,tempfile,shutil
H=Path(__file__).resolve().parent;sys.dont_write_bytecode=True
sha=lambda x:hashlib.sha256(x).hexdigest()
def main():
 a=argparse.ArgumentParser();a.add_argument('--blood',type=Path,required=True);a.add_argument('--write-pins',action='store_true');a.add_argument('--multi-input',type=Path);a.add_argument('--receipt',type=Path,required=True);o=a.parse_args()
 v=runpy.run_path(str(H/'stage.py'),run_name='transition_strict_stage');v['sources'](o.write_pins)
 with tempfile.TemporaryDirectory(prefix='blood-archive-transition-',dir=os.environ.get('TMPDIR')or H.parent.parent)as t:
  t=Path(t);w=t/'ws';w.mkdir();i=t/'inputs'
  args=[sys.executable,str(H/'generate.py'),'--emit',str(i)]
  if o.multi_input:args+=['--multi-input',str(o.multi_input)]
  subprocess.run(args,check=True,timeout=600);v['stage'](w,o.write_pins)
  for f in i.glob('*.bin'):shutil.copyfile(f,w/f.name)
  cmd=[str(o.blood.resolve(strict=True)),'--db',str(t/'db')];checks=[]
  def step(args):
   r=subprocess.run(cmd+args,cwd=w,capture_output=True,text=True,timeout=600);out=(r.stdout+r.stderr).replace(str(w),'<fixture-workspace>');print(out.strip(),flush=True)
   assert r.returncode==0,(args,out);checks.append(dict(command=args,rc=r.returncode,output=out.strip()))
  step(['check','transition']);step(['lint','transition'])
  rogue=w/'probe';rogue.mkdir();manifest=w/'workspace.blood';text=manifest.read_text();manifest.write_text(text.replace('"transition"','"transition","probe"'))
  (rogue/'package.blood').write_text('Package{name:"kaspa_transition_external_probe",src:".",caps:[.Fs],deps:[Dep{name:"kaspa_archive_pruning_transition",caps:[.Fs]}]}\n')
  probes=[('head_read','pub fn fake(h:kaspa.archive_pruning_transition.Head)->Vec<u8>{h.seal.clone()}','sealed_field_read'),
          ('head_write','pub fn fake(mut h:kaspa.archive_pruning_transition.Head){h.seal=[]}','sealed_field_write'),
          ('candidate_read','pub fn fake(c:kaspa.archive_pruning_transition.Candidate)->u64{c.p.row}','sealed_field_read'),
          ('transition_forge','pub fn fake(r:kaspa.archive_pruning_transition.Report,h:kaspa.archive_pruning_transition.Head)->kaspa.archive_pruning_transition.Transition{kaspa.archive_pruning_transition.Transition{report:r,next:h}}','privacy_violation')]
  for name,body,witness in probes:
   (rogue/'probe.blood').write_text('namespace external.forgery\n'+body+'\n')
   r=subprocess.run(cmd+['check','probe'],cwd=w,capture_output=True,text=True,timeout=180);out=r.stdout+r.stderr
   assert r.returncode!=0 and witness in out,(name,out)
   checks.append(dict(command=['external_privacy',name],rc=r.returncode,expected_denial=witness,output=out.strip()));print('external privacy refused',name,flush=True)
  manifest.write_text(text);shutil.rmtree(rogue)
  step(['test','transition','--engine','vm','-k','pure','--timeout','180'])
  step(['test','transition','--engine','native','--release','--show-output','--timeout','300'])
  d=json.load(open(H/'FIXTURES.json'));p=d['pins'];out=dict(scope='Exact original archival p402 predecessor point snapshot and actual previous p602 captured native wire native offline replay; positive archive-only lineage transition, no current authority/activation or persistence',compiler='Blood 0.0.22',source_manifest_sha256=sha((H/'SOURCE-SHA256.txt').read_bytes()),staged_manifest_sha256=sha((H/'STAGED-SHA256.txt').read_bytes()),fixture_manifest_sha256=sha((H/'FIXTURES.json').read_bytes()),checks=checks,
   original_header_authority_rows=1200,defender_point=402,defender_utxo_rows=587,defender_smt_lanes=2,challenger_point=602,challenger_utxo_rows=987,challenger_smt_lanes=2,actual_prior_p602_events_replayed=263,actual_prior_p402_smt_events_replayed=3,
   independent_comparison=d['comparison'],header_visibility_finality=d['header_finality'],transition=p['transition'],archival_head_before=p['head402'],archival_head_after=p['head602'],archival_transition_allowed=True,
   negative_assertions=['modified source bytes','modified predecessor bytes','candidate bytes as predecessor','modified candidate bytes','predecessor bytes as candidate','omitted intermediate pointed history','wrong reference relay','strict inferior reverse comparison','equal-work tie refuses superiority','missing predecessor','stale repeated advance','same-point proposal after advance','current adoption from old head','current adoption from new head','negative unsigned work subtraction'],
   current_activation=False,persistent_state_write=False,live_peer_requests=False,current_block_status=False,historical_peer_capture=False)
  o.receipt.write_text(json.dumps(out,indent=2)+'\n')
if __name__=='__main__':main()
