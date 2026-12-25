"""Actual native readonly archive body replay and independently exact persisted isolation evidence."""
import argparse,ast,hashlib,json,re,shutil,subprocess
from pathlib import Path
from fixture import generate,pack,sha
H=Path(__file__).resolve().parent;P=H.parent
def run(src,exe,store,w,out,protoc):
 w.mkdir();st=w/'state';st.mkdir()
 def tree(d):return {p.name:sha(p.read_bytes())for p in d.glob('node-*')if p.is_file()}
 prior=tree(store);assert len(prior)==70
 for p in store.glob('node-*'):
  if p.is_file():shutil.copy2(p,st/p.name)
 assert tree(st)==prior
 fixture,meta,headers,frames=generate(src,store,protoc)
 assert meta['fixturePin']=='763b4965fe51d8e9039544d99e7db2a39cd7701fc03a796e03c6d3ffff56d5fc'
 m=json.loads((src/'blood-port/tn10-public-capture24-adapter/fixture-manifest.json').read_text());oracle=json.loads((src/'blood-port/tn10-current-checkpoint-import-gate/oracle.json').read_text())['current'][0]
 r=store/'split/consumer/expanded24.roster';rp=m['files'][r.name]['sha256'];look=m['reference_pin'];assert sha(r.read_bytes())==rp
 results=[]
 def call(name,raw,deny=False,pin=None):
  p=w/(name+'.bin');p.write_bytes(raw)
  q=subprocess.run(list(map(str,[exe,'--offline-acquire',st/'node',r,rp,'offline-body-replay-review',look,p,pin or sha(raw)])),capture_output=True,text=True,timeout=120)
  assert tree(st)==prior==tree(store)
  results.append({'case':name,'exit':q.returncode})
  if deny:
   assert q.returncode==2 and not q.stdout,(name,q.returncode,q.stdout,q.stderr);results[-1]['refusal']=q.stderr.strip();return
  assert q.returncode==0,(name,q.stdout,q.stderr)
  z=json.loads(q.stdout);assert z['event']=='offline-reconstructed-body-replay-review' and z['network']=='kaspa-testnet-10'and z['protocol']==11
  assert z['wireBundlePin']==sha(raw)and z['sourcePin']==look and z['generation']==oracle['generation']and z['candidate']==meta['id']and z['candidateReviewPin']==oracle['review_pin']
  assert z['requestField']==58 and z['responseField']==57 and z['route']==81 and z['headerIds']==[meta['id']]and z['bodyCount']==1 and z['transactionCount']==meta['txCount']and z['implicitBatchComplete']and z['frameCount']==2
  body=z['bodies'];assert len(body)==1 and body[0]['row']==23 and body[0]['id']==meta['id']and body[0]['bodyMerkleRoot']==meta['root']and body[0]['bodyDigest']==meta['digest']and body[0]['txIds']==meta['txIds']and body[0]['fullHashes']==meta['fullHashes']and body[0]['transactionCount']==meta['txCount']
  assert body[0]['fixedDeclaredTargetProof']and body[0]['durableIsolatedBodyMatched']
  assert not any(body[0][k]for k in('acceptedPastUtxosAuthenticated','contextualTransactionRulesAuthenticated','durableCurrentAuthority'))
  assert z['locallyAuthenticatedBodyCount']==0 and z['localKnownStatusRows']==1 and z['currentBlocker']=='NeedCompletePeerProof'
  assert not any(z[k]for k in('actualObservedNetworkTranscript','independentHistoricalClockVerified','currentBodyAccepted','ordinaryCurrentBodyFetchAuthorized','nextBodyRequestAllowed','stateImportAllowed','publicNetworkStarted','synced'))
  return z
 good=call('exact-stored-target-body-replay',fixture)
 call('wrong-pin',fixture,True,'00'*32)
 call('missing-response',pack(headers,frames[:1]),True)
 call('wrong-direction',pack(headers,[(1,frames[0][1]),frames[1]]),True)
 call('truncated-response',fixture[:-1],True)
 call('unsolicited-extra',pack(headers,frames+[frames[1]]),True)
 # All three original archive bodies are structurally real and their
 # headers visible in this current source, but bodies are not persisted
 # as isolated durable body evidence. No external fixture grants status.
 vectors=P/'next-tn10-ibd-body-progression/vectors.blood';vm=P/'next-tn10-ibd-body-progression/VECTORS.json'
 assert sha(vm.read_bytes())=='dbc5beb49f6d1dd0cec86be08d597ebe90be4ea196ebb2c4b337e1f6d9f072aa' and sha(vectors.read_bytes())=='324d1cdc27628557cefb1b430803be9c43be300a9138b39bcf86c507823cf1b8'
 m2=json.loads(vm.read_text());v={}
 for k,s in re.findall(r'priv fn v_(\w+)\(\)->Vec<u8>\{(\[[^\]]*\])\}',vectors.read_text()):
  b=bytes(ast.literal_eval(s));assert sha(b)==m2['vectors'][k]['sha256'];v[k]=b
 for key in ('a','b','c'):
  response=v['body_'+key+'81']
  call('original-real-but-no-durable-body-'+key,pack([v['header_'+key]],[(0,v['req_single_'+key]),(1,response)]),True)
 assert call('repeat-exact-durable-body',fixture)==good
 result={'scope':'Native reconstructed exact already-isolated stored target header/body wire replay, no observed peer traffic/current state authority','nativeBinarySha256':sha(exe.read_bytes()),'stateFilesUnchanged':len(prior),'fixture':meta,'nativeReceipt':good,'calls':results}
 out.write_text(json.dumps(result,indent=2)+'\n');print('PASS',len(results),'native stored-body range reviews and refusals; 70 state files unchanged.')
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for n in ('src','exe','store','work','receipt'):p.add_argument(n,type=Path)
 p.add_argument('--protoc',required=True);a=p.parse_args();run(a.src,a.exe,a.store,a.work,a.receipt,a.protoc)
