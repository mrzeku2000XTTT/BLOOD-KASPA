from pathlib import Path
import argparse,ast,hashlib,importlib.util,json,os,select,signal,socket,subprocess,time
from verify_independent_tx_math import sha,load,tree
def run(a):
 P=a.source/'blood-port';prior=load('prior_state',P/'next-tn10-loopback-authority-regression/verify.py','42c6927e8b542a4ee0bcf079f72399f2c533b4da84b204617a29b675d4d8bb7d');iso=load('prior_isolation',P/'peer-rust-reference-loopback/isolation.py','7e42261c62ceb410fa3be62a36c287272d7e2800713c859f29ba43b52b98a66c');tap=load('prior_wiretap',P/'next-tn10-trusted-native-regression/wiretap.py','d01fc3dd296b22c3a9a2d9c6a04d140fd557df380d34cf65db13cafb6964a2b0')
 assert os.getpid()==1;isolation,check=iso.activate(a.outer)
 p=a.prior_dir/'verify_independent_relay.py';src=p.read_text();assert sha(p.read_bytes())=='635725f1800399698f9c1714632a4942eaaabdfb46e778e94d6a2c67529f94ee'
 nodes=ast.parse(src).body;helpers=[n for n in nodes if isinstance(n,(ast.ClassDef,ast.FunctionDef))and n.name in ('packets','listening','app_records','RaceRelay')];assert len(helpers)==4
 helper='\n\n'.join(ast.get_source_segment(src,n)for n in helpers);assert helper.count("q.get('field')==2 for q in obs.records[start:]")==1;helper=helper.replace("q.get('field')==2 for q in obs.records[start:]","q.get('field')==21 for q in obs.records[start:]")
 ns={'Path':Path,'socket':socket,'select':select,'tap':tap};exec(compile(helper,'pinned wiretap helpers with only field21 race terminal','exec'),ns);packets=ns['packets'];listening=ns['listening'];app_records=ns['app_records'];RaceRelay=ns['RaceRelay']
 ar=a.prior_dir/'independent-relay-receipt.json';assert sha(ar.read_bytes())=='5bf7a2ffe527300e3cb9378845d991a661f6985715846e85af051439f89b0443';oldref=json.loads(ar.read_text());oldwire=list(map(bytes.fromhex,oldref['exact_messages_hex']));assert len(oldwire)==10
 txid=oldref['genesis_transaction_id'];assert txid=='420e71223b832f15d4d4ad36d0530e4a62ef6c4c18682cad27a9f28743f01057'
 b=bytes.fromhex(txid);octets='"'+''.join(chr(92)+f'{x:03o}'for x in b)+'"';proto=a.source/'protocol/p2p/proto/messages.proto';assert sha(proto.read_bytes())=='d75d4b0f4b3eb62412cca70aad33226e6d75a3cc5bb501bd3eca303a12a34eb3'
 def enc(t):return subprocess.check_output([str(a.protoc),'-I'+str(proto.parent),'--encode=protowire.KaspadMessage',proto.name],input=t.encode())
 inv=enc('invTransactions { ids { bytes:'+octets+' } }');req=enc('requestTransactions { ids { bytes:'+octets+' } }');nf=enc('transactionNotFound { id { bytes:'+octets+' } }');expected_wire=oldwire+[req,nf]
 assert sha(a.reference.read_bytes())=='1f5a7f21727488f0b579fd996a6b900c228a01a751fd05d9465c79cce4c80899'
 latest=tree(a.latest);older=tree(a.older);orig=json.loads((P/'tn10-unified-capture24-runtime/VERIFICATION.json').read_text())['files'];assert latest==orig and len(latest)==70 and len(older)==29
 marks={'node-sync-active':'2205bd07618caf830be10cc543ed11d53f7dd845b0e5bf108b6f83b479caee7a','node-catalog-active.manifest':'b9f9b5d1b6c87b9960d9999b0cd70faf648434aa97beaba98d949c5185a128f4','node-lifecycle':'a57f347556583743092537cdf40411551c622341025e61a34dab920b44800966','node-sync-intent':'6cf55263e0ca1f16804d41cbac610110984b2b7eefd3db2f0f0af7a0cfbd1618'};assert all(older[k]==v for k,v in marks.items()) and all(latest[k]==v for k,v in older.items()if k not in marks)
 roster=a.latest/'split/consumer/expanded24.roster';rp=sha(roster.read_bytes());assert rp=='77c9dea3264201dfcaab2ca7532365b5a3dea0c1144906b496657d9ef4bad534';look='19c65ac72d3315d322f8900d7b04e527a4eabe5e582981f5b0e73e1c575a37e2'
 oracle=json.loads((P/'tn10-current-checkpoint-import-gate/oracle.json').read_text())['current'][0];a.work.mkdir();cases=[]
 def new(name):d=a.work/name;d.mkdir();s=prior.copy(a.latest,d/'state');h=d/'client-home';h.mkdir();return d,s,h
 def check_tree(s,want,home):assert tree(s)==want and tree(a.latest)==latest and tree(a.older)==older and sha(roster.read_bytes())==rp and not [p for p in home.rglob('*')if p.is_file()];check()
 def cmd(s,port):return [str(a.node),'--offline-acquire',str(s/'node'),str(roster),rp,'loopback-tx-notfound-diagnostic',look,str(port),'--genesis-diagnostic-only']
 def call(args,s,home):
  t=time.monotonic();q=subprocess.run(args,cwd=s,env=iso.isolated_env(home),stdin=subprocess.DEVNULL,capture_output=True,text=True,timeout=26);return dict(exit=q.returncode,stdout=q.stdout,stderr=q.stderr,elapsedMs=round((time.monotonic()-t)*1000))
 def preflight(name,mutate,expected_error=None,stale=False):
  d,s,h=new(name)
  if stale:prior.replace(s,{'node-sync-active':(a.older/'node-sync-active').read_bytes()})
  before=tree(s)
  with listening()as listener:
   args=cmd(s,listener.getsockname()[1]);mutate(args);pt=packets();r=call(args,s,h)
   assert packets()==pt and not select.select([listener],[],[],0)[0]
  assert r['exit']==2 and not r['stdout'] and r['stderr'],r
  if expected_error:assert expected_error in r['stderr'],r
  check_tree(s,before,h)
  if stale:prior.replace(s,prior.marker_snapshot(a.latest));check_tree(s,latest,h)
  cases.append(dict(name=name,result=r,connections=0,packetsUnchanged=True));print('PASS',name,flush=True)
 sf=lambda i,v:lambda x:x.__setitem__(i,v)
 preflight('missing-diagnostic-flag',lambda x:x.pop(),'Expected loopback-tx-notfound-diagnostic')
 preflight('incorrect-diagnostic-flag',sf(8,'--current'),'Expected loopback-tx-notfound-diagnostic')
 preflight('nonliteral-port',sf(7,'n-testnet-10.kaspa.ws'),'Invalid literal localhost port')
 preflight('wrong-roster-pin',sf(4,'00'*32))
 preflight('wrong-lookahead-pin',sf(6,'00'*32))
 preflight('mixed-generation-before-socket',lambda x:None,stale=True)
 keys=('locatorRequestSha256','locatorResponseSha256','headerRequestSha256','doneHeadersSha256','fullRequestSha256','fullResponseSha256','splitRequestSha256','splitResponseSha256','relayRequestSha256','relayResponseSha256','txRequestSha256','txResponseSha256')
 for name,race in [('genuine-reference-blank-notfound',False),('stale-after-actual-notfound-before-forwarding',True)]:
  d,s,h=new(name);rh=d/'ref-home';rh.mkdir()
  with listening()as local:port=local.getsockname()[1]
  args=[str(a.reference),'--testnet','--netsuffix=10','--outpeers=0','--maxinpeers=1','--nodnsseed','--disable-upnp','--nogrpc',f'--listen=127.0.0.1:{port}','--appdir',str(rh/'data'),'--nologfiles','--async-threads=2','--ram-scale=0.1','--loglevel=debug'];log=d/'reference.log'
  with log.open('w')as out:
   proc=subprocess.Popen(args,cwd=rh,env=iso.isolated_env(rh),stdin=subprocess.DEVNULL,stdout=out,stderr=subprocess.STDOUT)
   try:
    ready=False
    for _ in range(200):
     assert proc.poll()is None and log.stat().st_size<2*1024*1024;check()
     if any(line.split()[1]==f'0100007F:{port:04X}'and line.split()[3]=='0A'for line in Path('/proc/net/tcp').read_text().splitlines()[1:]):ready=True;break
     time.sleep(.1)
    assert ready;swapped={}
    def hook():
     check_tree(s,latest,h);prior.replace(s,prior.marker_snapshot(a.older));swapped.update(tree(s));assert (s/'node-sync-active').read_bytes()==(a.older/'node-sync-active').read_bytes()
    relay=RaceRelay(a.outer,port,hook)if race else tap.Relay(a.outer,port)
    with relay:r=call(cmd(s,relay.port),s,h);time.sleep(.1)
    assert not relay.out.errors and not relay.inc.errors and relay.count==1 and not relay.error,relay.report()
    oa=app_records(relay);ia=[q for q in relay.events if q['direction']=='in'and q.get('field')not in (1,6,16,17,19,20,50)]
    assert [q['raw']for q in oa]==expected_wire[::2] and [q['raw']for q in ia]==expected_wire[1::2] and [q['field']for q in oa]==[53,45,26,58,10,12] and [q['field']for q in ia]==[54,43,13,57,2,21],relay.report()
    assert all(q['h2_stream_id']==1 for q in oa+ia);assert all(relay.events.index(oa[i])<relay.events.index(ia[i]) and (i==5 or relay.events.index(ia[i])<relay.events.index(oa[i+1]))for i in range(6))
    assert not any(q.get('field')in (3,15)for q in relay.events),'actual INV or transaction broadcast not allowed'
    if race:
     assert relay.raced and swapped and r['exit']==2 and not r['stdout'] and 'Stale or changed authority after transaction diagnostic'in r['stderr'],r
     check_tree(s,swapped,h);prior.replace(s,prior.marker_snapshot(a.latest));check_tree(s,latest,h)
    else:
     assert r['exit']==0,r;t=json.loads(r['stdout']);assert t['event']=='native-localhost-genesis-tx-notfound-diagnostic' and t['transactionId']==txid and t['responseKind']=='ReportedNotFound'
     for k,w in zip(keys,expected_wire):assert t[k]==sha(w),(k,t[k],sha(w))
     assert t['syntheticUnsentInventorySha256']==sha(inv) and [t[k]for k in ('requestField','responseField','requestRoute','responseRoute')]==[12,21,0,0]
     for k in ('actualReferenceRequestResponseObserved','syntheticLocalInvForDiagnostic','reportedPolicyOnly','postTransferAuthorityRechecked'):assert t[k]is True,k
     for k in ('actualInvObserved','notFoundProvesAbsence','localTxStatusAuthenticated','actualMempoolWritten','mempoolAdmissionAllowed','broadcastAllowed','txSubmitted','currentAdmissionAllowed','stateImportAllowed','stateWritten','publicNetworkStarted','synced'):assert t[k]is False,k
     j=t['lifecycle'];assert [j[k]for k in ('owner','token','requested','responses','transactionReleases','notFoundReleases','released','retainedSuccessor','activeIds','activeJobs')]==[1,1,1,1,0,1,1,0,0,0] and j['phaseFinished']
     assert not any(j[k]for k in ('requestScopeAuthenticated','actualRequestsAllowed','localMempoolAuthenticated','admissionAllowed','synced'))
     for k,v in dict(generation=oracle['generation'],sourcePin=oracle['source_pin'],catalog=oracle['catalogue'],candidateReviewPin=oracle['review_pin']).items():assert t[k]==v,(k,t[k],v)
     check_tree(s,latest,h)
   finally:
    proc.send_signal(signal.SIGINT)
    try:proc.wait(timeout=10)
    except subprocess.TimeoutExpired:proc.kill();proc.wait()
  assert proc.returncode==0;cases.append(dict(name=name,result=r,wiretap=relay.report(),staleAfterFinalResponse=race,oldMarkersRestored=race));print('PASS',name,flush=True)
 a.receipt.write_text(json.dumps(dict(scope='genuine isolated official configured-genesis exact NotFound read + stale authority; no public link, unsolicited INV, transaction broadcast or mempool admission',nativeSha256=sha(a.node.read_bytes()),referenceSha256=sha(a.reference.read_bytes()),isolation=isolation,priorReceiptSha256=sha(ar.read_bytes()),exactMessagesHex=[x.hex()for x in expected_wire],txid=txid,syntheticUnsentInventorySha256=sha(inv),originalLatestFilesUnchanged=70,originalOlderFilesUnchanged=29,cases=cases),indent=2)+'\n');print('PASS',len(cases),'independent actual NotFound/preflight cases',sha(a.receipt.read_bytes()))
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for n in ('node','reference','source','latest','older','work','receipt','prior_dir'):p.add_argument(n,type=Path)
 p.add_argument('--outer',required=True);p.add_argument('--protoc',type=Path,required=True);run(p.parse_args())
