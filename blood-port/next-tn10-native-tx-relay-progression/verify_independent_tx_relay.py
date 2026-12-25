from pathlib import Path
import argparse,hashlib,json,os,shutil,subprocess,tempfile,time,importlib.util
from verify_independent_tx_math import H,sha,le,blob,pid,tree,load,fixture_data,txscope,review,retention
def run(a):
 P=a.source/'blood-port';iso=load('independent_isolation',P/'peer-rust-reference-loopback/isolation.py','7e42261c62ceb410fa3be62a36c287272d7e2800713c859f29ba43b52b98a66c')
 assert os.getpid()==1;isolation,check=iso.activate(a.outer)
 def packets():
  row=Path('/proc/net/dev').read_text().splitlines()[2].split(':')[1].split();return tuple(map(int,(row[0],row[1],row[8],row[9])))
 tx,metadata,inv,req,reply,env,codec=fixture_data(a.source,a.oracle,a.protoc);a.work.mkdir();home=a.work/'home';home.mkdir();benv=iso.isolated_env(home)
 base=tree(a.latest);older=tree(a.older);orig=json.loads((P/'tn10-unified-capture24-runtime/VERIFICATION.json').read_text())['files'];assert base==orig and len(base)==70 and len(older)==29
 marks={'node-sync-active':'2205bd07618caf830be10cc543ed11d53f7dd845b0e5bf108b6f83b479caee7a','node-catalog-active.manifest':'b9f9b5d1b6c87b9960d9999b0cd70faf648434aa97beaba98d949c5185a128f4','node-lifecycle':'a57f347556583743092537cdf40411551c622341025e61a34dab920b44800966','node-sync-intent':'6cf55263e0ca1f16804d41cbac610110984b2b7eefd3db2f0f0af7a0cfbd1618'}
 assert all(older[k]==v for k,v in marks.items()) and all(base[k]==v for k,v in older.items()if k not in marks)
 roster=a.latest/'split/consumer/expanded24.roster';rp=sha(roster.read_bytes());assert rp=='77c9dea3264201dfcaab2ca7532365b5a3dea0c1144906b496657d9ef4bad534';look='19c65ac72d3315d322f8900d7b04e527a4eabe5e582981f5b0e73e1c575a37e2'
 body=load('independent_tx_tamper_oracle',a.oracle,'79bbfee32c0a1f3eb5c58a87dc0b96bb734b5d513cb1359e6ca7254cbe43cc71');t=list(tx['a']['tx']);ins=list(t[1]);first=list(ins[0]);sig=first[2];assert sig;first[2]=bytes([sig[0]^1])+sig[1:];ins[0]=tuple(first);t[1]=ins;t=tuple(t)
 mutated=body.serialize(t,True);assert body.txid(t)==tx['a']['id'] and mutated!=tx['a']['preimage'] and body.b2(mutated,b'TransactionHash')!=tx['a']['full'];badw=env('transaction',body.txtext(t))
 metadata['mutatedDiagnosticNegative']={'sameTxId':tx['a']['id'].hex(),'originalFullHash':tx['a']['full'].hex(),'changedFullHash':body.b2(mutated,b'TransactionHash').hex(),'changedCanonicalPin':sha(mutated),'changedWirePin':sha(badw),'signatureValidityNotClaimed':True}
 def qbytes(b):return '"'+''.join(chr(92)+f'{x:03o}'for x in b)+'"'
 for i in range(17):
  k='x'+str(i);id=H(b'BLOOD-TN10-independent-tx-notfound-cap-'+le(i));tx[k]={'id':id,'notfound':env('transactionNotFound','id { bytes:'+qbytes(id)+' }')}
 assert len({v['id']for v in tx.values()})==len(tx)
 def frames(ann,ask,found):return [inv(ann),req(ask)]+[reply(k,y)for k,y in zip(ask,found)]
 def bundle(raws,directions=None):
  if directions is None:directions=[1,0]+[1]*(len(raws)-2)
  assert len(raws)==len(directions)
  return b'KBNTXR01'+le(len(raws),2)+b''.join(bytes([d])+le(len(r),4)+r for d,r in zip(directions,raws))
 def modified(raws,i,v):r=list(raws);r[i]=v;return r
 cases=[];pairs=[];initial=packets();copy=a.work/'mixed-state';copy.mkdir()
 for p in a.latest.glob('node-*'):
  if p.is_file():shutil.copy2(p,copy/p.name)
 assert tree(copy)==base
 (copy/'node-sync-active').write_bytes((a.older/'node-sync-active').read_bytes());mixed=tree(copy);expected={a.latest:base,a.older:older,copy:mixed}
 def unchanged():
  assert all(tree(p)==q for p,q in expected.items()) and sha(roster.read_bytes())==rp and packets()==initial;check();assert not [p for p in home.rglob('*')if p.is_file()]
 def pairtree(p):return {f.name:f.read_bytes()for f in p.iterdir()}if p and p.is_dir()else{}
 def fresh_pair():p=Path(tempfile.mkdtemp(prefix='blood-tx-relay-qa-'));pairs.append(p);return p
 def call(name,state,owner,ann,ask,found,ok=True,*,raw=None,raws=None,mode=None,pair=None,wrongpin=False,override_look=None,override_roster=None,extra=None):
  if raws is None:raws=frames(ann,ask,found)
  if raw is None:raw=bundle(raws)
  f=a.work/(name+'.bin');f.write_bytes(raw);pin=sha(raw);oldpair=pairtree(pair);cmd=[a.node,'--offline-acquire',state/'node',roster,override_roster or rp,'offline-tx-relay-review',override_look or look,str(owner),f,'00'*32 if wrongpin else pin]
  if mode:cmd += [mode,pair,'--diagnostic-pair-only']
  if extra:cmd += extra
  before=packets();q=subprocess.run(list(map(str,cmd)),cwd=state,env=benv,stdin=subprocess.DEVNULL,capture_output=True,text=True,timeout=120);assert packets()==before;unchanged()
  if not ok:
   assert q.returncode==2 and not q.stdout.strip() and q.stderr and pairtree(pair)==oldpair,(name,q.returncode,q.stdout,q.stderr)
   cases.append({'name':name,'exit':2,'stderr':q.stderr.strip(),'bundlePin':pin,'negativePairUnchanged':True});print('PASS',name,flush=True);return None
  assert q.returncode==0,(name,q.returncode,q.stdout,q.stderr);r=json.loads(q.stdout);s=txscope(state,int(owner),11)
  for key,val in dict(generation=s['gen'].hex(),sourcePin=s['source'].hex(),catalog=s['cat'].hex(),lifecycleDigest=s['life'].hex()).items():assert r[key]==val,(name,key,r[key],val)
  records=[(1,0,raws[0]),(0,2,raws[1])]+[(1,3+j,w)for j,w in enumerate(raws[2:])];finish=len(raws)+1
  ev=review(s,tx,ann,ask,found,records,finish,skipped_inflight=len(ann)-len(set(ann)))
  snap,wal,steps=retention(s,codec,10,[('stage',100,[ev]),('expire',120100,[])])
  assert r['wireBundlePin']==pin and r['declaredReplayClockOnly']is True
  assert r['owner']==int(owner) and r['announced']==len(ann) and r['requested']==len(ask) and r['returnedTransactions']==sum(found) and r['reportedNotFound']==len(ask)-sum(found)
  j=r['lifecycle'];assert [j[k]for k in ('owner','token','requested','responses','transactionReleases','notFoundReleases','released','retainedSuccessor','activeIds','activeJobs')]==[int(owner),1,len(ask),len(ask),sum(found),len(ask)-sum(found),len(ask),0,0,0] and j['phaseFinished']
  assert not any(j[k]for k in ('requestScopeAuthenticated','actualRequestsAllowed','localMempoolAuthenticated','admissionAllowed','synced'))
  assert len(r['archiveReports'])==len(ask)
  for k,yes,x in zip(ask,found,r['archiveReports']):
   assert x['id']==tx[k]['id'].hex() and x['localStatusAuthenticated'] is False
   if yes:
    m=metadata[k];row=m['row'] if state==a.latest else 18
    for n,v in dict(kind='Found',sourceRow=row,ordinal=m['ordinal'],blockId=m['blockId'],bodyDigest=m['bodyDigest'],fullHash=m['fullHash'],canonicalPin=m['canonicalPin']).items():assert x[n]==v,(name,n,x[n],v)
   else:assert x['kind']=='ReportedNotFound' and x['sourceRow'] is None and x['ordinal'] is None
  for label,want in [('stageReceipt',steps[0]),('expiryReceipt',steps[1]),('finalRetentionReceipt',steps[1])]:
   got=r[label]
   for k,v in want.items():assert got[k]==v,(name,label,k,got[k],v)
  assert r['diagnosticPairWritten'] is (mode=='retain') and r['diagnosticPairRecovered'] is bool(mode)
  for k in ('reportedPolicyOnly','reportedUnsyncedClaimRefused','callerInFlightClaimRefused','strictRetryBoundaryVerified','sameOwnerBusyRefused','wrongOwnerRefused','oldDisconnectPreservedSuccessor','localExpiryBoundaryVerified','duplicateStageRefusedWithoutMutation','prematureExpiryRefusedWithoutMutation','postTransferAuthorityRechecked'):assert r[k] is True,(name,k)
  for k in ('currentAdmissionAllowed','stateImportAllowed','stateWritten','publicNetworkStarted','synced','actualMempoolWritten','mempoolAdmissionAllowed','broadcastAllowed','nearlySyncedAuthenticated','currentTxRequestAllowed','localTxStatusAuthenticated','notFoundProvesAbsence','txSubmitted'):assert r[k] is False,(name,k)
  if mode:assert pairtree(pair)=={'tx-relay-diagnostic.snap':snap,'tx-relay-diagnostic.wal':wal},(name,'exact physical pair')
  cases.append({'name':name,'exit':0,'bundlePin':pin,'receipt':r,'physicalPairExact':bool(mode)});print('PASS',name,flush=True);return r
 ann=list('abcma');ask=list('abcm');found=[True,False,True,False];good=frames(ann,ask,found)
 call('distinct-archive-mixed',a.latest,91,ann,ask,found)
 call('distinct-archive-88-input-v0',a.latest,91,list('bca'),list('bca'),[True,False,True])
 call('genuine-v1-coinbase-structural',a.latest,91,['c'],['c'],[True])
 call('contrary-all-notfound-no-status',a.latest,91,ann,ask,[False]*4)
 call('outside-source-negative-report-only',a.latest,91,['d'],['d'],[False])
 call('different-owner-same-wire',a.latest,92,ann,ask,found)
 call('maximum-owner-same-wire',a.latest,18446744073709551615,ann,ask,found)
 x=[f'x{i}'for i in range(16)];call('exact-native-diagnostic-cap16',a.latest,91,x,x,[False]*16)
 y=x+['x16'];call('over-native-diagnostic-cap17',a.latest,91,y,y,[False]*17,False)
 call('outside-active-source-found',a.latest,91,['d'],['d'],[True],False)
 call('same-v0-id-mutated-witness',a.latest,91,['a'],['a'],[True],False,raws=[inv(['a']),req(['a']),badw])
 call('wrong-found-id',a.latest,91,ann,ask,found,False,raws=modified(good,2,reply('b',True)))
 call('wrong-notfound-id',a.latest,91,ann,ask,found,False,raws=modified(good,3,reply('m',False)))
 call('wrong-request-order',a.latest,91,ann,ask,found,False,raws=modified(good,1,req(list('bacm'))))
 call('duplicate-request',a.latest,91,ann,ask,found,False,raws=modified(good,1,req(ann)))
 call('not-announced-request',a.latest,91,ann,ask,found,False,raws=modified(good,1,req(list('abcn'))))
 call('routed-inv-refused',a.latest,91,ann,ask,found,False,raws=modified(good,0,inv(ann,71)))
 call('routed-request-refused',a.latest,91,ann,ask,found,False,raws=modified(good,1,req(ask,71)))
 call('routed-found-refused',a.latest,91,ann,ask,found,False,raws=modified(good,2,reply('a',True,71)))
 call('routed-notfound-refused',a.latest,91,ann,ask,found,False,raws=modified(good,3,reply('b',False,71)))
 call('peer-reject-refused',a.latest,91,ann,ask,found,False,raws=modified(good,3,env('reject')))
 call('wrong-payload-refused',a.latest,91,ann,ask,found,False,raws=modified(good,3,env('ping','nonce:1')))
 call('empty-notfound-refused',a.latest,91,ann,ask,found,False,raws=modified(good,3,env('transactionNotFound')))
 call('truncated-transaction-payload',a.latest,91,ann,ask,found,False,raws=modified(good,2,good[2][:-1]))
 call('incomplete-responses',a.latest,91,ann,ask,found,False,raws=good[:-1])
 call('extra-no-terminal-message',a.latest,91,ann,ask,found,False,raws=good+[reply('m',False)])
 call('empty-inventory-request',a.latest,91,ann,ask,found,False,raws=[inv([]),req([]),reply('m',False)])
 rawgood=bundle(good)
 for name,raw in [('wrong-bundle-magic',b'BADTXR01'+rawgood[8:]),('zero-frame-count',rawgood[:8]+le(0,2)+rawgood[10:]),('too-few-count',rawgood[:8]+le(2,2)+rawgood[10:]),('frame-count-too-large',rawgood[:8]+le(19,2)+rawgood[10:]),('wrong-incoming-first',rawgood[:10]+b'\x00'+rawgood[11:]),('oversized-record-length',rawgood[:11]+le(0xffffffff,4)+rawgood[15:]),('truncated-last-byte',rawgood[:-1]),('extra-trailing-byte',rawgood+b'\x00'),('oversized-bundle',rawgood+b'\x00'*2097153)]:call(name,a.latest,91,ann,ask,found,False,raw=raw)
 for owner in ('0','-1','18446744073709551616','not-owner','01','+1'):call('invalid-owner-'+owner,a.latest,owner,ann,ask,found,False)
 call('wrong-bundle-pin',a.latest,91,ann,ask,found,False,wrongpin=True)
 call('wrong-roster-pin',a.latest,91,ann,ask,found,False,override_roster='00'*32)
 call('wrong-lookahead-pin',a.latest,91,ann,ask,found,False,override_look='00'*32)
 call('mixed-active-generation',copy,91,ann,ask,found,False)
 (copy/'node-sync-active').write_bytes((a.latest/'node-sync-active').read_bytes());expected[copy]=base;unchanged()
 single=(['c','m'],['c','m'],[True,False])
 coldold=call('coherent-old-same-tx-wire-diagnostic',a.older,91,*single)
 coldnew=call('coherent-new-same-tx-wire-diagnostic',a.latest,91,*single)
 assert coldold['stageReceipt']['scope']!=coldnew['stageReceipt']['scope']
 pair=fresh_pair()
 try:
  p=call('current-exact-pair-retain',a.latest,91,*single,mode='retain',pair=pair)
  rec=call('separate-process-exact-pair-recover',a.latest,91,*single,mode='recover',pair=pair)
  assert p['finalRetentionReceipt']==rec['finalRetentionReceipt']
  saved=pairtree(pair)
  call('existing-pair-no-overwrite',a.latest,91,*single,False,mode='retain',pair=pair)
  call('exact-pair-wrong-owner',a.latest,92,*single,False,mode='recover',pair=pair)
  call('exact-pair-other-coherent-generation',a.older,91,*single,False,mode='recover',pair=pair)
  call('exact-pair-other-complete-report',a.latest,91,['c','m'],['c','m'],[False,False],False,mode='recover',pair=pair)
  for name,file,change in [('truncated-wal','tx-relay-diagnostic.wal',lambda x:x[:-1]),('extra-wal','tx-relay-diagnostic.wal',lambda x:x+b'\x00'),('corrupt-wal','tx-relay-diagnostic.wal',lambda x:x[:-1]+bytes([x[-1]^1])),('corrupt-snapshot','tx-relay-diagnostic.snap',lambda x:x[:-1]+bytes([x[-1]^1]))]:
   bad=fresh_pair()
   for n,v in saved.items():(bad/n).write_bytes(change(v)if n==file else v)
   call(name,a.latest,91,*single,False,mode='recover',pair=bad)
  call('wrong-private-path',a.latest,91,*single,False,mode='recover',pair=Path('/tmp/invalid-tx-relay-test-path'))
  call('missing-explicit-private-flag',a.latest,91,*single,False,extra=['retain',pair,'--wrong-flag']);assert pairtree(pair)==saved
  unchanged();result={'scope':'independent exact persisted-isolation tx relay diagnostics, reconstructed original protobuf, no actual peer requests or admission','nativeSha256':sha(a.node.read_bytes()),'archiveMetadata':metadata,'originalLatestFilesUnchanged':70,'originalOlderFilesUnchanged':29,'allCasesPassed':True,'noPublicConnections':True,'actualMempoolWritten':False,'caseCount':len(cases),'cases':cases}
  a.receipt.write_text(json.dumps(result,indent=2,sort_keys=True)+'\n');print('PASS independent tx relay',len(cases),'cases',sha(a.receipt.read_bytes()))
 finally:
  for p in pairs:shutil.rmtree(p)
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for n in ('node','source','latest','older','work','receipt'):p.add_argument(n,type=Path)
 p.add_argument('--outer',required=True);p.add_argument('--protoc',type=Path,required=True);p.add_argument('--oracle',type=Path,required=True)
 run(p.parse_args())
