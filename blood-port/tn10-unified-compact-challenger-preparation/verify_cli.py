"""Actual native fresh processes in private network/PID namespaces.
Same exact physical candidate and local genesis evidence stores read only."""
from pathlib import Path
import argparse,hashlib,json,os,runpy,shutil,stat,subprocess,sys,tempfile
H=Path(__file__).resolve().parent;P=H.parent;sys.dont_write_bytecode=True
sha=lambda b:hashlib.sha256(b).hexdigest()
def tree(p):
 r={}
 for x in sorted(p.iterdir()):
  assert stat.S_ISREG(x.lstat().st_mode),x.name;r[x.name]=sha(x.read_bytes())
 return r
def run():
 a=argparse.ArgumentParser();a.add_argument('--binary',type=Path,required=True);a.add_argument('--compact-prefix',type=Path,required=True);a.add_argument('--native-prefix',type=Path,required=True);a.add_argument('--roster',type=Path,required=True);a.add_argument('--receipt',type=Path,required=True);a.add_argument('--plan',type=Path,required=True);z=a.parse_args()
 f=json.load(open(H/'FIXTURES.json'));old=f['compact_final'];stem=f['plan_binding'];cases=f['cases'];prior=json.load(open(P/'tn10-unified-compact-pruning-readiness/VERIFICATION.json'))
 origin=z.compact_prefix.parent;native_origin=z.native_prefix.parent;assert origin!=native_origin
 orig=tree(origin);nat=tree(native_origin);assert orig==f['compact_files'];assert nat==prior['native_file_pins']
 assert sha(z.roster.read_bytes())==f['roster_sha256'];ex=z.binary.resolve(strict=True);opts=['unshare','--user','--map-root-user','--net','--pid','--fork','--kill-child=KILL']
 with tempfile.TemporaryDirectory(prefix='blood-compact-challenger-run-',dir=os.environ.get('TMPDIR')or H.parent.parent)as t:
  t=Path(t);d=t/'compact';shutil.copytree(origin,d);n=t/'native';shutil.copytree(native_origin,n)
  prefix=d/z.compact_prefix.name;nprefix=n/z.native_prefix.name;roster=t/'roster';shutil.copyfile(z.roster,roster)
  runpy.run_path(str(H/'generate.py'),run_name='challenger_inputs')['gen'](t,False)
  cap=t/'genesis-capture.bin';gp=sha(cap.read_bytes());assert gp==f['genesis_capture_sha256']
  checks=[]
  def command(label,route=924,bad=None,expected=old['compact_digest'],ref=f['reference_pin'],roster_hash=f['roster_sha256'],native=nprefix,capture=cap,cap_pin=gp):
   before=tree(d);before_n=tree(n)
   cmd=opts+[str(ex),'--offline-acquire',str(prefix),str(roster),str(roster_hash),'compact-challenger-plan',str(ref),str(expected),str(native),str(capture),str(cap_pin),str(route)]
   r=subprocess.run(cmd,capture_output=True,text=True,timeout=420)
   err=r.stderr.strip().replace(str(t),'<fixture-root>').replace(str(ex),'<native-binary>')
   assert tree(d)==before and tree(n)==before_n,(label,'mutated fixture')
   if bad:
    assert r.returncode==2 and bad in err,(label,r.returncode,r.stdout,err)
    checks.append(dict(case=label,rc=r.returncode,expected_refusal=bad,stderr=err,unchanged=True));print('native isolated refusal',label,err,flush=True);return
   assert r.returncode==0,(label,r.returncode,r.stdout,err)
   v=json.loads(r.stdout);checks.append(dict(case=label,rc=0,result=v,unchanged=True));print('native isolated prepared',label,v['planPin'],flush=True);return v
  def check(v,expected):
   assert v['mode']=='offline-current-challenger-preparation'
   for k,q in [('compactDigest','compact_digest'),('generation','generation'),('catalogue','catalogue'),('checkpoint','checkpoint')]:assert v[k]==old[q],k
   for k,q in [('sourcePin','observed_source'),('visibleHeaders','observed_rows'),('targetRelay','relay_id'),('claimedRelayWork','claimed_relay_work'),('relayBlueScore','relay_score'),
     ('relayDaaScore','relay_daa'),('pointHint','point_hint'),('localGenesis','local_genesis'),('localGenesisSource','local_genesis_source'),('localProofDigest','local_proof_digest'),('localRootPin','local_root_pin'),('priorObservedRouteHighWater','prior_high_water'),
     ('missingDirectIds','missing_direct'),('missingHigherIds','missing_higher'),('missingPointIds','missing_points')]:assert v[k]==stem[q],(k,v[k],stem[q])
   assert v['planPin']==expected['plan_pin'] and v['proofRequestExampleHex']==expected['wire_hex'] and v['proofRequestExampleSha256']==expected['wire_sha256']
   assert v['proposedProofRoute']==expected['proposed_route']>v['priorObservedRouteHighWater'] and v['proofRequestField']==48 and v['proofLevels']==251
   assert v['maxProofUniqueLaboratory']==4096 and v['maxProofReferencesLaboratory']==65536 and v['maxProofWireBytesLaboratory']==67108864
   assert v['localGenesisDefenderAuthenticated'] is True
   assert all(v[k] is None for k in ('currentPointUtxoCommitment','currentPointSequenceCommitment','currentParentSequenceCommitment','currentShortcut'))
   assert all(v[k] is False for k in ('pointHeaderInObservation','pointAuthenticated','proofPointBound','claimedRelayWorkAuthenticated','peerNegotiated','routeReserved','actualProofAvailable','completeTrustedMetadataAvailable','downstreamRequestPayloadsIssued','transmissionAllowed','currentAdoptionAllowed','currentImportAllowed','activeStateWriteAllowed','networkStarted','synced'))
   assert v['missingActualProofRefusal']=='MissingActualProof' and v['genesisAsChallengerRefusal']=='WrongPoint' and v['transportRefusal']=='TransportForbidden' and v['adoptionRefusal']=='AdoptionForbidden'
   assert len(v['steps'])==9
   for i,(s,e) in enumerate(zip(v['steps'],f['phases'])):
    assert s['phase']==i and [s['label'],s['requestField'],s['responseFields'],s['nextField']]==e,(i,s,e)
    assert not s['ready'] and not s['transmissionAllowed'] and s['required'] and s['requestExampleOnly']==(i==1)
  v=command('provisional-route924');check(v,cases[0])
  w=command('provisional-route925',925);check(w,cases[1]);assert v['planPin']!=w['planPin']
  assert command('repeat-cold-route924')==v
  command('zero-proposed-route',0,bad='ChallengerProposedRouteNotAboveHighWater')
  command('same-retired-route',923,bad='ChallengerProposedRouteNotAboveHighWater')
  command('older-route',922,bad='ChallengerProposedRouteNotAboveHighWater')
  command('wrong-active-digest',expected='00'*32,bad='ChallengerExpectedGeneration')
  command('wrong-reference',ref='00'*32,bad='ChallengerDistinctNativeState')
  command('wrong-roster',roster_hash='00'*32,bad='ChallengerRuntimeSource')
  command('same-prefix',native=prefix,bad='ChallengerSeparateNativeRequired')
  command('missing-local-native',native=t/'absent',bad='ChallengerDistinctNativeState')
  command('wrong-genesis-pin',cap_pin='00'*32,bad='ChallengerGenesisCapturePin')
  bad=t/'damaged-capture';raw=bytearray(cap.read_bytes());raw[-1]^=1;bad.write_bytes(raw)
  command('changed-genesis-capture',capture=bad,bad='ChallengerGenesisCaptureRead')
  obj=next(d.glob('window-compact-object-*'));raw=obj.read_bytes();b=bytearray(raw);b[-1]^=1;obj.write_bytes(b)
  command('changed-compact-object',bad='ChallengerCompactOpen');obj.write_bytes(raw)
  assert tree(d)==orig and tree(n)==nat and tree(origin)==orig and tree(native_origin)==nat
  assert not any('lifecycle' in k or k.endswith('-genesis')for k in tree(d))
  z.plan.write_text(json.dumps(v,indent=2,sort_keys=True)+'\n')
  result=dict(scope='Actual native current challenger preparation from exact physical compact32 and distinct current evidence/local configured genesis only. Existing actual previous isolated genesis proof reverified; proof request bytes offline example only, no downstream payloads or transmission.',
   compiler='Blood 0.0.22',compact_files_unchanged=len(orig),distinct_native_files_unchanged=len(nat),network_and_pid_namespace_per_process=True,current_adoption=False,network_sent=False,
   actual_native_process_checks=checks,positive_processes=3,negative_processes=len(checks)-3,source_manifest_sha256=sha((H/'SOURCE-SHA256.txt').read_bytes()),staged_manifest_sha256=sha((H/'STAGED-SHA256.txt').read_bytes()),
   binary_sha256=sha(ex.read_bytes()),fixture_manifest_sha256=sha((H/'FIXTURES.json').read_bytes()),actual_plan_sha256=sha(z.plan.read_bytes()),actual_plan_pin=v['planPin'])
  z.receipt.write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
if __name__=='__main__':run()
