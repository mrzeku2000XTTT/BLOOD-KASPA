"""Actual isolated native trusted diagnostic and candidate-fixture regression."""
from pathlib import Path
import argparse,hashlib,importlib.util,json,os,re,selectors,signal,socket,subprocess,time
import wiretap as tap
H=Path(__file__).resolve().parent;P=H.parent
sha=tap.sha
HAND={16,17,19,20,50}
def load(n,p):
 s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def proc_cmd(exe,args,home,iso,max_s=25):
 t=time.monotonic()
 p=subprocess.run([str(exe)]+list(map(str,args)),cwd=home,env=iso.isolated_env(home),stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=max_s)
 return {'exit':p.returncode,'stdout':p.stdout.decode(),'stderr':p.stderr.decode(),'elapsed_ms':round((time.monotonic()-t)*1000)}
def count_server(log):
 m=re.search(r'TRUSTED END connections=(\d+) proofs=(\d+) trusted=(\d+) credits=(\d+)',log)
 assert m,log
 return dict(zip(('connections','proofs','trusted','credits'),map(int,m.groups())))
def records(r,dir,fields=None):
 return [q for q in r.events if q['direction']==dir and (fields is None or q.get('field')in fields)]
def application(r):
 pending_empty_addresses=0;app=[]
 for q in r.events:
  if q['direction']=='in' and q.get('field')==6 and q['raw']==b'\x32\x00':pending_empty_addresses+=1
  if q['direction']!='out' or q.get('field')in HAND:continue
  if q.get('field')==1 and q['raw']==b'\x0a\x00' and pending_empty_addresses>0:
   pending_empty_addresses-=1;continue # exact empty reply, never advertising an address
  app.append(q)
 return app
def assert_request_order(relay,wires):
 app=application(relay)
 assert [q['raw']for q in app]==wires,([(q.get('field'),q.get('request_id'),q.get('response_id'),q['raw'].hex())for q in app],[(q['direction'],q.get('field'),q['raw'].hex()[:70])for q in relay.events if q.get('field')not in (64,65)][:25],relay.inc.report())
 assert all(q['h2_stream_id']==1 for q in app)
 assert not relay.out.errors and relay.count==1
 return app
def oracle(source,protoc):
 proto=source/'protocol/p2p/proto/messages.proto'
 assert sha(proto.read_bytes())=='d75d4b0f4b3eb62412cca70aad33226e6d75a3cc5bb501bd3eca303a12a34eb3'
 def enc(x):return subprocess.check_output([protoc,'-I'+str(proto.parent),'--encode=protowire.KaspadMessage',proto.name],input=x)
 out=[enc(b'requestPruningPointProof {} request_id:71'),enc(b'requestPruningPointAndItsAnticone {} request_id:73'),enc(b'requestNextPruningPointAndItsAnticoneBlocks {}')]
 assert [x.hex()for x in out]==['820300b00647','c20200b00649','c20300']
 return out
def no_files(path):
 assert not [x for x in path.rglob('*')if x.is_file()],('client unexpectedly wrote durable files',path)
def run(a):
 iso=load('iso',P/'peer-rust-reference-loopback/isolation.py')
 prior=load('prior',P/'next-tn10-loopback-authority-regression/verify.py')
 assert os.getpid()==1;isolation,check=iso.activate(a.outer)
 try: os.sched_setaffinity(0,set(sorted(os.sched_getaffinity(0))[:2]))
 except OSError:pass
 a.work.mkdir()
 reqp,reqt,credit=oracle(a.source,a.protoc)
 capfile=P/'peer-pruning-wire-sync/ACTUAL-GENESIS-PROOF.json';raw=capfile.read_bytes();assert sha(raw)=='f1a4bd39db5ad68242619448e8b33fffdc78030885b6ac397251aca7ed6d9b8e'
 proof=json.loads(raw);genesis=proof['configured_genesis']
 refusalfile=P/'peer-pruning-wire-sync/ACTUAL-GENESIS-REFUSALS.json';raw=refusalfile.read_bytes();assert sha(raw)=='9316054909d53ad05b179c2fdf372a46c4d9b43e70114e3c11931d5ab54d1cd1'
 refusal=next(x for x in json.loads(raw)['cases']if x['mode']=='trusted-genesis')
 synth=json.loads((P/'next-tn10-trusted-wire-transport/FIXTURE-VECTORS.json').read_text());assert synth['point']!=genesis and len(synth['proof_frames'])==252
 cases=[]
 failures=[]
 def reference(name,exe,argmake,integrated=False,expected=None):
  check();d=a.work/name;d.mkdir();env=iso.isolated_env(d/'ref-home')
  assert sha(a.reference.read_bytes())=='1f5a7f21727488f0b579fd996a6b900c228a01a751fd05d9465c79cce4c80899'
  with socket.socket()as s:s.bind(('127.0.0.1',0));port=s.getsockname()[1]
  args=[str(a.reference),'--testnet','--netsuffix=10','--outpeers=0','--maxinpeers=1','--nodnsseed','--disable-upnp','--nogrpc',f'--listen=127.0.0.1:{port}','--appdir',str(d/'ref-home/data'),'--nologfiles','--async-threads=2','--ram-scale=0.1','--loglevel=debug']
  log=d/'reference.log'
  with log.open('w')as l:
   srv=subprocess.Popen(args,cwd=d/'ref-home',env=env,stdin=subprocess.DEVNULL,stdout=l,stderr=subprocess.STDOUT)
   try:
    ready=False
    for _ in range(200):
     assert srv.poll()is None
     assert log.stat().st_size<2*1024*1024
     check()
     if any(r.split()[1]==f'0100007F:{port:04X}'and r.split()[3]=='0A'for r in Path('/proc/net/tcp').read_text().splitlines()[1:]):ready=True;break
     time.sleep(.1)
    assert ready;check()
    home=d/'client-home';home.mkdir()
    with tap.Relay(a.outer,port)as relay:
     result=proc_cmd(exe,argmake(relay.port),home,iso)
     time.sleep(.15)
    assert result['exit']==0,(name,result)
    assert_request_order(relay,[reqp,reqt])
    arr=records(relay,'in',{64,65})
    assert len(arr)==252 and all(q['wire_sha256']==v['wire_sha256']for q,v in zip(arr,proof['frames']))
    tr=records(relay,'in',{22,47,66,67,51,37})
    assert len(tr)==2 and [q['field']for q in tr]==[47,22]
    assert [q['wire_sha256']for q in tr]==[r['wire_sha256']for r in refusal['actual_frames']]
    assert all(q['h2_stream_id']==1 for q in tr+arr)
    assert relay.events.index(arr[-1])<relay.events.index(application(relay)[1])<relay.events.index(tr[0])<relay.events.index(tr[1])
    assert relay.count==1 and not relay.inc.errors
    no_files(home);check()
    if integrated:
     r=[json.loads(l)for l in result['stdout'].splitlines()if l.startswith('{')];assert len(r)==1
     t=r[0];assert t['event']=='native-localhost-trusted-genesis-diagnostic' and t['currentBlocker']=='LocalGenesisCannotAdvance'
     assert t['proofPoint']==genesis and t['localPruningPoint']==genesis and t['proofChunks']==251 and t['proofRefs']==251
     assert t['trustedDiagnosticRequestField']==40 and t['trustedDiagnosticRoute']==73 and t['trustedHistoryRows']==1 and t['trustedRefusalField']==22
     assert t['trustedHistoryWireSha256']==tr[0]['wire_sha256'] and t['trustedRefusalWireSha256']==tr[1]['wire_sha256']
     for k in ['trustedComplete','trustedStateAuthenticated','snapshotRequestEligible','currentProofAuthenticated','nextTrustedRequestAllowed','nextSmtRequestAllowed','nextUtxoRequestAllowed','stateImportAllowed','publicNetworkStarted','synced']:assert t[k] is False,k
     assert t['postTransferAuthorityRechecked'] is True
     assert t['target']==expected['target'] and t['declaredPruningPoint']==expected['declared'] and t['generation']==expected['generation']
    else:
     assert 'false' in result['stdout'] and ('refus' in result['stdout'].lower() or 'genesis' in result['stdout'].lower()),result
   finally:
    srv.send_signal(signal.SIGINT)
    try:srv.wait(timeout=10)
    except subprocess.TimeoutExpired:srv.kill();srv.wait()
  witnesses=[line for line in log.read_text().splitlines()if any(x in line for x in ('Sent pruning point proof','Built headers proof','Registering p2p flows','pruning point is genesis'))]
  assert srv.returncode==0 and any('Sent pruning point proof'in x for x in witnesses)
  cases.append({'case':name,'reference':True,'genuine_proof_frames_exact':252,'real_history_refusal_frames_exact':2,'result':result,'wiretap':relay.report(),'witnesses':witnesses})
  print('PASS',name,'same stream field48 -> field40 -> exact history+Reject',flush=True)
 def fixture(mode):
  check();d=a.work/('fixture-'+mode);d.mkdir();home=d/'client-home';home.mkdir()
  srv=subprocess.Popen([str(a.binary),'serve-fixture',mode],cwd=d,env=iso.isolated_env(d/'srv-home'),stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
  sel=selectors.DefaultSelector();sel.register(srv.stdout,selectors.EVENT_READ);buf=b''
  try:
   buf=prior.wait_line(srv,sel,buf,r'READY \d+',15);port=int(re.search(r'READY (\d+)',buf.decode())[1])
   with tap.Relay(a.outer,port)as relay:
    result=proc_cmd(a.binary,['fixture-client',relay.port,3000 if mode in ('trusted-timeout','trusted-no-credit-reply') else 20000],home,iso)
    log=prior.finish_server(srv,buf,timeout=25)
    time.sleep(.1)
   stats=count_server(log);assert stats['connections']==1
   no_files(home);check()
   app=application(relay);inproof=records(relay,'in',{64,65});intr=records(relay,'in',{22,47,66,67,51,37})
   assert all(q['h2_stream_id']==1 for q in app+inproof+intr)
   assert stats['proofs']==1 and len(app)>0 and app[0]['raw']==reqp
   if mode=='normal':
    assert result['exit']==0,(mode,result,log)
    assert_request_order(relay,[reqp,reqt,credit])
    assert stats=={'connections':1,'proofs':1,'trusted':1,'credits':1},stats
    assert len(inproof)==252 and all(q['wire_sha256']==v['sha256']for q,v in zip(inproof,synth['proof_frames']))
    expected=synth['first_batch']+synth['last_batch']
    assert len(intr)==105 and all(q['wire_sha256']==v['sha256']for q,v in zip(intr,expected))
    ent=records(relay,'in',{51});ci=relay.events.index(app[-1]);assert len(ent)==100
    assert len([q for q in ent if relay.events.index(q)<ci])==99
    assert ci<relay.events.index(ent[-1])<relay.events.index(intr[-1])
    assert all(q.get('response_id')==73 for q in intr)
    assert relay.events.index(inproof[-1])<relay.events.index(app[1])<relay.events.index(intr[0])
    assert 'SYNTHETIC TRUSTED CAPTURE history=2 metadata=3 entries=100 full=1 credits=1' in result['stdout'] and 'current_admission=false' in result['stdout'],result
    category='structural-positive'
   elif mode.startswith('proof-'):
    assert result['exit']==2,(mode,result,log)
    assert_request_order(relay,[reqp]);assert stats['trusted']==0 and stats['credits']==0
    expected={'proof-incomplete':'Incomplete','proof-wrong-route':'Route','proof-wrong-point':'Proof'}[mode]
    assert f'TRUSTED REFUSED {expected}' in result['stdout'],(mode,result)
    if mode=='proof-wrong-point':assert len(inproof)==252 and all(q['wire_sha256']==v['wire_sha256']for q,v in zip(inproof,proof['frames']))
    category='proof-refusal-before-trusted'
   elif mode=='trusted-missing-credit':
    # Record the concrete pre-sent Done ordering. If a client reports success
    # after a Done observed before credit, this is an integration regression;
    # do not convert it into a passing result or imply structural authority.
    assert stats['trusted']==1
    c=next((q for q in app if q.get('field')==56),None);done=next((q for q in intr if q.get('field')==37),None)
    premature=c is not None and done is not None and relay.events.index(done)<relay.events.index(c)
    if result['exit']==0:
     assert premature,(mode,result,'expected observer to witness pre-credit terminal')
     failures.append('premature-terminal accepted after local credit reorder')
     category='BUG-premature-terminal-accepted'
    else:assert result['exit']==2;category='terminal-refusal'
    assert [q['raw']for q in app]in ([reqp,reqt],[reqp,reqt,credit])
   else:
    assert result['exit']==2,(mode,result,log)
    expected={'trusted-wrong-route':'Capture.Route','trusted-early-done':'Capture.Incomplete','trusted-disconnect':'Incomplete','trusted-timeout':'Timeout','trusted-bad-merkle':'Capture.Malformed','trusted-wrong-point':'Capture.History','trusted-duplicate':'Capture.Metadata','trusted-order':'Capture.Order','trusted-oversize':'Bounds','trusted-no-credit-reply':'Timeout'}[mode]
    assert f'TRUSTED REFUSED {expected}' in result['stdout'],(mode,result,log)
    assert len(inproof)==252 and all(q['wire_sha256']==v['sha256']for q,v in zip(inproof,synth['proof_frames']))
    if mode=='trusted-no-credit-reply':
     assert_request_order(relay,[reqp,reqt,credit]);assert stats['trusted']==1 and stats['credits']==1
     assert len(intr)==103 and sum(q['field']==51 for q in intr)==99 and not any(q['field']==37 for q in intr)
     assert relay.events.index(intr[-1])<relay.events.index(app[-1])
    else:
     assert_request_order(relay,[reqp,reqt]);assert stats['trusted']==1 and stats['credits']==0
    if mode=='trusted-oversize':
     assert relay.inc.report()['partial_declared_bytes']==2097153 or any(q['wire_bytes']==2097153 for q in relay.inc.records),(relay.inc.report(),mode)
    category='trusted-refusal'
   if mode in ('trusted-timeout','trusted-no-credit-reply'):assert 'timeout' in (result['stdout']+result['stderr']).lower() and result['elapsed_ms']<=5000
   cases.append({'case':'fixture-'+mode,'category':category,'result':result,'server':stats,'server_log':log,'wiretap':relay.report()})
   print('OBSERVED' if category.startswith('BUG')else 'PASS',mode,category,stats,flush=True)
  finally:
   sel.close()
   if srv.poll()is None:srv.terminate();srv.wait(timeout=5)
 # Independent actual pinned Rust daemon, not a replay pretending to be official.
 if not a.skip_standalone:
  reference('reference-actual-genesis',a.binary,lambda port:['reference-genesis',port])
  for mode in a.modes:fixture(mode)
 else:assert a.integrated,'skip-standalone requires actual integrated client'
 # Optional actual combined native runtime through exactly the persisted state
 # authority gate, using immutable archived source and disposable copied state.
 if a.integrated:
  assert a.old and a.latest
  old_tree=prior.tree(a.old);latest_tree=prior.tree(a.latest);assert len(old_tree)==29 and len(latest_tree)==70
  # Production integrated binary must not embed synthetic trusted fixture vectors.
  vector_src=(P/'next-tn10-trusted-inbound-framing/vectors.blood').read_text()
  vector_manifest=json.loads((P/'next-tn10-trusted-inbound-framing/VECTORS.json').read_text())['vectors']
  prod=a.integrated.read_bytes();absent=0
  for key in ('history73','chunk_a73','chunk_b73','pp73','tail_batch_1','tail_batch_99'):
   match=re.search(r'priv fn v_'+key+r'\(\)->Vec<u8> \{ (\[[0-9, ]+\]) \}',vector_src)
   assert match,key
   fixture=bytes(json.loads(match[1]));assert sha(fixture)==vector_manifest[key]['sha256']
   assert fixture not in prod and fixture.hex().encode() not in prod,'synthetic frame embedded in reference-only client'
   absent+=1
  run=prior.copy(a.latest,a.work/'integrated-state');baseline=prior.tree(run)
  m=json.loads((P/'tn10-public-capture24-adapter/fixture-manifest.json').read_text());target=m['target_id'];generation=m['generations'][7]['generation'];look=m['reference_pin']
  assert (run/'node-sync-active').read_bytes()[8:40].hex()==generation
  roster=a.latest/'split/consumer/expanded24.roster';rp=m['files'][roster.name]['sha256'];assert sha(roster.read_bytes())==rp
  declared=json.loads((P/'tn10-current-checkpoint-import-gate/oracle.json').read_text())['current'][0]['declared_pruning']
  def f(z):return 'blockLocatorHashes {bytes:"'+''.join(chr(92)+'%03o'%b for b in bytes.fromhex(z))+'"}'
  loc=subprocess.check_output([a.protoc,'-I'+str(a.source/'protocol/p2p/proto'),'--encode=protowire.KaspadMessage','messages.proto'],input=('ibdChainBlockLocator {'+f(target)+f(declared)+'}').encode())
  locator=a.work/'locator.pbuf';locator.write_bytes(loc);lp=sha(loc)
  reference('integrated-actual-genesis',a.integrated,lambda port:['--offline-acquire',run/'node',roster,rp,'loopback-trusted-diagnostic',look,locator,lp,port,'--genesis-diagnostic-only'],True,{'target':target,'declared':declared,'generation':generation})
  assert prior.tree(a.old)==old_tree and prior.tree(a.latest)==latest_tree and prior.tree(run)==baseline
  assert {str(p.relative_to(run))for p in run.rglob('*')}==set(baseline)
  assert sha(roster.read_bytes())==rp and sha(locator.read_bytes())==lp
  state={'original_old_unchanged':len(old_tree),'original_latest_unchanged':len(latest_tree),'disposable_copy_unchanged':len(baseline),'synthetic_long_fixture_frames_absent_from_integrated_binary':absent}
 else:state=None
 check()
 a.receipt.write_text(json.dumps({'scope':'fresh isolated native loopback only; genuine historical reference refusal and explicitly synthetic structural fixture, never current authority or state import','isolation':isolation,'native_binary_sha256':sha(a.binary.read_bytes()),'reference_binary_sha256':sha(a.reference.read_bytes()),'integrated_binary_sha256':sha(a.integrated.read_bytes())if a.integrated else None,'request_bytes':[v.hex()for v in (reqp,reqt,credit)],'cases':cases,'state':state,'failures':failures},indent=2)+'\n')
 print('COMPLETED',len(cases),'cases; observed regressions:',failures,flush=True)
 return 1 if failures else 0
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for n in ['binary','reference','source','work','receipt']:p.add_argument(n,type=Path)
 p.add_argument('--outer',required=True);p.add_argument('--protoc',required=True);p.add_argument('--integrated',type=Path);p.add_argument('--old',type=Path);p.add_argument('--latest',type=Path)
 p.add_argument('--skip-standalone',action='store_true')
 p.add_argument('--modes',nargs='+',default=['normal','proof-incomplete','proof-wrong-route','proof-wrong-point','trusted-wrong-route','trusted-early-done','trusted-disconnect','trusted-timeout','trusted-bad-merkle','trusted-wrong-point','trusted-duplicate','trusted-order','trusted-oversize','trusted-no-credit-reply'])
 raise SystemExit(run(p.parse_args()))
