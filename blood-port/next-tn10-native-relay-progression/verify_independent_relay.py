"""Actual reference-only native IBD diagnostic and stale transcript authority QA."""
from pathlib import Path
import argparse,hashlib,importlib.util,json,os,re,select,signal,socket,subprocess,time
H=Path(__file__).resolve().parent;P=Path(os.environ["BLOOD_QA_SOURCE"])/"blood-port"
sha=lambda b:hashlib.sha256(b).hexdigest()
HELPER_PINS={
'next-tn10-trusted-native-regression/wiretap.py':'d01fc3dd296b22c3a9a2d9c6a04d140fd557df380d34cf65db13cafb6964a2b0',
'next-tn10-loopback-authority-regression/verify.py':'42c6927e8b542a4ee0bcf079f72399f2c533b4da84b204617a29b675d4d8bb7d',
'peer-rust-reference-loopback/isolation.py':'7e42261c62ceb410fa3be62a36c287272d7e2800713c859f29ba43b52b98a66c'}
def load(n,p):
 assert sha(p.read_bytes())==HELPER_PINS[str(p.relative_to(P))],p
 s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
tap=load('prior_tap',P/'next-tn10-trusted-native-regression/wiretap.py')
def packets():
 row=Path('/proc/net/dev').read_text().splitlines()[2].split(':')[1].split()
 return tuple(map(int,(row[0],row[1],row[8],row[9])))
def listening():
 s=socket.socket(socket.AF_INET,socket.SOCK_STREAM);s.bind(('127.0.0.1',0));s.listen(4);s.setblocking(False);return s
def app_records(relay):
 out=[];waiting=0
 for q in relay.events:
  if q['direction']=='in'and q.get('field')==6 and q['raw']==bytes.fromhex('3200'):waiting+=1
  if q['direction']!='out' or q.get('field')in (16,17,19,20,50):continue
  if q.get('field')==1 and q['raw']==bytes.fromhex('0a00')and waiting>0:waiting-=1;continue
  out.append(q)
 return out
class RaceRelay(tap.Relay):
 """Identical local relay; hold exact observed final relay Block2 while swapping test markers."""
 def __init__(self,outer,target_port,hook):
  super().__init__(outer,target_port);self.hook=hook;self.raced=False
 def relay(self):
  a=b=None
  try:
   while not self.stop.is_set():
    try:a,addr=self.listener.accept();break
    except socket.timeout:continue
   if a is None:return
   tap.require(addr[0]=='127.0.0.1','non-loopback source');self.count=1
   b=socket.create_connection(('127.0.0.1',self.target_port),timeout=2)
   for s in (a,b):s.settimeout(2)
   readable=[a,b]
   while readable and not self.stop.is_set():
    rr,_,_=select.select(readable,[],[],.1)
    for s in rr:
     target=b if s is a else a
     data=s.recv(65536)
     if not data:
      readable.remove(s)
      try:target.shutdown(socket.SHUT_WR)
      except OSError:pass
      continue
     obs=self.out if s is a else self.inc
     start=len(obs.records);obs.feed(data)
     if s is b and not self.raced and any(q.get('field')==2 for q in obs.records[start:]):
      # The bytes are already genuinely received from the reference, but
      # not forwarded to the Blood client until copied state is replaced.
      self.hook();self.raced=True
     try:target.sendall(data)
     except (BrokenPipeError,ConnectionResetError):return
  except (OSError,RuntimeError,AssertionError)as e:self.error=f'{type(e).__name__}: {e}'
  finally:
   for s in (a,b):
    if s:s.close()
def run(a):
 prior=load('prior_qa',P/'next-tn10-loopback-authority-regression/verify.py')
 iso=load('isolation',P/'peer-rust-reference-loopback/isolation.py')
 assert os.getpid()==1;isolation,check=iso.activate(a.outer)
 try:os.sched_setaffinity(0,set(sorted(os.sched_getaffinity(0))[:2]))
 except OSError:pass
 old_tree=prior.tree(a.old);latest_tree=prior.tree(a.latest);assert len(old_tree)==29 and len(latest_tree)==70
 manifest=json.loads((P/'tn10-public-capture24-adapter/fixture-manifest.json').read_text())
 target=manifest['target_id'];look=manifest['reference_pin'];generation=manifest['generations'][7]['generation'];older=manifest['generations'][1]['generation']
 assert (a.old/'node-sync-active').read_bytes()[8:40].hex()==older and (a.latest/'node-sync-active').read_bytes()[8:40].hex()==generation
 roster=a.latest/'split/consumer/expanded24.roster';rp=manifest['files'][roster.name]['sha256'];assert sha(roster.read_bytes())==rp
 cap=(P/'peer-pruning-wire-sync/ACTUAL-GENESIS-PROOF.json').read_bytes();assert sha(cap)=='f1a4bd39db5ad68242619448e8b33fffdc78030885b6ac397251aca7ed6d9b8e'
 g=json.loads(cap)['configured_genesis'];gbytes=bytes.fromhex(g)
 proto=a.source/'protocol/p2p/proto/messages.proto';assert sha(proto.read_bytes())=='d75d4b0f4b3eb62412cca70aad33226e6d75a3cc5bb501bd3eca303a12a34eb3'
 def enc(txt):return subprocess.check_output([a.protoc,'-I'+str(proto.parent),'--encode=protowire.KaspadMessage',proto.name],input=txt.encode())
 octets='"'+''.join(chr(92)+f'{b:03o}'for b in gbytes)+'"'
 req53=enc('requestIBDChainBlockLocator {}');resp54=enc('ibdChainBlockLocator { blockLocatorHashes { bytes:'+octets+' } }')
 req45=enc('requestHeaders { lowHash { bytes:'+octets+' } highHash { bytes:'+octets+' } }');done43=enc('DoneHeaders {}')
 assert done43.hex()=='da0200' and req53.hex()=='aa0300'
 # Exact real archived old header empty-range behavior; not current state.
 oracle=json.loads((P/'next-tn10-ibd-header-regression/fixture-receipt.json').read_text());assert oracle['vectors']['request_genesis0']['sha256']==sha(req45)
 req26=enc('requestIBDBlocks { hashes { bytes:'+octets+' } } request_id:23')
 req58=enc('requestBlockBodies { hashes { bytes:'+octets+' } } request_id:24')
 capbody=(P/'peer-sync-checkpoint/fixtures/genesis-capture.json').read_bytes();assert sha(capbody)=='6f2b0efca7c190fec5860f9c0a1512918a657cef51961f0dfcc1d2082e596f70'
 caps={(q['field'],q['route']):bytes.fromhex(q['wire_hex'])for q in json.loads(capbody)['frames']}
 assert caps[54,0]==resp54 and caps[43,0]==done43
 resp13=caps[13,23];resp57=caps[57,24]
 old_body=(P/'next-tn10-ibd-body-regression/NATIVE-VERIFICATION.json').read_bytes();assert sha(old_body)=='bee0bf2cb64f4750cbf3dd5609effa1d0fb8f0b3800ee164a6b957978080a559'
 prior_body=json.loads(old_body);assert prior_body['exact_messages_hex']==[v.hex()for v in (req53,resp54,req45,done43,req26,resp13,req58,resp57)]
 def fields(raw):
  out=[];p=0
  while p<len(raw):
   tag,p=tap.varint(raw,p);w=tag&7
   if w==0:b,p=tap.varint(raw,p)
   elif w==2:
    n,p=tap.varint(raw,p);assert n<=len(raw)-p;b=raw[p:p+n];p+=n
   else:raise AssertionError('unexpected protobuf type')
   out.append((tag>>3,b))
  return out
 blk=fields(dict(fields(resp13))[13]);header=dict(blk)[1];txs=[b for k,b in blk if k==2];split=[b for k,b in fields(dict(fields(resp57))[57])if k==1]
 assert len(txs)==1 and txs==split
 tx=dict(fields(txs[0]));assert set(tx)<=set([1,4,5,6,8,9]) and all(tx.get(k,0)==0 for k in (1,4,6,9))
 subnet=dict(fields(tx[5]))[1];assert subnet==bytes([1])+bytes(19)
 canonical=bytes(2+8+8+8)+subnet+bytes(8)+len(tx[8]).to_bytes(8,'little')+tx[8]
 txfull=hashlib.blake2b(canonical,key=b'TransactionHash',digest_size=32).hexdigest();txid=hashlib.blake2b(canonical,key=b'TransactionID',digest_size=32).hexdigest();root=txfull
 assert dict(fields(dict(fields(header))[3]))[1].hex()==root and txfull==prior_body['genesis_full_transaction_hash'] and txid==prior_body['genesis_transaction_id']
 req10=enc('requestRelayBlocks { hashes { bytes:'+octets+' } } request_id:400')
 arly=(P/'node-relay-reference-intake/VERIFICATION.json').read_bytes();assert sha(arly)=='21c43697ac895f12ede8388229ff9810dca0a2082c3d673d47584a447654acf7'
 rows=next(x['actual_frames']for x in json.loads(arly)['cases']if x['protocol']==11)
 raw=next(x for x in rows if x['field']==2 and x['route']==400);resp2=bytes.fromhex(raw['wire_hex']);assert sha(resp2)==raw['sha256']=='0b960d05059353a3c92714ce4c41900fe6a3f13dd217796c3541b76bc1a996b0'
 assert sha(req10)=='6a0b535b69d78d8eb340f53b419f881034c0a94fa49fa28acce234d0f6fbbbef'
 relayblk=fields(dict(fields(resp2))[2]);assert dict(relayblk)[1]==header and [b for k,b in relayblk if k==2]==txs

 ar=(P/'next-tn10-authority-regression/VERIFICATION.json').read_bytes();assert sha(ar)=='f607b43ed7b0e75cc24761cb2cecbbd006ccd0c67e933fdae7e5a4e0dd495089'
 old_oracle=next(x['output']for x in json.loads(ar)['reports']if x['test']=='coherent-older-baseline');new_oracle=next(x['output']for x in json.loads(ar)['reports']if x['test']=='coherent-new-baseline')
 def guard(t,is_old=False):
  o=old_oracle if is_old else new_oracle;gen=manifest['generations'][1 if is_old else 7]
  for k in ('target','generation','sourcePin','candidateReviewPin','lifecycleDigest'):assert t[k]==o[k],(k,t)
  assert t['catalog']==gen['catalog'] and t['protocol']==11 and t['localGenesis']==g
  assert t['currentBlocker']=='NeedCompletePeerProof' and t['candidateIsolatedBodyPresent'] and t['candidateBodyDigest']=='50bf0940b4ef9a90b88e6465994400ed512682257140d11dc8ba4fba1dc79473'
  parent='8921b1441f78465bfb500c5a9c189835b2474005f1257e188ca0170950368479'
  assert t['directParents']==t['missingAuthenticatedOrphanParents']==[parent] and t['orphanParentPreflightBlocked']
  assert t['currentMissingBodyQueryRefused'] and t['currentMissingBodyCount'] is None and t['orphanRevalidationResults'] is None
  for k in ('currentMissingBodyIndexAuthenticated','orphanExecutorAvailable','orphanRevalidationAttempted','orphanQueueAuthority','currentCompleteAllowed','currentAdmissionAllowed','stateImportAllowed','stateWritten','publicNetworkStarted','synced'):assert t[k] is False,(k,t)
  assert t['postTransferAuthorityRechecked'] is True
 assert sha(a.reference.read_bytes())=='1f5a7f21727488f0b579fd996a6b900c228a01a751fd05d9465c79cce4c80899'
 a.work.mkdir();cases=[]
 def new_state(d):
  d.mkdir();s=prior.copy(a.latest,d/'state');home=d/'client-home';home.mkdir()
  return s,home
 def check_state(s,expected):
  assert prior.tree(s)==expected and prior.tree(a.old)==old_tree and prior.tree(a.latest)==latest_tree
  assert {str(p.relative_to(s))for p in s.rglob('*')}==set(expected)
  assert sha(roster.read_bytes())==rp;check()
 def argv(s,port):return [str(a.client),'--offline-acquire',str(s/'node'),str(roster),rp,'loopback-relay-diagnostic',look,str(port),'--genesis-diagnostic-only']
 def invoke(cmd,s,home):
  t=time.monotonic();p=subprocess.run(cmd,cwd=s,env=iso.isolated_env(home),stdin=subprocess.DEVNULL,capture_output=True,text=True,timeout=25)
  assert not [p for p in home.rglob('*')if p.is_file()]
  return {'exit':p.returncode,'stdout':p.stdout,'stderr':p.stderr,'elapsed_ms':round((time.monotonic()-t)*1000)}
 def preflight(name,mutate,msg,stale=False):
  s,home=new_state(a.work/name)
  if stale:prior.replace(s,{'node-sync-active':(a.old/'node-sync-active').read_bytes()})
  expected=prior.tree(s)
  with listening()as listener:
   cmd=argv(s,listener.getsockname()[1]);mutate(cmd)
   traffic=packets();r=invoke(cmd,s,home)
   assert packets()==traffic and not select.select([listener],[],[],0)[0],'pre-socket traffic'
  assert r['exit']==2 and msg in r['stderr'] and not any(l.startswith('{')for l in r['stdout'].splitlines()),r
  check_state(s,expected)
  if stale:prior.replace(s,prior.marker_snapshot(a.latest));check_state(s,latest_tree)
  cases.append({'case':name,'result':r,'packets_unchanged':True,'connections':0})
  print('PASS',name,'pre-socket',flush=True)
 def setarg(i,value):return lambda c:c.__setitem__(i,value)
 opath=Path(os.environ['BLOOD_RELAY_ORACLE']);assert sha(opath.read_bytes())=='79bbfee32c0a1f3eb5c58a87dc0b96bb734b5d513cb1359e6ca7254cbe43cc71'
 ospec=importlib.util.spec_from_file_location('private_independent_body',opath);bodygen=importlib.util.module_from_spec(ospec);ospec.loader.exec_module(bodygen)
 heads,bodies,meta=bodygen.sources();h=bodygen.h
 V={};ht={};bt={};info={};preimages={}
 for k,j in [('target',23),('other',36)]:
  row=heads[j];x=row['header'];body=bodies[j];canon=h.canonical(x)[0]
  assert row['id']==body['id'] and bodygen.b2(canon,b'BlockHash').hex()==row['id']
  pre=list(map(bytes.fromhex,body['preimages']));tx=[bodygen.parse_tx(q)for q in pre]
  full=[bodygen.b2(q,b'TransactionHash')for q in pre];ids=[bodygen.txid(q)for q in tx];mroot=bodygen.merkle(full)
  assert [z.hex()for z in full]==body['full_hashes'] and [z.hex()for z in ids]==body['transaction_ids'] and mroot.hex()==x['hashMerkleRoot']
  assert len(x['parents'][0]['parentHashes'])==1
  V[k]=bytes.fromhex(row['id']);V['parent_'+k]=bytes.fromhex(x['parents'][0]['parentHashes'][0]);preimages[k]=pre;ht[k]=h.headertext(x);bt[k]=' '.join('transactions { '+bodygen.txtext(q)+' }'for q in tx)
  info[k]={'id':row['id'],'merkle':mroot.hex(),'txids':[z.hex()for z in ids],'full':[z.hex()for z in full]}
 V['genesis']=gbytes;V['claim_visible']=bytes.fromhex(heads[19]['id']);assert V['target'].hex()==target and V['other'].hex()!=target
 assert info['target']['merkle']=='1af2c0482ef485fea1858cccbafffe0bd6344113c0063caf5bad1d885c281c34'
 dig=sha(b'BTN10BODY1'+V['target']+len(preimages['target']).to_bytes(8,'little')+b''.join(len(q).to_bytes(8,'little')+q for q in preimages['target']))
 assert dig=='50bf0940b4ef9a90b88e6465994400ed512682257140d11dc8ba4fba1dc79473'
 def env(name,body='',req=0,resp=0):return enc(f'{name} {{ {body} }}'+(f' request_id:{req}'if req else '')+(f' response_id:{resp}'if resp else ''))
 def inv(k,r=0):return env('invRelayBlock',h.htext('hash',V[k]),req=r)
 def req(keys,r=417):return env('requestRelayBlocks',' '.join(h.htext('hashes',V[k])for k in keys),req=r)
 def blk(k,r=417,body=None):return env('block','header { '+ht[k]+' } '+bt[body if body else k],resp=r)
 def lreq(k='target',r=417,lim=9):return env('requestBlockLocator',h.htext('highHash',V[k])+f' limit:{lim}',req=r)
 def loc(keys,r=417):return env('blockLocator',' '.join(h.htext('hashes',V[k])for k in keys),resp=r)
 good=[inv('target'),req(['target']),blk('target'),lreq(),loc(['target','parent_target'])]
 def frames(i,v,base=good):q=list(base);q[i]=v;return q
 def bundle(frames,directions=(1,0,1,0,1)):
  assert len(frames)==len(directions)
  return b'KBNRLY01'+len(frames).to_bytes(2,'little')+b''.join(bytes([d])+len(w).to_bytes(4,'little')+w for d,w in zip(directions,frames))
 def offline(name,fs=good,mutate=lambda c:None,swap=None,expected=False,old_scope=False,claimed=None,route=417,raw=None):
  d=a.work/name;s,home=new_state(d)
  if swap:prior.replace(s,swap)
  pre=prior.tree(s);traffic=packets();wire=bundle(fs)if raw is None else raw
  bf=d/'relay-bundle.bin';bf.write_bytes(wire);pin=sha(wire)
  cmd=[str(a.client),'--offline-acquire',str(s/'node'),str(roster),rp,'offline-relay-replay-review',look,str(bf),pin];mutate(cmd);r=invoke(cmd,s,home)
  assert traffic==packets()
  if expected:
   assert r['exit']==0,r
   j=[json.loads(l)for l in r['stdout'].splitlines()if l.startswith('{')];assert len(j)==1 and j[0]['event']=='offline-reconstructed-relay-replay-review'
   t=j[0];guard(t,old_scope)
   assert t['wireBundlePin']==pin and t['relayRoute']==route and t['frameCount']==5
   for k,q in zip(('invSha256','relayRequestSha256','relayResponseSha256','orphanLocatorRequestSha256','orphanLocatorResponseSha256'),fs):assert t[k]==sha(q),(k,t)
   assert t['bodyMerkleRoot']==info['target']['merkle'] and t['bodyDigest']==dig and t['txIds']==info['target']['txids'] and t['fullHashes']==info['target']['full'] and t['transactionCount']==len(preimages['target'])
   ls=['target','parent_target']if claimed is None else claimed;assert t['locatorHashes']==[V[k].hex()for k in ls]
   has_genesis='genesis'in ls
   assert t['locatorResult']==('AuthenticatedGenesisWitness'if has_genesis else 'NoAuthenticatedBody') and t['matchedAuthenticatedBody']==(g if has_genesis else None)
   assert all(t[k]is False for k in ('actualObservedNetworkTranscript','currentRelayRequestAllowed','currentRelayBodyAccepted','peerAncestryAuthenticated','independentMissingParentsAuthenticated','orphanInsertAllowed','triggerIbdAllowed','ibdCompletionAllowed'))
  else:assert r['exit']==2 and not any(l.startswith('{')for l in r['stdout'].splitlines()) and r['stderr'],r
  check_state(s,pre)
  if swap:prior.replace(s,{k:(a.latest/k).read_bytes()for k in swap});check_state(s,latest_tree)
  cases.append({'case':name,'result':r,'bundle_sha256':pin,'packets_unchanged':True,'connections':0,'old_markers_restored':bool(swap),'coherent_historical_review_only':old_scope})
  print('PASS',name,'offline zero packets, no relay/current authority',flush=True)
 offline('source-parent-exact',expected=True)
 offline('claimed-genesis-is-only-local-body',frames(4,loc(['target','parent_target','genesis'])),expected=True,claimed=['target','parent_target','genesis'])
 offline('source-visible-extra-claim-not-ancestry',frames(4,loc(['target','claim_visible'])),expected=True,claimed=['target','claim_visible'])
 offline('repeated-parent-and-genesis-no-ancestry',frames(4,loc(['target','parent_target','parent_target','genesis'])),expected=True,claimed=['target','parent_target','parent_target','genesis'])
 alt=[inv('target'),req(['target'],418),blk('target',418),lreq(r=418),loc(['target','parent_target'],418)]
 offline('independent-route418',alt,expected=True,route=418)
 offline('coherent-older-diagnostic',swap=prior.marker_snapshot(a.old),expected=True,old_scope=True)
 offline('wrong-independent-bundle-pin',mutate=setarg(8,'00'*32))
 offline('valid-old-lookahead-current',mutate=setarg(6,manifest['generations'][1]['source_pin']))
 offline('archive-wrong-roster-pin',mutate=setarg(4,'00'*32))
 offline('wrong-inv-target',frames(0,inv('other')))
 offline('known-genesis-inv-not-current-target',frames(0,inv('genesis')))
 offline('routed-inv-refused',frames(0,inv('target',417)))
 offline('wrong-request-target',frames(1,req(['other'])))
 offline('multi-request-refused',frames(1,req(['target','other'])))
 offline('zero-request-route-refused',frames(1,req(['target'],0)))
 offline('wrong-block-route',frames(2,blk('target',418)))
 offline('wrong-real-block-id',frames(2,blk('other')))
 offline('wrong-committed-body-root',frames(2,blk('target',body='other')))
 offline('wrong-locator-high',frames(3,lreq('other')))
 offline('wrong-locator-limit',frames(3,lreq(lim=8)))
 offline('wrong-locator-request-route',frames(3,lreq(r=418)))
 offline('wrong-locator-response-route',frames(4,loc(['target','parent_target'],418)))
 offline('wrong-locator-start',frames(4,loc(['genesis','target'])))
 offline('empty-locator',frames(4,loc([])))
 offline('genuine-but-outside-capture-claim',frames(4,loc(['target','other'])))
 offline('wrong-frame-direction',raw=bundle(good,(0,0,1,0,1)))
 offline('partial-bundle',raw=bundle(good)[:-1])
 offline('trailing-bundle-byte',raw=bundle(good)+b'\0')
 offline('wrong-frame-count',raw=bundle(good[:4],(1,0,1,0)))
 offline('wrong-magic',raw=b'BADRLY01'+bundle(good)[8:])
 for marker in prior.MARKERS:offline('torn-'+marker,swap={marker:(a.old/marker).read_bytes()})
 dirty=bytearray((a.latest/'node-lifecycle').read_bytes());dirty[9]=0;dirty[356:]=bytes.fromhex(sha(dirty[:356]));offline('validly-unclean-lifecycle',swap={'node-lifecycle':bytes(dirty)})
 preflight('missing-diagnostic-flag',lambda c:c.pop(),'Expected loopback-relay-diagnostic')
 preflight('wrong-diagnostic-flag',setarg(8,'--current'),'Expected loopback-relay-diagnostic')
 preflight('wrong-port',setarg(7,'n-testnet-10.kaspa.ws'),'Invalid literal localhost port')
 preflight('wrong-roster-pin',setarg(4,'00'*32),'Runtime source refused')
 preflight('wrong-lookahead-pin',setarg(6,'00'*32),'Current candidate terminal authority refused')
 preflight('stale-local-generation',lambda c:None,'Local authority unavailable',stale=True)
 def actual(name,race):
  d=a.work/name;s,home=new_state(d)
  with listening()as local:port=local.getsockname()[1]
  env=iso.isolated_env(d/'ref-home')
  args=[str(a.reference),'--testnet','--netsuffix=10','--outpeers=0','--maxinpeers=1','--nodnsseed','--disable-upnp','--nogrpc',f'--listen=127.0.0.1:{port}','--appdir',str(d/'ref-home/data'),'--nologfiles','--async-threads=2','--ram-scale=0.1','--loglevel=debug']
  log=d/'reference.log'
  with log.open('w')as out:
   proc=subprocess.Popen(args,cwd=d/'ref-home',env=env,stdin=subprocess.DEVNULL,stdout=out,stderr=subprocess.STDOUT)
   try:
    ready=False
    for _ in range(200):
     check();assert proc.poll()is None and log.stat().st_size<2*1024*1024
     if any(line.split()[1]==f'0100007F:{port:04X}'and line.split()[3]=='0A'for line in Path('/proc/net/tcp').read_text().splitlines()[1:]):ready=True;break
     time.sleep(.1)
    assert ready
    expected=latest_tree.copy()
    swapped={}
    def hook():
     check_state(s,latest_tree)
     prior.replace(s,prior.marker_snapshot(a.old))
     swapped.update(prior.tree(s))
     assert (s/'node-sync-active').read_bytes()[8:40].hex()==older
    relay=RaceRelay(a.outer,port,hook)if race else tap.Relay(a.outer,port)
    with relay:
     r=invoke(argv(s,relay.port),s,home);time.sleep(.1)
    assert not relay.out.errors and not relay.inc.errors and relay.count==1,relay.report()
    out_app=app_records(relay);assert [q['raw']for q in out_app]==[req53,req45,req26,req58,req10]
    inc=[q for q in relay.events if q['direction']=='in'and q.get('field')not in (1,6,16,17,19,20,50)]
    assert [q['raw']for q in inc]==[resp54,done43,resp13,resp57,resp2]
    assert all(q['h2_stream_id']==1 for q in out_app+inc)
    assert all(relay.events.index(out_app[i])<relay.events.index(inc[i]) and (i==4 or relay.events.index(inc[i])<relay.events.index(out_app[i+1]))for i in range(5))
    if race:
     assert relay.raced and swapped and not relay.error
     assert r['exit']==2 and not any(l.startswith('{')for l in r['stdout'].splitlines()),r
     assert any(k in r['stderr']for k in ('Runtime source changed during header diagnostic','Local authority changed during header diagnostic','Current source changed during header diagnostic','Terminal authority changed during header diagnostic','Stale or changed authority after relay diagnostic')),r
     check_state(s,swapped);prior.replace(s,prior.marker_snapshot(a.latest));check_state(s,latest_tree)
    else:
     assert r['exit']==0,r
     j=[json.loads(l)for l in r['stdout'].splitlines()if l.startswith('{')];assert len(j)==1
     t=j[0];assert t['event']=='native-localhost-genesis-relay-diagnostic' and t['currentBlocker']=='NeedCompletePeerProof'
     guard(t)
     assert t['candidateRow']==23
     for k,v in [('locatorRequestSha256',req53),('locatorResponseSha256',resp54),('headerRequestSha256',req45),('doneHeadersSha256',done43),('fullRequestSha256',req26),('fullResponseSha256',resp13),('splitRequestSha256',req58),('splitResponseSha256',resp57)]:assert t[k]==sha(v),(k,t)
     assert t['transactionId']==txid and t['transactionFullHash']==txfull and t['bodyMerkleRoot']==root
     assert t['relayRequestField']==10 and t['relayResponseField']==2 and t['relayRoute']==400
     assert t['relayRequestSha256']==sha(req10) and t['relayResponseSha256']==sha(resp2)
     assert t['hypotheticalKnownGenesisInvWouldSkip'] is True and t['hypotheticalKnownGenesisLocatorLocallyRefused'] is True
     for k in ('actualUnsolicitedInvObserved','orphanLocatorIssued','currentRelayRequestAllowed','currentRelayBodyAccepted','independentMissingParentsAuthenticated','peerAncestryAuthenticated','orphanInsertAllowed','triggerIbdAllowed','ibdCompletionAllowed'):assert t[k] is False,(k,t)
     check_state(s,latest_tree)
   finally:
    proc.send_signal(signal.SIGINT)
    try:proc.wait(timeout=10)
    except subprocess.TimeoutExpired:proc.kill();proc.wait()
  assert proc.returncode==0
  cases.append({'case':name,'result':r,'wiretap':relay.report(),'old_markers_restored':race,'race_after_observed_relay_before_forwarding':race})
  print('PASS',name,'same-stream locator/empty headers/full+split and explicit known-genesis relay read only',flush=True)
 actual('actual-reference-genesis-relay',False)
 actual('coherent-old-generation-during-reference-relay',True)
 a.receipt.write_text(json.dumps({'scope':'actual fresh isolated reference-only known-genesis relay diagnostic and independently reconstructed archive relay review, no current authority','isolation':isolation,'native_sha256':sha(a.client.read_bytes()),'ref_sha256':sha(a.reference.read_bytes()),'exact_messages_hex':[x.hex()for x in (req53,resp54,req45,done43,req26,resp13,req58,resp57,req10,resp2)],'genesis_transaction_id':txid,'genesis_full_transaction_hash':txfull,'genesis_body_merkle_root':root,'original_older_files_unchanged':29,'original_latest_files_unchanged':70,'each_copied_state_files_unchanged':70,'cases':cases},indent=2)+'\n')
 print('PASS',len(cases),'actual integrated native cases',flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for n in ('client','reference','source','old','latest','work','receipt'):p.add_argument(n,type=Path)
 p.add_argument('--outer',required=True);p.add_argument('--protoc',required=True)
 run(p.parse_args())
