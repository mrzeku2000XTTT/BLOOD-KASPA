from pathlib import Path
import argparse,json,os,shutil,subprocess,time,hashlib,ast,zlib,sys
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'next-tn10-native-tx-relay-progression'))
from verify_independent_tx_math import H,sha,le,blob,pid,load,tree
from verify_independent_revalidation_math import fixture,actual_scope_bits,exchange,peer_oracle,standard,encode_input,tx_bundle,outcome,f64_gt
def run(a):
 P=a.source/'blood-port';iso=load('independent_revalidation_isolation',P/'peer-rust-reference-loopback/isolation.py','7e42261c62ceb410fa3be62a36c287272d7e2800713c859f29ba43b52b98a66c');assert os.getpid()==1;isolation,check=iso.activate(a.outer)
 def packets():
  row=Path('/proc/net/dev').read_text().splitlines()[2].split(':')[1].split();return tuple(map(int,(row[0],row[1],row[8],row[9])))
 tx,meta,slots,mass,inv,req,reply,env,sourcepins,*rest=fixture(a.source,a.oracle,a.protoc)
 for v in tx.values():v['notfound']=v['nf']
 b=load('independent_full_archive_oracle',a.oracle,'79bbfee32c0a1f3eb5c58a87dc0b96bb734b5d513cb1359e6ca7254cbe43cc71');h=b.h;heads,bodies,_=b.sources();ar=b'KBNMPAR1'+le(4,2)
 for i in (21,37,62,65):
  row=bodies[i];head=heads[i];raws=[bytes.fromhex(x)for x in row['preimages']];ts=[b.parse_tx(x)for x in raws];wire=env('ibdBlock','header { '+h.headertext(head['header'])+' } '+' '.join('transactions { '+b.txtext(t)+' }'for t in ts),resp=23);ar+=le(i,2)+bytes.fromhex(row['id'])+le(len(wire),4)+wire
 ap=sha(ar);assert len(ar)==31502 and ap=='3d846695437171c8d295d356b7a6ecc053344804fa7dd967dfd409e703f004d1' and a.archive.read_bytes()==ar
 codepath=P/'next-tn10-ibd-batch-staging/verify_archive.py';raw=codepath.read_bytes();assert sha(raw)=='669cccc0ae0082ccb9e06bd77cf3fd42e3143c1f8a1435d31d757bd354fa5c7f';names={'h','le','crc','row','snapshot','wal_header','frame'};nodes=[n for n in ast.parse(raw).body if isinstance(n,ast.FunctionDef)and n.name in names];assert {n.name for n in nodes}==names;codec={'hashlib':hashlib,'zlib':zlib};exec(compile(ast.Module(body=nodes,type_ignores=[]),'prior independent framing','exec'),codec)
 a.work.mkdir();home=a.work/'home';home.mkdir();benv=iso.isolated_env(home);latest=tree(a.latest);older=tree(a.older);orig=json.loads((P/'tn10-unified-capture24-runtime/VERIFICATION.json').read_text())['files'];assert latest==orig and len(latest)==70 and len(older)==29
 markers={'node-sync-active':'2205bd07618caf830be10cc543ed11d53f7dd845b0e5bf108b6f83b479caee7a','node-catalog-active.manifest':'b9f9b5d1b6c87b9960d9999b0cd70faf648434aa97beaba98d949c5185a128f4','node-lifecycle':'a57f347556583743092537cdf40411551c622341025e61a34dab920b44800966','node-sync-intent':'6cf55263e0ca1f16804d41cbac610110984b2b7eefd3db2f0f0af7a0cfbd1618'};assert all(older[k]==v for k,v in markers.items())and all(latest[k]==v for k,v in older.items()if k not in markers)
 roster=a.latest/'split/consumer/expanded24.roster';rp=sha(roster.read_bytes());assert rp=='77c9dea3264201dfcaab2ca7532365b5a3dea0c1144906b496657d9ef4bad534';look='19c65ac72d3315d322f8900d7b04e527a4eabe5e582981f5b0e73e1c575a37e2'
 aa,bb,araw,braw,ca,pro,outs,normal=standard(tx,inv,req,reply);(a.work/'standard.bin').write_bytes(normal)
 _,_,_,_,_,_,_,alternate=standard(tx,inv,req,reply,True);(a.work/'alternate.bin').write_bytes(alternate)
 def octets(id):return '"'+''.join(chr(92)+f'{i:03o}'for i in id)+'"'
 for i in range(10):
  k='f'+str(i);id=H(b'BLOOD-TN10-independent-mempool-cap-label-'+le(i));nf=env('transactionNotFound','id { bytes:'+octets(id)+' }');tx[k]={'id':id,'nf':nf,'notfound':nf}
 t=list(tx['x']['tx']);ins=list(t[1]);f=list(ins[0]);sig=f[2];f[2]=bytes([sig[0]^1])+sig[1:];ins[0]=tuple(f);t[1]=ins;t=tuple(t);badraw=b.serialize(t,True);assert b.txid(t)==tx['x']['id'] and b.b2(badraw,b'TransactionHash')!=tx['x']['full'];badw=env('transaction',b.txtext(t))
 cases=[];initial=packets();mixed=a.work/'mixed-state';mixed.mkdir()
 for p in a.latest.glob('node-*'):
  if p.is_file():shutil.copy2(p,mixed/p.name)
 assert tree(mixed)==latest;(mixed/'node-sync-active').write_bytes((a.older/'node-sync-active').read_bytes());expected={a.latest:latest,a.older:older,mixed:tree(mixed)}
 def unchanged():
  assert all(tree(v)==w for v,w in expected.items())and sha(roster.read_bytes())==rp and a.archive.read_bytes()==ar and packets()==initial;check();assert not [p for p in home.rglob('*')if p.is_file()]
 def frames(x):ann,ask,found=x;return [inv(ann),req(ask)]+[reply(k,y)for k,y in zip(ask,found)]
 def mod(v,i,x):r=list(v);r[i]=x;return r
 def roles(n):return 'LowP2P'if n==0 else 'HighRpc'
 def expected_rows(c,p):
  vals={k:[None]*len(slots[k])for k,_ in c};seen=set();events=[];order=[]
  for prod in p:
   fills=[];scheduled=[];repeated=prod in seen;seen.add(prod)
   if not repeated:
    for k,_ in c:
     for j,sl in enumerate(slots[k]):
      if sl['producerId']==tx[prod]['id'].hex()and vals[k][j]is None:
       vals[k][j]=sl;fills.append(dict(candidate=tx[k]['id'].hex(),inputIndex=j,slot=sl))
       if all(x is not None for x in vals[k]):scheduled.append(tx[k]['id'].hex());order.append(k)
   events.append(dict(producer=tx[prod]['id'].hex(),fills=fills,scheduled=scheduled,repeated=repeated))
  rows=[]
  for k,pr in c:
   v=vals[k];phase='AwaitingRevalidation'if all(x is not None for x in v)else'PartiallyPopulated'if any(x is not None for x in v)else'Unpopulated';rows.append(dict(id=tx[k]['id'].hex(),phase=phase,priority=roles(pr),slots=v))
  return rows,events,order
 def decision(pr,x):
  k,flags,rate,conf=x;passed,missing,accepted,dup,ctx=flags;assert not(passed and missing)
  v='ReportedBoundaryPassed';ok=False
  if accepted:v='ReportedAlreadyAccepted'
  elif dup:v='ReportedDuplicate'
  elif missing:v='ReportedDisallowedOrphan'
  elif not passed:v='ReportedValidationFailed'
  elif not ctx:v='ReportedContextFailed'
  elif pr==1 and conf:v='ReportedForbiddenConflict'
  elif conf:
   if rate is None or rate[1]==0 or any(r is None or r[1]==0 for _,r in conf):v='ReportedMissingRate'
   elif not all(f64_gt(rate,r)for _,r in conf):v='ReportedRateInsufficient'
   else:ok=True
  else:ok=True
  return dict(id=tx[k]['id'].hex(),verdict=v,reportedConflicts=len(conf),allReportedRatesPass=ok,wouldPassReportedBoundary=v=='ReportedBoundaryPassed',actualRemovalAllowed=False,admitted=False)
 def call(name,state=a.latest,owners=(91,92),left=aa,right=bb,candidates=ca,producers=pro,results=outs,ok=True,*,raw=None,first_raw=None,second_raw=None,archive=None,ap_override=None,bp_override=None,look_override=None,rp_override=None,expected_error=None):
  ff=frames(left)if first_raw is None else first_raw;ss=frames(right)if second_raw is None else second_raw
  if raw is None:raw=encode_input(tx,ff,ss,candidates,producers,results)
  pin=sha(raw);f=a.work/(name+'.bin');f.write_bytes(raw);af=a.archive if archive is None else archive
  argv=[a.node,'--offline-acquire',state/'node',roster,rp_override or rp,'offline-tx-mempool-review',look_override or look,str(owners[0]),str(owners[1]),af,ap_override or ap,f,bp_override or pin]
  pkt=packets();q=subprocess.run(list(map(str,argv)),cwd=state,env=benv,stdin=subprocess.DEVNULL,capture_output=True,text=True,timeout=140);assert packets()==pkt;unchanged()
  if not ok:
   assert q.returncode==2 and not q.stdout.strip()and q.stderr,(name,q.returncode,q.stdout,q.stderr)
   if expected_error:assert expected_error in q.stderr,(name,q.stderr)
   cases.append(dict(name=name,exit=2,stderr=q.stderr.strip(),wireBundlePin=pin));print('PASS',name,'refused',flush=True);return None
  assert q.returncode==0,(name,q.returncode,q.stdout,q.stderr);r=json.loads(q.stdout);bits=actual_scope_bits(state)
  assert r['event']=='offline-tx-mempool-review'and r['network']=='kaspa-testnet-10'and r['protocol']==11 and r['ownerA']==owners[0] and r['ownerB']==r['representativeOwner']==owners[1]
  for k,v in dict(generation=bits['gen'].hex(),sourcePin=bits['source'].hex(),catalog=bits['cat'].hex(),lifecycleDigest=bits['life'].hex()).items():assert r[k]==v,(name,k,r[k],v)
  assert r['archiveBundlePin']==ap and r['wireBundlePin']==pin and r['historicalArchiveSourcePin']=='14ee3f2d5d64ebdab0d2a10c1ffc2b38e3eadcb6f1ed9f41e0c1b26e63cf3801' and r['archiveBlockCount']==4 and r['archiveFixedTargetAndMerkleVerified'] and not r['archiveIsCurrentAcceptedPast']
  e1=exchange(state,tx,codec,owners[0],1,0,*left,ff);e2=exchange(state,tx,codec,owners[1],2,50,*right,ss);expect=peer_oracle(state,tx,codec,e1,e2)
  peer=r['peerReceipt'];
  for k in ('scope','lifeScope','lifeBase','lifeWal','lifeImage','missing','pairPin','basePin','walPin','imagePin'):assert peer[k]==expect[k],(name,k,peer[k],expect[k])
  assert peer['diagnosticOnly'] and peer['sameDiagnosticLifecycleLinked'] and not any(peer[k]for k in ('sameLiveRegistryAuthenticated','actualPeerIdentityAuthenticated','mempoolAbsenceAuthenticated','nextRequestAllowed','currentAdmissionAllowed','synced'))
  for ix,x in enumerate((e1,e2)):
   o=peer[('first','second')[ix]];want=dict(owner=x['owner'],token=x['token'],startMs=x['start'],finishMs=x['end'],completionPin=x['packet'].hex(),retentionScope=x['ret_scope'].hex(),retentionRevision=1,retentionBase=x['ret_base'].hex(),retentionWal=x['ret_wal'].hex(),retentionImage=x['ret_image'].hex(),batchPin=x['batch'].hex(),retentionLink=x['link'].hex(),pin=x['owner_pin'].hex());assert o==want,(name,ix,o,want)
   assert r[('firstRetention','secondRetention')[ix]]==x['retention'],(name,ix,'exact owner retention')
   job=r[('firstLifecycle','secondLifecycle')[ix]];assert [job[k]for k in ('owner','token','requested','responses','transactionReleases','notFoundReleases','released','retainedSuccessor','activeIds','activeJobs')]==[x['owner'],x['token'],len(x['ask']),len(x['ask']),sum(x['found']),len(x['ask'])-sum(x['found']),len(x['ask']),0,0,0] and job['phaseFinished']
   assert not any(job[k]for k in ('requestScopeAuthenticated','actualRequestsAllowed','localMempoolAuthenticated','admissionAllowed','synced'))
  life=r['lifeReceipt'];lwant=expect['life'];assert life['scope']==lwant['scope'].hex() and life['basePin']==lwant['base'].hex() and life['walPin']==lwant['wal'].hex() and life['imagePin']==lwant['image'].hex() and life['revision']==lwant['frames']==len(life['events']) and life['clockMs']==e2['end'] and life['liveJobs']==life['activeRows']==0 and life['diagnosticOnly']
  assert not any(life[k]for k in ('actualRequestsAllowed','actualMempoolAuthenticated','currentAdmissionAllowed','synced'))
  for got,want in zip(life['events'],lwant['events']):
   for k,v in want.items():
    if k!='summary':assert got[k]==v,(name,k,got[k],v)
   sm=got['summary'];s0=want['summary'];assert [sm[k]for k in ('activeIds','activeJobs','owner','token')]==s0[:4] and sm['phaseFinished']==(s0[4]==3) and [sm[k]for k in ('requested','responses','transactionReleases','notFoundReleases','released','retainedSuccessor')]==s0[5:]
   assert not any(sm[k]for k in ('requestScopeAuthenticated','actualRequestsAllowed','localMempoolAuthenticated','admissionAllowed','synced'))
  arw=[]
  for i,(ann,ask,found) in enumerate((left,right)):
   for k,yes in zip(ask,found):
    d=dict(owner=owners[i],id=tx[k]['id'].hex(),kind='Found'if yes else'ReportedNotFound',currentStatusAuthenticated=False)
    if yes:
     for field in ('originalRow','ordinal','blockId','bodyDigest','fullHash','canonicalPin'):d[field]=meta[k][field]
     d['historicalSignedWitnessPresent']=True
    arw.append(d)
  assert r['archiveReports']==arw,(name,'exact archive content provenance')
  rw,events,order=expected_rows(candidates,producers)
  assert r['provisionalRows']==rw and r['reportedProducerEvents']==events and r['scheduledOrder']==[tx[k]['id'].hex()for k in order],(name,r['scheduledOrder'],order)
  assert len(order)>0 and [x[0]for x in results]==order
  priority=dict(candidates);items=[]
  for k in order:d=mass[k].copy();d.update(priority=roles(priority[k]),rbf='Allowed'if priority[k]==0 else'Forbidden');items.append(d)
  assert r['items']==items and r['chunks']==[dict(lower=0,upper=len(order),normalizedMass=sum(x['normalizedNoncontextual']for x in items))] and r['argsFeerateThresholds']==0,(name,'items/chunks exact')
  ds=[decision(priority[k],x)for k,x in zip(order,results)];assert r['decisions']==ds,(name,r['decisions'],ds)
  assert r['reportedPass']==sum(x['wouldPassReportedBoundary']for x in ds)and r['reportedFail']==len(ds)-r['reportedPass'] and r['awaitingRevalidation']==len(order) and r['populatedSlots']==sum(v is not None for row in rw for v in row['slots']) and r['unpopulatedSlots']==sum(v is None for row in rw for v in row['slots'])
  for k in ('declaredReplayClockOnly','reportedPolicyOnly','staleGenerationRefused','wrongRepresentativeOwnerRefused','strictRetryBoundaryVerified','localExpiryBoundaryVerified','postTransferAuthorityRechecked'):assert r[k]is True,(name,k)
  for k in ('currentPoolAuthenticated','actualFeeAuthenticated','actualConflictsAuthenticated','actualValidationAuthenticated','actualRemovalAllowed','actualMissingUtxoAuthenticated','producerAcceptanceAuthenticated','provisionalEntriesAuthenticated','acceptedStateAuthenticated','nextWaveAllowed','actualMempoolWritten','broadcastAllowed','txSubmitted','currentAdmissionAllowed','stateImportAllowed','stateWritten','publicNetworkStarted','synced','diagnosticPairWritten','diagnosticPairRecovered'):assert r[k]is False,(name,k)
  cases.append(dict(name=name,exit=0,receipt=r,wireBundlePin=pin,independentPeerPhysicalPins=True,independentLifeEvents=True));print('PASS',name,'exact roots/order/rates/physical peer and lifecycle',flush=True);return r
 base=call('two-owner-q-before-z-standard')
 assert [x['verdict']for x in base['decisions']]==['ReportedForbiddenConflict','ReportedBoundaryPassed']
 a2,b2,_,_,c2,p2,o2,_=standard(tx,inv,req,reply,True);alt=call('distinct-valid-alternate-peer-report',left=a2,right=b2,candidates=c2,producers=p2,results=o2);assert alt['peerReceipt']['pairPin']!=base['peerReceipt']['pairPin']
 low=[('z',0),('q',0)];high=[('z',1),('q',1)];reverse=list('xyuw');normalqs=[outcome('q'),outcome('z')];normalzq=[outcome('z'),outcome('q')]
 call('real-ready-order-z-before-q',candidates=low,producers=reverse,results=normalzq)
 call('candidate-order-not-ready-order',candidates=list(reversed(ca)))
 call('repeat-reported-producer-no-double-fill',producers=list('yyuwwx'))
 call('one-ready-one-partial-exact',candidates=low,producers=list('yuw'),results=[outcome('q')])
 call('no-fully-populated-row',candidates=low,producers=list('yu'),results=[outcome('q')],ok=False)
 call('reported-result-reversed',candidates=low,producers=pro,results=normalzq,ok=False)
 call('reported-result-missing',results=[outcome('q')],ok=False)
 call('reported-result-duplicate',results=[outcome('q'),outcome('q')],ok=False)
 call('same-candidate-different-priority',candidates=[('z',0),('z',1)],results=[outcome('z')],ok=False)
 call('producer-not-found-in-completed-content',producers=list('yuwm'),ok=False,expected_error='Reported producer absent')
 call('candidate-not-found-in-completed-content',candidates=[('z',0),('m',1)],ok=False)
 call('reported-accepted-before-validation-and-conflict',candidates=low,results=[outcome('q',flags=(0,0,1,1,0),conflicts=[('m',(1,1))]),outcome('z',flags=(0,1,0,1,0))])
 call('reported-missing-disallowed-orphan-and-validation-failed',candidates=low,results=[outcome('q',flags=(0,1,0,0,0)),outcome('z',flags=(0,0,0,0,1))])
 call('reported-context-before-rbf',candidates=low,results=[outcome('q',flags=(1,0,0,0,0),conflicts=[('m',(1,1))]),outcome('z',flags=(1,0,0,0,0))])
 call('contradictory-validation-and-missing-refused',candidates=low,results=[outcome('q',flags=(1,1,0,0,1)),outcome('z')],ok=False)
 call('both-high-forbid-any-report-conflict',candidates=high,results=[outcome('q',rate=(2**64-1,1),conflicts=[('m',(1,1))]),outcome('z',rate=(2**64-1,1),conflicts=[('n',(1,1))])])
 call('all-check-before-removal-last-equal-rate',candidates=low,results=[outcome('q',conflicts=[('m',(1,1)),('n',(317600,3154))]),outcome('z',conflicts=[('n',(317600,3154)),('m',(1,1))])])
 call('all-check-before-removal-last-missing-rate',candidates=low,results=[outcome('q',conflicts=[('m',(1,1)),('n',None)]),outcome('z',conflicts=[('n',None),('m',(1,1))])])
 call('zero-or-missing-incoming-rate',candidates=low,results=[outcome('q',rate=(1,0),conflicts=[('m',(1,1))]),outcome('z',rate=None,conflicts=[('n',(1,1))])])
 call('zero-conflicting-mass',candidates=low,results=[outcome('q',conflicts=[('m',(1,0))]),outcome('z')])
 call('f64-rounding-strict-tie-and-pass',candidates=low,results=[outcome('q',rate=(2**53+1,1),conflicts=[('m',(2**53,1))]),outcome('z',rate=(2**53+2,1),conflicts=[('n',(2**53,1))])])
 call('f64-u64-max-ratio-rounding-and-rational-equality',candidates=low,results=[outcome('q',rate=(2**64-1,2**64-1),conflicts=[('m',(2**64-2,2**64-1))]),outcome('z',rate=(10,3),conflicts=[('n',(20,6))])])
 call('duplicate-conflict-owner-refused',candidates=low,results=[outcome('q',conflicts=[('m',(1,1)),('m',(2,1))]),outcome('z')],ok=False)
 call('self-conflict-owner-refused',candidates=low,results=[outcome('q',conflicts=[('q',(1,1))]),outcome('z')],ok=False)
 call('invalid-reported-boolean',results=[outcome('q',flags=(2,0,0,0,1)),outcome('z')],ok=False)
 call('conflict-count-over-eight',candidates=low,results=[outcome('q',conflicts=[('f'+str(i),(1,1))for i in range(9)]),outcome('z')],ok=False)
 call('same-owner-refused',owners=(91,91),ok=False,expected_error='Distinct diagnostic owners')
 call('owner-zero-refused',owners=(0,92),ok=False)
 call('owner-overflow-refused',owners=(91,'18446744073709551616'),ok=False)
 call('owner-leading-zero-refused',owners=('091',92),ok=False)
 call('distinct-valid-owner-ids',owners=(93,94))
 call('max-u64-owner-valid',owners=(18446744073709551615,92))
 extraA=[f'f{i}'for i in range(4)];extraB=[f'f{i}'for i in range(4,8)];A=(aa[0]+extraA,aa[1]+extraA,aa[2]+[False]*4);B=(bb[0]+extraB,bb[1]+extraB,bb[2]+[False]*4)
 cap=call('max-24-lifecycle-events',left=A,right=B);assert cap['lifeReceipt']['revision']==24
 A2=(A[0]+['f8'],A[1]+['f8'],A[2]+[False]);call('over-24-lifecycle-events',left=A2,right=B,ok=False,expected_error='Malformed bounded revalidation bundle')
 call('first-no-notfound-pair-refused',left=(list('xy'),list('xy'),[True,True]),ok=False)
 call('invalid-owner-first-exact-wire-order',first_raw=mod(araw,1,req(list('yxzqmn'))),ok=False)
 call('second-owner-response-wrong-id',second_raw=mod(braw,2,reply('q',True)),ok=False)
 call('same-txid-altered-signed-witness-refused',first_raw=mod(araw,2,badw),ok=False,expected_error='Found content absent from exact signed historical archive')
 r0=bodies[11];tr=b.parse_tx(bytes.fromhex(r0['preimages'][1]));id=b.txid(tr);nf=env('transactionNotFound','id { bytes:'+octets(id)+' }');tx['outside']={'id':id,'found':env('transaction',b.txtext(tr)),'nf':nf,'notfound':nf};ax=(['outside','y','z','q','m','n'],['outside','y','z','q','m','n'],aa[2]);call('genuine-found-outside-pinned-four-block-source',left=ax,ok=False,expected_error='Found content absent from exact signed historical archive')
 for name,raw in [('wrong-outer-magic',b'BADMPR01'+normal[8:]),('outer-length-overflow',normal[:8]+le(0xffffffff,4)+normal[12:]),('nested-first-wrong-direction',normal[:22]+b'\x00'+normal[23:]),('truncated-final-record',normal[:-1]),('trailing-byte',normal+b'\x00'),('oversize-2MiB',normal+b'\x00'*2097153)]:call(name,ok=False,raw=raw)
 call('invalid-priority',candidates=[('z',2),('q',1)],ok=False)
 call('wrong-bundle-pin',bp_override='00'*32,ok=False)
 call('wrong-archive-pin',ap_override='00'*32,ok=False)
 badarch=a.work/'mutated-archive.bin';raw=ar[:-1]+bytes([ar[-1]^1]);badarch.write_bytes(raw);call('independently-repinned-mutated-archive-refused',archive=badarch,ap_override=sha(raw),ok=False,expected_error='Exact pinned archive proof refused')
 call('wrong-roster-pin',rp_override='00'*32,ok=False);call('wrong-lookahead-pin',look_override='00'*32,ok=False)
 call('mixed-active-generation-refused',state=mixed,ok=False)
 (mixed/'node-sync-active').write_bytes((a.latest/'node-sync-active').read_bytes());expected[mixed]=latest;unchanged()
 old=call('coherent-older-history-different-scope',state=a.older);assert old['peerReceipt']['scope']!=base['peerReceipt']['scope'] and old['peerReceipt']['pairPin']!=base['peerReceipt']['pairPin'] and old['items']==base['items']
 unchanged();result=dict(scope='independent two-owner historical-only transaction dependency revalidation and peer/lifecycle physical pins, no actual mempool or current history',nativeSha256=sha(a.node.read_bytes()),archiveBundlePin=ap,sourcePins=sourcepins,archiveMetadata=meta,provisionalSlots=slots,noncontextualMass=mass,originalLatestFilesUnchanged=70,originalOlderFilesUnchanged=29,caseCount=len(cases),allPassed=True,noPublicConnections=True,actualMempoolWritten=False,cases=cases,standardBundlePin=sha(normal),alternateBundlePin=sha(alternate));a.receipt.write_text(json.dumps(result,indent=2,sort_keys=True)+'\n');print('PASS',len(cases),'native independent revalidation cases',sha(a.receipt.read_bytes()))
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for n in ('node','source','latest','older','work','receipt','archive'):p.add_argument(n,type=Path)
 p.add_argument('--outer',required=True);p.add_argument('--protoc',type=Path,required=True);p.add_argument('--oracle',type=Path,required=True);run(p.parse_args())
