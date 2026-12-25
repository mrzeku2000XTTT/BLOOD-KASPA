"""Run actual Blood candidate-review and terminal proof progression over one persisted captured generation."""
import argparse,hashlib,importlib.util,json,os,shutil,struct,subprocess,tempfile
from pathlib import Path
H=Path(__file__).resolve().parent;P=H.parent
EXPECTED_RECEIPT='27345aba7632b075c830185c18944794427f40a6e08efe8f7b1d6a439c17a91e'
EXPECTED_MANIFEST='124ab3892e7152b8487da46ff45248264e6f9f65980ececbf05f5c84c5b9ef47'
EXPECTED_GENESIS='f896a3034873be1739fc4359236899fd3d65d2bc94f9780df0d0da3eb1cc4370'
BASE_BARRIERS={'AuthenticatedPredecessorStatus','AdoptedProcessingPruning','AuthenticatedDaaWindow','AuthenticatedMedianWindow','FullContextualHeaderValidation','HistoricalValidationClock','RootAuthenticatedAcceptedPastUtxos','CompleteAcceptedMergeSources','ContextualTransactionRules','ExactCoinbaseRewards','AuthenticatedParentSequenceLanes','RecomputedBodyStateCommitments','DurableCurrentTn10Authority'}
def sha(v):return hashlib.sha256(v).hexdigest()
def read(path,digest):
 data=path.read_bytes();assert sha(data)==digest,path
 return data
def le(v,n=8):return v.to_bytes(n,'little')
def header(b,identity):
 assert hashlib.blake2b(b,digest_size=32,key=b'BlockHash').hexdigest()==identity
 pos=2
 def num(n):
  nonlocal pos
  assert pos+n<=len(b)
  v=int.from_bytes(b[pos:pos+n],'little');pos+=n;return v
 levels=num(8);assert 1<=levels<=251
 refs=[]
 for _ in range(levels):
  count=num(8);assert 1<=count<=16
  ids=[b[pos+32*j:pos+32*(j+1)].hex()for j in range(count)];pos+=32*count
  refs.append(ids)
 pos+=32*3;clock=num(8);bits=num(4);nonce=num(8);daa=num(8);blue=num(8)
 wlen=num(8);assert 0<wlen<=24 and len(b)==pos+wlen+32
 work=int.from_bytes(b[pos:pos+wlen],'big')
 return {'id':identity,'parents':refs[0],'blue_work':work,'declared_pruning':b[-32:].hex(),'daa':daa,'blue_score':blue,'clock':clock}
def roster(raw,target_pin):
 assert raw[:8]==b'KBNACQ01'
 off=10;result=None
 for _ in range(int.from_bytes(raw[8:10],'little')):
  pin=raw[off:off+32].hex();clock,count=struct.unpack_from('<QH',raw,off+32);off+=42
  ordered=[];source=bytearray(b'KBTN1001'+le(count))
  for i in range(count):
   ident=raw[off:off+32];n=struct.unpack_from('<I',raw,off+32)[0];off+=36
   b=raw[off:off+n];off+=n
   if pin==target_pin:
    ordered.append(header(b,ident.hex()));source+=ident+le(n)+b
  if pin==target_pin:
   assert result is None and sha(source)==target_pin
   result=ordered
 assert off==len(raw) and result is not None
 return result
def graph(rows):
 known={r['id']:r for r in rows}
 frontier=set(p for r in rows for p in r['parents'] if p not in known)
 past={x:{x} for x in frontier}
 for r in rows:
  x=r['id'];assert x not in past
  past[x]={x}.union(*(past[p] for p in r['parents']))
 def key(x):return known[x]['blue_work'],bytes.fromhex(x)
 def nonancestor(a,b):
  # Any missing path to b must traverse an unresolved root already
  # in a's known past to establish absence by contradiction.
  return b in past[a] or (past[b]&frontier)<=past[a]
 result=[]
 for r in rows:
  x=r['id'];p=r['parents'];missing=[a for a in p if a not in known];selected=None;members=None
  if not missing:
   selected=max(p,key=key)
   extra=(past[x]-past[selected]-{x})&set(known)
   if (past[x]&frontier)<=(past[selected]&frontier) and all(nonancestor(a,selected) for a in extra):
    members=[selected]+sorted(extra,key=key,reverse=True)
  result.append({'id':x,'parents':p,'missing_visible':missing,'frontier':sorted(past[x]&frontier),'conditional_selected':selected,'conditional_members':members})
 return result
def source_proof(src):
 fixture=P/'next-tn10-authority-integration/fixture.py'
 assert sha(fixture.read_bytes())=='981d8122bf34ea648fdf239a229d7af3a0c43f597a67f22e669acc075e23b84d'
 spec=importlib.util.spec_from_file_location('terminal_bundle',fixture)
 m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m.gen(src)
def verify(exe,src,store,work,protoc):
 mf=src/'blood-port/tn10-public-capture24-adapter/fixture-manifest.json'
 manifest=json.loads(read(mf,EXPECTED_MANIFEST))
 prior=json.loads(read(store/'receipt.json',EXPECTED_RECEIPT))
 def tree(base):return {p.name:sha(p.read_bytes()) for p in base.glob('node-*')if p.is_file()}
 original=tree(store);assert original==prior['files'] and len(original)==70
 final=prior['final']['native'];progress=final['progress']
 target=manifest['target_id'];look=manifest['reference_pin']
 assert progress['target']==target and progress['sourcePin']==look and progress['visibleHeaders']==24
 r=store/'split/consumer/expanded24.roster';rp=manifest['files'][r.name]['sha256']
 raw=read(r,rp);rows=roster(raw,look);assert len(rows)==24
 context=graph(rows)
 # Select both real absent-direct and real known-direct/hidden-history cases.
 missing,blocked,tie,tip=[context[i]for i in (0,2,20,23)]
 assert missing['missing_visible'] and not missing['conditional_selected']
 assert not blocked['missing_visible'] and blocked['conditional_selected'] and blocked['conditional_members'] is None
 assert len(tie['conditional_members'])==2 and len(tie['parents'])==2
 byid={r['id']:r for r in rows};p,q=tie['parents']
 assert byid[p]['blue_work']==byid[q]['blue_work'] and tie['conditional_selected']==max(p,q)
 assert tip['id']==target and tip['conditional_members']==[tip['conditional_selected']]
 work.mkdir()
 for p in store.glob('node-*'):
  if p.is_file():shutil.copyfile(p,work/p.name)
 prefix=work/'node';assert tree(work)==original
 roster_path=work/'expanded24.roster';roster_path.write_bytes(raw)
 proof=source_proof(src);pf=work/'historical-genesis-proof.bin';pf.write_bytes(proof)
 assert proof[14:46].hex()==EXPECTED_GENESIS
 declared=rows[-1]['declared_pruning'];assert declared!=EXPECTED_GENESIS
 schema=src/'protocol/p2p/proto'
 pc=[protoc,'-I'+str(schema),'--encode=protowire.KaspadMessage','messages.proto']
 def pb(text):return subprocess.check_output(pc,input=text.encode())
 def fld(x):return 'blockLocatorHashes { bytes:"'+''.join(chr(92)+'%03o'%v for v in bytes.fromhex(x))+'" }'
 locator=pb('ibdChainBlockLocator {'+fld(target)+fld(declared)+'}')
 lf=work/'offline-locator.pbuf';lf.write_bytes(locator)
 request=pb('requestPruningPointProof{}').hex();assert request=='820300'
 calls=[]
 def invoke(cmd,*args,deny=False,pin=rp):
  assert tree(work)==original
  proc=subprocess.run([str(exe),'--offline-acquire',str(prefix),str(roster_path),pin,cmd,*map(str,args)],capture_output=True,text=True,timeout=360)
  assert tree(work)==tree(store)==original and sha(roster_path.read_bytes())==sha(r.read_bytes())==rp
  calls.append({'command':cmd,'arguments':[str(a) if not isinstance(a,Path) else a.name for a in args],'exit':proc.returncode})
  if deny:
   assert proc.returncode==2 and not proc.stdout,(cmd,proc.returncode,proc.stdout,proc.stderr)
   return proc.stderr
  assert proc.returncode==0,(cmd,proc.returncode,proc.stdout,proc.stderr)
  return json.loads(proc.stdout)
 reviews=[]
 for n,e in zip((0,2,20,23),(missing,blocked,tie,tip)):
  q=invoke('candidate-review',e['id'])
  assert q['event']=='offline-candidate-review' and q['network']=='kaspa-testnet-10'
  assert q['candidate']==e['id'] and q['row']==n and q['sourcePin']==look
  assert q['generationDigest']==progress['generationDigest'] and q['catalogDigest']==progress['catalogDigest'] and q['lifecycleDigest']==final['lifecycleDigest']
  assert q['localGenesis']==EXPECTED_GENESIS and q['declaredTargetProofPassed'] and q['localKnownStatusRows']==q['authenticatedReachabilityRows']==1
  assert q['directParents']==q['missingAuthenticatedParents']==e['parents'] and q['authenticatedParents']==[]
  assert q['dagUnresolvedFrontier']==e['frontier']
  assert q['conditionalSelectedParent']==e['conditional_selected'] and q['conditionalNumericMembersDescending']==e['conditional_members']
  assert q['authenticatedSelectedParent'] is None and not q['authenticatedMergesetAvailable']
  assert not q['admissionAllowed'] and not q['synced'] and not q['historicalWallClockVerified']
  assert BASE_BARRIERS<=set(q['writeBarriers'])
  if e['missing_visible']:assert 'MissingDirect' in q['writeBarriers']
  reviews.append(q);print('PASS actual candidate',n,'parents',len(e['parents']),'selected',e['conditional_selected'],'conditional members',len(e['conditional_members'] or []),'barriers',len(q['writeBarriers']),flush=True)
 assert invoke('candidate-review',tie['id'])==reviews[2]
 assert 'Not in acquisition' in invoke('candidate-review','00'*32,deny=True)
 assert 'Pinned roster refused' in invoke('candidate-review',target,deny=True,pin='00'*32)
 p0=invoke('proof-progression',look,lf,sha(locator))
 p1=invoke('proof-progression',look,lf,sha(locator),pf,sha(proof))
 for q in (p0,p1):
  assert q['target']==target and q['sourcePin']==look and q['generation']==progress['generationDigest'] and q['lifecycleDigest']==final['lifecycleDigest']
  assert q['declaredPruningPoint']==declared and q['localPruningPoint']==EXPECTED_GENESIS and q['proofRequestHex']==request
  assert not any(q[k] for k in ('remoteProofAuthenticated','wireResponseCorrelatedToLiveRequest','nextTrustedRequestAllowed','nextSmtRequestAllowed','nextUtxoRequestAllowed','stateImportAllowed','transmissionAllowed','synced'))
 assert p0['phase']=='NeedCompletePeerProof' and p0['nextExactWireRequestHex']==request
 assert p1['phase']=='ArchiveProofReviewedBlocked' and p1['blocker']=='LocalGenesisCannotAdvance' and p1['proofPoint']==EXPECTED_GENESIS and p1['proofReferences']==p1['proofChunks']==251 and p1['nextExactWireRequestHex'] is None
 assert reviews[-1]==invoke('candidate-review',target)
 assert tree(work)==tree(store)==original
 return {'scope':'Actual native Blood unified CLI, captured current TN10 24-row generation, no admitted non-genesis state','binary_sha256':sha(exe.read_bytes()),'source_manifest_sha256':EXPECTED_MANIFEST,'capture_receipt_sha256':EXPECTED_RECEIPT,'durable_store_files':len(original),'native_calls':calls,'source_pin':look,'generation':progress['generationDigest'],'candidate_reviews':reviews,'need_proof':p0,'historical_proof_refused':p1}
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('exe',type=Path);p.add_argument('source',type=Path);p.add_argument('store',type=Path);p.add_argument('work',type=Path);p.add_argument('receipt',type=Path)
 a=p.parse_args();protoc=os.environ.get('PROTOC')or shutil.which('protoc')or shutil.which('vtkprotoc-pv5.13');assert protoc
 z=verify(a.exe,a.source,a.store,a.work,protoc);a.receipt.write_text(json.dumps(z,indent=2)+'\n');print('PASS',len(z['native_calls']),'actual subprocess commands',z['durable_store_files'],'files unchanged across every request',flush=True)
