"""Actual offline candidate relay replay compared to original persisted body
and independently reconstructed protobuf. Valid claimed genesis witness
never authenticates ancestry, no actual INV or locator traffic."""
import argparse,hashlib,json,os,shutil,subprocess
from pathlib import Path
sha=lambda b:hashlib.sha256(b).hexdigest()
def run(src,exe,store,fixtures,w):
 m=json.loads((src/'blood-port/tn10-public-capture24-adapter/fixture-manifest.json').read_text())
 o=json.loads((src/'blood-port/tn10-current-checkpoint-import-gate/oracle.json').read_text())['current'][0]
 fx=json.loads((fixtures/'manifest.json').read_text());roster=store/'split/consumer/expanded24.roster';rp=m['files'][roster.name]['sha256'];assert sha(roster.read_bytes())==rp
 def tree(p):return {x.name:sha(x.read_bytes())for x in p.glob('node-*')if x.is_file()}
 initial=tree(store);assert len(initial)==70;state=w/'state';state.mkdir();home=w/'home';home.mkdir()
 for x in store.glob('node-*'):
  if x.is_file():shutil.copy2(x,state/x.name)
 assert tree(state)==initial
 env={'PATH':os.environ['PATH'],'HOME':str(home),'XDG_CONFIG_HOME':str(home),'XDG_CACHE_HOME':str(home),'XDG_DATA_HOME':str(home),'LANG':'C','LC_ALL':'C'}
 base=[exe,'--offline-acquire',state/'node',roster,rp,'offline-relay-replay-review',m['reference_pin']]
 cases=[]
 def invoke(label,pin=None,bundle=None,positive=False,cmd_override=None):
  if bundle is None:bundle=fixtures/(label+'.bin')
  if pin is None:pin=sha(bundle.read_bytes())
  cmd=base+[bundle,pin]if cmd_override is None else cmd_override
  r=subprocess.run(list(map(str,cmd)),cwd=home,env=env,capture_output=True,text=True,timeout=90)
  assert tree(state)==initial==tree(store) and not list(home.iterdir())
  if positive:
   assert r.returncode==0,(r.returncode,r.stdout,r.stderr);v=json.loads(r.stdout);b=fx['bodyInfo'];vec=fx['vectors'][label]
   assert v['event']=='offline-reconstructed-relay-replay-review'and v['target']==o['target']and v['generation']==o['generation']and v['catalog']==o['catalogue']and v['sourcePin']==o['source_pin']and v['candidateReviewPin']==o['review_pin']
   assert v['wireBundlePin']==vec['sha256'] and v['relayRoute']==fx['route'] and v['frameCount']==5
   assert [v[k]for k in ('invSha256','relayRequestSha256','relayResponseSha256','orphanLocatorRequestSha256','orphanLocatorResponseSha256')]==vec['frameHashes']
   assert v['bodyMerkleRoot']==b['root'] and v['bodyDigest']==b['digest'] and v['txIds']==b['txIds'] and v['fullHashes']==b['fullHashes'] and v['transactionCount']==b['txCount']
   assert v['locatorHashes']==vec['locatorHashes'] and v['candidateIsolatedBodyPresent'] and v['orphanParentPreflightBlocked'] and v['currentMissingBodyCount'] is None and v['orphanRevalidationResults'] is None
   label2='AuthenticatedGenesisWitness'if label=='fabricated-genesis-claim'else'NoAuthenticatedBody'
   assert v['locatorResult']==label2 and v['matchedAuthenticatedBody']==(fx['genesis']if label=='fabricated-genesis-claim'else None)
   assert v['postTransferAuthorityRechecked'] and not any(v[k]for k in ('actualObservedNetworkTranscript','currentRelayRequestAllowed','currentRelayBodyAccepted','peerAncestryAuthenticated','independentMissingParentsAuthenticated','orphanInsertAllowed','triggerIbdAllowed','ibdCompletionAllowed','currentAdmissionAllowed','stateImportAllowed','stateWritten','synced'))
   cases.append({'case':label,'receipt':v})
  else:
   assert r.returncode==2 and not r.stdout.strip(),(label,r.returncode,r.stdout,r.stderr)
   cases.append({'case':label,'refused':r.stderr.strip()})
 invoke('source-parent',positive=True);invoke('fabricated-genesis-claim',positive=True)
 for name in ('unknown-claim','wrong-high','wrong-route'):invoke(name)
 good=fixtures/'source-parent.bin';raw=good.read_bytes()
 invoke('wrong-pin',bundle=good,pin='00'*32)
 for name,data in [('truncated',raw[:-1]),('extra-byte',raw+b'\0'),('wrong-direction',raw[:10]+b'\0'+raw[11:]),('bad-magic',b'X'+raw[1:])]:
  p=w/(name+'.bin');p.write_bytes(data);invoke(name,bundle=p)
 invoke('extra-arg',bundle=good,cmd_override=base+[good,sha(raw),'extra'])
 return {'nativeBinarySha256':sha(exe.read_bytes()),'cases':cases,'unchangedCurrentFiles':len(initial)}
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for n in ('source','binary','store','fixtures','work','receipt'):p.add_argument(n,type=Path)
 a=p.parse_args();a.work.mkdir();z=run(a.source,a.binary,a.store,a.fixtures,a.work);a.receipt.write_text(json.dumps(z,indent=2)+'\n');print('PASS',len(z['cases']),'actual native source-bound relay replay controls, all70 unchanged')
