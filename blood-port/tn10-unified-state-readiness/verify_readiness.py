#!/usr/bin/env python3
"""Read-only native readiness on exact independent actual 24/32 stores;
never mutate original test artifacts. Checks exact prior storage oracle."""
from pathlib import Path
import argparse,json,hashlib,subprocess,shutil
H=Path(__file__).resolve().parent;P=H.parent;I=P/'tn10-current-checkpoint-import-gate';G=P/'pruning-trusted-history-gate'
sha=lambda b:hashlib.sha256(b).hexdigest()
ORACLE=json.load(open(I/'oracle.json'));GEN=json.load(open(G/'source-receipt.json'))
def verify_report(x,profile=None):
 assert x['event']=='state-readiness' and not x['currentImportAllowed'] and not x['activeStateWriteAllowed']
 l=x['localGenesis'];g=ORACLE['local']
 for a,b in [('genesisId','genesis'),('root','root'),('localGenesisReviewPin','review_pin'),('fullWindowPin','full_window_pin'),('genesisWindowPin','genesis_window_pin'),('artifactPin','artifact_pin')]:assert l[a]==g[b],(a,l[a],g[b])
 assert l['separatePruningGenesisPin']==GEN['genesis_pin'] and l['historicalPruningThreshold']==432000 and l['rowCount']==0 and l['configuredLocalGenesisVerified'] and l['existingStateAlreadyKnown'] and l['reviewOnly'] and not l['writeAllowed']
 if profile is None:assert x['current'] is None;return
 e=next(q for q in ORACLE['current']if q['profile']==profile);c=x['current']
 for a,b in [('reviewPin','review_pin'),('sourcePin','source_pin'),('generation','generation'),('catalogue','catalogue'),('checkpointPin','checkpoint_pin'),('target','target'),('declaredPruningPoint','declared_pruning'),('declaredAcceptedPastRoot','declared_accepted_past_root'),('declaredSequence','declared_sequence'),('visibleCount','visible_count'),('evidenceCount','evidence_count'),('inputReferences','input_refs'),('bodyIsolated','body_isolated'),('missingAuthenticatedDirect','missing_authenticated_direct'),('pruningHeaderInSource','pruning_header_in_source')]:
  assert c[a]==e[b],(a,c[a],e[b])
 assert c['fullWindowRefusal']=='MissingCurrentPredecessorAuthority' and c['pruningHistoryRefusal']=='MissingPoint' and c['persistenceRefusal']=='UnadoptedPruning'
 assert c['emptyAcceptedPastRejected'] and c['actualFixedProof'] and c['persistedCandidateOnly']
 assert not any(c[k]for k in ['processingPruningAuthenticated','predecessorAuthenticated','activationAuthenticated','daaAuthenticated','medianAuthenticated','acceptedPastAuthenticated','pruningStateAuthenticated','currentImportAllowed','activeStateWriteAllowed'])
 assert 'RootAuthenticatedAcceptedPastUtxos' in c['writeBarriers'] and 'DurableCurrentTn10Authority' in c['writeBarriers'] and 'AdoptedProcessingPruning' in c['writeBarriers']
def run(exe,work,caps):
 work.mkdir(parents=True,exist_ok=True);results=[]
 def copy_store(source,dest):
  dest.mkdir()
  for f in source.glob('node-*'):
   if f.is_file():shutil.copy2(f,dest/f.name)
  return dest/'node'
 def test(prefix,roster,pin,ref,profile):
  def tree():return {p.name:sha(p.read_bytes())for p in prefix.parent.glob(prefix.name+'-*')if p.is_file()}
  def call(*args,deny=False):
   before=tree();z=subprocess.run([str(exe),'--offline-acquire',str(prefix),str(roster),pin,*map(str,args)],capture_output=True,text=True,timeout=300)
   if deny:
    assert z.returncode==2 and tree()==before,(z.returncode,z.stdout,z.stderr);return
   assert z.returncode==0,(z.returncode,z.stdout,z.stderr)
   assert tree()==before
   return json.loads(z.stdout)
  before=tree()
  x=call('state-readiness',ref);verify_report(x,profile)
  call('state-readiness','00'*32,deny=True)
  assert tree()==before
  # Tampered isolated local genesis image must refuse; restore only own copy.
  f=Path(str(prefix)+'-genesis');raw=f.read_bytes();bad=bytearray(raw);bad[9]^=1;f.write_bytes(bad)
  call('state-readiness',ref,deny=True);f.write_bytes(raw);assert tree()==before
  results.append(dict(profile=profile,files=len(before),report=x,read_only_unchanged=True,wrong_pin_and_local_genesis_tamper_refused=True))
  print('PASS actual native read-only state readiness profile',profile,'files unchanged',len(before),flush=True)
 for profile,source in caps:
  m=json.load(open(P/f'tn10-public-capture{profile}-adapter/fixture-manifest.json'))
  name=f'expanded{profile}.roster';roster=source/'split'/'consumer'/name;pin=m['files'][name]['sha256']
  assert sha(roster.read_bytes())==pin
  dest=work/f'copied-{profile}';prefix=copy_store(source,dest)
  assert list(dest.glob('node-*'))
  test(prefix,roster,pin,m['reference_pin'],profile)
 # Actual configured local genesis only, not current imported checkpoint.
 profile,source=caps[0];m=json.load(open(P/f'tn10-public-capture{profile}-adapter/fixture-manifest.json'));name=f'expanded{profile}.roster'
 roster=source/'split'/'consumer'/name;pin=m['files'][name]['sha256'];dest=work/'local-genesis';dest.mkdir();prefix=dest/'node'
 z=subprocess.run([str(exe),'--offline-acquire',str(prefix),str(roster),pin,'init'],capture_output=True,text=True,timeout=240);assert z.returncode==0,(z.returncode,z.stderr)
 test(prefix,roster,pin,m['reference_pin'],None)
 (work/'readiness-receipt.json').write_text(json.dumps(dict(scope='actual local genesis positive review and current history/state negative import gate, no active state writes',binary_sha256=sha(exe.read_bytes()),storage_oracle_sha256=sha((I/'oracle.json').read_bytes()),pruning_oracle_sha256=sha((G/'source-receipt.json').read_bytes()),reports=results),indent=2)+'\n')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('binary',type=Path);p.add_argument('workspace',type=Path);p.add_argument('--capture24',type=Path,required=True);p.add_argument('--capture32',type=Path,required=True);a=p.parse_args();run(a.binary,a.workspace,[(24,a.capture24),(32,a.capture32)])
