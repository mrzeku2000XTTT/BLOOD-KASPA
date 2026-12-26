"""Fresh isolated native processes, exact previous compact/native stores,
independent expected pins; prove no persistent writes or current activation."""
from pathlib import Path
import argparse,hashlib,json,os,runpy,shutil,stat,subprocess,sys,tempfile
H=Path(__file__).resolve().parent;sys.dont_write_bytecode=True
sha=lambda b:hashlib.sha256(b).hexdigest()
def tree(d):
 r={}
 for f in sorted(d.iterdir()):
  assert f.is_file() and stat.S_ISREG(f.lstat().st_mode),f.name
  r[f.name]=sha(f.read_bytes())
 return r
def main():
 a=argparse.ArgumentParser();a.add_argument('--binary',type=Path,required=True);a.add_argument('--compact-prefix',type=Path,required=True);a.add_argument('--native-prefix',type=Path,required=True);a.add_argument('--roster',type=Path,required=True);a.add_argument('--receipt',type=Path,required=True);z=a.parse_args()
 f=json.load(open(H/'FIXTURES.json'));old=f['compact_final'];observed=f['exact_observed_contract'];rp=f['reference_pin'];roster_sha=f['roster_sha256'];digest=old['compact_digest']
 origin=z.compact_prefix.parent;native_origin=z.native_prefix.parent;assert origin!=native_origin
 orig=tree(origin);assert orig==f['compact_files'];nat=tree(native_origin);assert len(nat)==151
 assert sha(z.roster.read_bytes())==roster_sha
 ex=z.binary.resolve(strict=True)
 with tempfile.TemporaryDirectory(prefix='blood-pruning-readiness-run-',dir=os.environ.get('TMPDIR')or H.parent.parent)as t:
  t=Path(t);d=t/'compact';shutil.copytree(origin,d);n=t/'native';shutil.copytree(native_origin,n)
  prefix=d/z.compact_prefix.name;nprefix=n/z.native_prefix.name;roster=t/'roster';shutil.copyfile(z.roster,roster)
  runpy.run_path(str(H/'generate.py'),run_name='exact_readiness_inputs')['gen'](t)
  cap=t/'genesis-capture.bin';assert sha(cap.read_bytes())==f['genesis_capture_sha256']
  # Every subprocess runs independently against same exact store copies;
  # no existing file mutation or new namespace/data file allowed.
  checks=[]
  def run(label,mode,args=(),bad=None,expected=digest,ref=rp,roster_hash=roster_sha):
   before=tree(d);before_n=tree(n)
   cmd=[str(ex),'--offline-acquire',str(prefix),str(roster),str(roster_hash),mode,str(ref),str(expected)]+list(map(str,args))
   r=subprocess.run(cmd,capture_output=True,text=True,timeout=420)
   err=r.stderr.strip().replace(str(t),'<fixture-root>').replace(str(ex),'<native-binary>')
   assert tree(d)==before and tree(n)==before_n,(label,'mutated source')
   if bad is not None:
    assert r.returncode==2 and bad in err,(label,r.returncode,r.stdout,err)
    checks.append(dict(case=label,rc=r.returncode,expected_refusal=bad,stderr=err,storage_unchanged=True));print('native refusal',label,err,flush=True);return
   assert r.returncode==0,(label,r.returncode,r.stdout,err)
   v=json.loads(r.stdout);checks.append(dict(case=label,rc=r.returncode,result=v,storage_unchanged=True));print('native positive',label,v.get('mode',v.get('event')),flush=True);return v
  def assert_result(v,local):
   assert v['mode']=='offline-compact-pruning-readiness'
   for k,q in [('compactDigest','compact_digest'),('originalGeneration','generation'),('catalogue','catalogue'),('sourcePin','source'),('target','target'),('checkpoint','checkpoint'),('visibleHeaders','visible'),('evidenceObjects','evidence'),('isolatedBodies','isolated'),('inputReferences','input_refs')]:assert v[k]==old[q],(k,v[k],old[q])
   for k,q in [('observedDeclaredPruning','declared_pruning'),('observedClaimedRelayWork','relay_work_be')]:assert v[k]==observed[q],(k,v[k],observed[q])
   for k,q in [('missingDirectIds','missing_direct'),('missingHigherIds','missing_higher'),('missingPointIds','missing_points')]:assert sorted(v[k])==observed[q],(k,v[k],observed[q])
   assert v['firstRefusal']=='MissingLocalProof' and v['fixedDeclaredTargetVerified'] is True
   assert len(v['missingEvidence'])==12 and {'MissingLocalProof','MissingCurrentPredecessorAuthority','MissingPoint','MissingLocalSelectedTipStatus','MissingUtxoSmtAuthority'}<=set(v['missingEvidence'])
   assert not any(v[k]for k in ('observedBundleIsPruningProof','observedPointHeaderPresent','observedRelayStatusAuthenticated','compactLifecycleAttached','currentPredecessorAuthenticated','currentAdoptionAllowed','currentImportAllowed','activeStateWriteAllowed','networkStarted','synced'))
   if local:
    l=v['localGenesis'];oldg=f['native_state_readiness']['localGenesis']
    assert l['point']==oldg['genesisId'] and l['localUtxoRoot']==oldg['root'] and l['localUtxoRows']==0 and l['proofLevels']==251
    assert l['isolatedPreviousProofReauthenticated']and l['distinctNativeLocalGenesisVerified']and l['localDefenderAuthenticated']and not l['ordinaryPredecessorAvailable']and not l['currentAdoptionAllowed']
    assert l['sourcePin']=='e2aa81b4549984882dfd155288aa694e11b5ea4cfb0954919f9394c07960ed5c' and l['proofDigest']=='b3763bd33e80199aaececdb4ba05ca73b7f721068bd1d39961ef798e29be7ca5'
    assert l['nativePruningHistoryRefusal']=='MissingPoint' and l['nativePersistenceRefusal']=='UnadoptedPruning'
    assert v['roleRefusals']==dict(genesisProofAsObservedNonGenesis='WrongPoint',absentLocalTip='MissingLocalSelectedTip',observedRelayAsLocalTip='WrongRole',claimedGenesisAsOrdinaryTip='MissingLocalTipStatus',genesisProofAsCurrentChallenger='WrongPoint',noChallengerProof='MissingChallengerProof')
   else:assert v['localGenesis'] is None and v['roleRefusals'] is None
  v=run('compact-only','compact-pruning-readiness');assert_result(v,False)
  w=run('distinct-real-local-genesis','compact-pruning-readiness',(nprefix,cap,sha(cap.read_bytes())));assert_result(w,True)
  assert run('repeat-cold-compact','compact-pruning-readiness')==v
  assert run('repeat-cold-local','compact-pruning-readiness',(nprefix,cap,sha(cap.read_bytes())))==w
  run('wrong-active-pin','compact-pruning-readiness',bad='CompactReadinessExpectedGeneration',expected='00'*32)
  run('wrong-reference-pin','compact-pruning-readiness',bad='CompactReadinessOpen',ref='00'*32)
  run('wrong-roster-pin','compact-pruning-readiness',bad='CompactReadinessRuntimeSource',roster_hash='00'*32)
  run('same-prefix-not-native','compact-pruning-readiness',(prefix,cap,sha(cap.read_bytes())),bad='CompactReadinessSeparateNativeRequired')
  run('missing-distinct-native','compact-pruning-readiness',(t/'absent',cap,sha(cap.read_bytes())),bad='CompactReadinessDistinctNativeState')
  run('wrong-genesis-proof-pin','compact-pruning-readiness',(nprefix,cap,'00'*32),bad='CompactReadinessGenesisCapturePin')
  corrupt=t/'corrupt-genesis';raw=bytearray(cap.read_bytes());raw[-1]^=1;corrupt.write_bytes(raw)
  run('changed-genesis-proof','compact-pruning-readiness',(nprefix,corrupt,sha(cap.read_bytes())),bad='CompactReadinessGenesisCaptureRead')
  run('adopt-compact-only','compact-pruning-adopt',bad='MissingCurrentPredecessorAuthority')
  run('adopt-with-genesis','compact-pruning-adopt',(nprefix,cap,sha(cap.read_bytes())),bad='MissingCurrentPredecessorAuthority')
  obj=next(d.glob('window-compact-object-*'));raw=obj.read_bytes();wrong=bytearray(raw);wrong[-1]^=1;obj.write_bytes(wrong)
  run('corrupt-physical-compact-object','compact-pruning-readiness',bad='CompactReadinessOpen');obj.write_bytes(raw)
  assert tree(d)==orig and tree(n)==nat and tree(origin)==orig and tree(native_origin)==nat
  assert not any('lifecycle' in k or k.endswith('-genesis') for k in tree(d))
  out=dict(scope='Existing exact original compact physical 32-header/78 evidence store, fresh native read-only readiness, separate genuine local native configured-genesis fixture and prior actual isolated wire proof, no current adoption or writes.',compiler='Blood 0.0.22',compact_files_unchanged=len(orig),distinct_native_files_unchanged=len(nat),actual_compact_source_original=True,current_adoption=False,live_peer_requests=False,native_process_checks=checks,positive_processes=4,negative_processes=len(checks)-4,binary_sha256=sha(ex.read_bytes()),fixture_manifest_sha256=sha((H/'FIXTURES.json').read_bytes()),native_file_pins=nat)
  z.receipt.write_text(json.dumps(out,indent=2,sort_keys=True)+'\n')
if __name__=='__main__':main()
