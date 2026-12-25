"""Actual native offline current-candidate postbody refusal against
exact persisted source, no candidate missing count invented."""
import argparse,hashlib,json,os,shutil,subprocess
from pathlib import Path
sha=lambda x:hashlib.sha256(x).hexdigest()
def run(src,exe,store,w):
 m=json.loads((src/'blood-port/tn10-public-capture24-adapter/fixture-manifest.json').read_text())
 o=json.loads((src/'blood-port/tn10-current-checkpoint-import-gate/oracle.json').read_text())['current'][0]
 roster=store/'split/consumer/expanded24.roster';rp=m['files'][roster.name]['sha256'];assert sha(roster.read_bytes())==rp
 def tree(p):return {x.name:sha(x.read_bytes())for x in p.glob('node-*')if x.is_file()}
 initial=tree(store);assert len(initial)==70;state=w/'state';state.mkdir();home=w/'home';home.mkdir()
 for x in store.glob('node-*'):
  if x.is_file():shutil.copy2(x,state/x.name)
 assert tree(state)==initial
 env={'PATH':os.environ['PATH'],'HOME':str(home),'XDG_CONFIG_HOME':str(home),'XDG_CACHE_HOME':str(home),'XDG_DATA_HOME':str(home),'LANG':'C','LC_ALL':'C'}
 cmd=[exe,'--offline-acquire',state/'node',roster,rp,'offline-postbody-current-review',m['reference_pin']]
 cases=[]
 def invoke(label,c,ok=False):
  p=subprocess.run(list(map(str,c)),cwd=home,env=env,capture_output=True,text=True,timeout=90)
  assert tree(state)==initial==tree(store) and not list(home.iterdir())
  if ok:
   assert p.returncode==0,(p.stdout,p.stderr)
   r=json.loads(p.stdout)
   assert r['event']=='offline-postbody-current-review'and r['target']==o['target'] and r['sourcePin']==o['source_pin']and r['generation']==o['generation']and r['catalog']==o['catalogue']and r['candidateReviewPin']==o['review_pin']
   assert r['candidateIsolatedBodyPresent'] and r['candidateBodyDigest']=='50bf0940b4ef9a90b88e6465994400ed512682257140d11dc8ba4fba1dc79473'
   assert r['directParents']==r['missingAuthenticatedOrphanParents']==o['missing_authenticated_direct'] and r['orphanParentPreflightBlocked']
   assert r['currentMissingBodyQueryRefused'] and r['currentMissingBodyCount'] is None and r['orphanRevalidationResults'] is None and r['currentBlocker']=='NeedCompletePeerProof'
   assert r['postTransferAuthorityRechecked'] and not any(r[k]for k in ('currentMissingBodyIndexAuthenticated','orphanExecutorAvailable','orphanQueueAuthority','orphanRevalidationAttempted','currentCompleteAllowed','currentAdmissionAllowed','stateImportAllowed','stateWritten','publicNetworkStarted','synced'))
   cases.append({'label':label,'receipt':r})
  else:
   assert p.returncode==2,(p.returncode,p.stdout,p.stderr)
   assert not p.stdout.strip(),p.stdout
   cases.append({'label':label,'refused':p.stderr.strip()})
 invoke('actual-current-isolated-body-not-current-complete',cmd,True)
 invoke('wrong-lookahead',cmd[:-1]+['0'*64])
 invoke('malformed-lookahead',cmd[:-1]+['gg'*32])
 bad=list(cmd);bad[4]='0'*64;invoke('wrong-roster-pin',bad)
 invoke('unexpected-extra-argument',cmd+['extra'])
 invoke('missing-lookahead',cmd[:-1])
 return {'binarySha256':sha(exe.read_bytes()),'cases':cases,'unchangedCurrentStateFiles':len(initial)}
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for n in ('source','binary','store','work','receipt'):p.add_argument(n,type=Path)
 a=p.parse_args();a.work.mkdir();r=run(a.source,a.binary,a.store,a.work);a.receipt.write_text(json.dumps(r,indent=2)+'\n');print(f"PASS {len(r['cases'])} native offline current refusal cases, 70 state files unchanged")
