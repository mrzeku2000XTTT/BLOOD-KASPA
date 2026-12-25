"""Recovery-only source overlay. The exact prior body source ledger
must match. The postbody flow and generation gate are exact recovered
production sources. A reconstructed generation command must be independently
pinned and rebuilt, never represented as the old verified ledger."""
import argparse,hashlib,json,re,shutil,sys
from pathlib import Path
H=Path(__file__).resolve().parent;P=H.parent
BASE='f3f790eaae7f828500e7cdd243b2a3f0ddc5e2cad77802fd27f96726a872c1d8'
ORIGINAL='5de47054075c3f34e274c80d34573c0da0aed6e9235013d462b55f95a541433b'
ORIGINAL_COMMAND='f0b62d054f22400f30fffa67405d6de5bef0b3535359c7b2c47b4b61e2535367'
PINS={'next-tn10-ibd-post-body-flow/flow.blood':'d88493190237034155bc2ec6525ceb42c0a2ef3ad4e506e52c9f51f27548f385',
      'next-tn10-ibd-post-body-flow/package.blood':'a50cfae5afc5461cf15cf182f2436b4846ec24c2ef169544f16312ad5cb73693',
      'next-tn10-postbody-generation-gate/gate.blood':'173942feb4fdce4d9a9a6210f3b3a92477340d656e27b2e4194c89b4405d3601',
      'next-tn10-postbody-generation-gate/package.blood':'7dc6f98d04271f35b3109434c1212531849d593febeef523a23da83ad2f0f237'}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def ledger(w):return hashlib.sha256(''.join(f'{sha(p)}  {p.relative_to(w)}\n'for p in sorted(w.rglob('*'))if p.is_file()and not any(q.startswith('.')or q=='__pycache__'for q in p.relative_to(w).parts)).encode()).hexdigest()
def replace(p,a,b):
 t=p.read_text();assert t.count(a)==1,(str(p),a);p.write_text(t.replace(a,b))
def install(ws,storage_dir,command_sha):
 assert ledger(ws)==BASE
 pins=dict(PINS);pins['next-tn10-postbody-generation-gate/command.blood']=command_sha
 for n,x in pins.items():
  path=(storage_dir/Path(n).name) if n.startswith('next-tn10-postbody-generation-gate/') else P/n
  assert sha(path)==x,n
 assert sha(H/'current_guard.blood')=='99915e9699586bb0bbf30b6c8b4e4748354a2b1ae9e304f121c8ad57228ce4d9'
 assert sha(H/'postbody_progression.blood')=='0298d8924ba3ce327ea673d1b190e42ba91d4cc4d5df25045490b4b9c3ecec72'
 ac=ws/'native-acquire'
 prior={str(f.relative_to(ws)):sha(f) for f in sorted(ws.rglob('*.blood'))}
 d=ws/'ibd-postbody-flow';d.mkdir()
 for n in ('flow.blood','package.blood'):shutil.copyfile(P/'next-tn10-ibd-post-body-flow'/n,d/n)
 e=ws/'postbody-generation';e.mkdir()
 for n in ('gate.blood','package.blood'):shutil.copyfile(storage_dir/n,e/n)
 shutil.copyfile(storage_dir/'command.blood',ac/'generation_audit_command.blood')
 for n in ('current_guard.blood','postbody_progression.blood'):shutil.copyfile(H/n,ac/n)
 replace(ac/'package.blood','deps:[','deps:[Dep{name:"kaspa_tn10_postbody_generation_gate",caps:[.Fs]},Dep{name:"kaspa_tn10_ibd_post_body_flow",caps:[.Fs]},')
 f=ws/'native-node/unified_entry.blood';needle='if cmd==.Some("offline-body-replay-review"){return kaspa.tn10_native_acquisition.offline_body_replay_review_command()}'
 replace(f,needle,needle+'\n   if cmd==.Some("loopback-postbody-diagnostic"){return kaspa.tn10_native_acquisition.loopback_postbody_diagnostic_command()}\n   if cmd==.Some("offline-postbody-current-review"){return kaspa.tn10_native_acquisition.offline_postbody_current_review_command()}\n   if cmd==.Some("offline-postbody-generation-review"){return kaspa.tn10_native_acquisition.offline_postbody_generation_command()}')
 replace(f,' offline-body-replay-review LOOKAHEAD_PIN FRAME_BUNDLE SHA',' offline-body-replay-review LOOKAHEAD_PIN FRAME_BUNDLE SHA\\n--offline-acquire PREFIX ROSTER SHA loopback-postbody-diagnostic LOOKAHEAD_PIN PORT --genesis-diagnostic-only\\n--offline-acquire PREFIX ROSTER SHA offline-postbody-current-review LOOKAHEAD_PIN\\n--offline-acquire PREFIX ROSTER SHA offline-postbody-generation-review SOURCE H PIN S PIN R PIN O PIN [recover CP WAL|alternate STAGE PREFIX]')
 w=ws/'workspace.blood';q=re.search(r'members:\s*(\[[^\]]*\])\s*,\s*toolchain:',w.read_text());assert q
 members=json.loads(q[1]);assert 'ibd-postbody-flow'not in members;members+=['ibd-postbody-flow','postbody-generation']
 w.write_text('Workspace { members: '+json.dumps(sorted(members))+', toolchain: "0.0.22" }\n')
 modified=[n for n,x in prior.items()if sha(ws/n)!=x]
 assert sorted(modified)==['native-acquire/package.blood','native-node/unified_entry.blood','workspace.blood'],modified
 final=ledger(ws)
 if command_sha==ORIGINAL_COMMAND:assert final==ORIGINAL,"Recovered original command but whole ledger differs"
 return dict(base_source_ledger=BASE,combined_source_ledger=final,original_postbody_ledger=ORIGINAL,exact_original_source_recovered=final==ORIGINAL,pinned_inputs=pins,prior_files_unchanged=len(prior)-len(modified),existing_modified=modified,fresh_runtime_verification_required=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('prior',type=Path);p.add_argument('out',type=Path);p.add_argument('--storage-dir',type=Path,required=True);p.add_argument('--storage-command-sha',required=True)
 a=p.parse_args();sys.dont_write_bytecode=True
 assert re.fullmatch('[0-9a-f]{64}',a.storage_command_sha)
 assert ledger(a.prior)==BASE;shutil.copytree(a.prior,a.out,ignore=shutil.ignore_patterns('.blood','.git','__pycache__','*.pyc'))
 r=install(a.out,a.storage_dir,a.storage_command_sha);assert ledger(a.prior)==BASE;print(json.dumps(r,indent=2))
