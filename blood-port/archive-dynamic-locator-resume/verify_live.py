"""Restricted loopback h2c native receiver locator-only integration; independent grpcio responder.
The peer intentionally scripts authentic original locator IDs; not a live historical peer or proof.
"""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import sys,os,runpy,subprocess as sp,hashlib,json,gzip,tempfile,time,argparse
H=Path(__file__).resolve().parent
p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,required=True);p.add_argument('--upstream',type=Path,required=True);p.add_argument('--locator-package',type=Path);p.add_argument('--binary',type=Path,required=True);p.add_argument('--run-root',type=Path,required=True);p.add_argument('--grpc-site',type=Path);p.add_argument('--protoc',default='protoc');p.add_argument('--prepare',action='store_true');a=p.parse_args()
assert __debug__
P=a.repo.resolve()/'blood-port';U=a.upstream.resolve();L=(a.locator_package or P/'archive-source-locator-resume').resolve();W=a.run_root.resolve();W.mkdir(parents=True,exist_ok=True);D=W
if a.grpc_site is not None:sys.path.insert(0,str(a.grpc_site.resolve()))
import grpc,google.protobuf
assert grpc.__version__=='1.71.0' and google.protobuf.__version__=='5.29.5'
from google.protobuf import text_format
proto=W/'proto';proto.mkdir(exist_ok=True)
def check(root,manifest):
 for line in (H/manifest).read_text().splitlines():
  h,n=line.split('  ');assert hashlib.sha256((root/n).read_bytes()).hexdigest()==h,n
check(P,'REPO-PINS.txt');check(L,'LOCATOR-PINS.txt')
schema=U/'protocol/p2p/proto';protoc=a.protoc;env=dict(os.environ)
sp.check_call([str(protoc),'-I'+str(schema),'--python_out='+str(proto),'p2p.proto','messages.proto'],env=env)
sys.path.insert(0,str(proto));import messages_pb2 as msgs;import p2p_pb2 as pp
assert hashlib.sha256((schema/'messages.proto').read_bytes()).hexdigest()=='d75d4b0f4b3eb62412cca70aad33226e6d75a3cc5bb501bd3eca303a12a34eb3'
assert hashlib.sha256((schema/'p2p.proto').read_bytes()).hexdigest()=='6d372d73c5b4148b6ff8bfce8967135e03807e660efe295815dee93397bfc4c4'
F=json.load(open(L/'fixtures.json'))
orig=json.load(open(P/'archive-live-dynamic-receiver/FIXTURES.json'))
src=U/F['source'];sha=lambda b:hashlib.sha256(b).hexdigest()
assert sha(src.read_bytes())==F['source_sha256']
with gzip.open(src,'rt') as f:
 cfg=json.loads(next(f));assert cfg['skip_proof_of_work'];rows=[json.loads(next(f))for _ in range(321)]
def le(n,w=8):return n.to_bytes(w,'little')
def canonical(h):
 v=le(h['version'],2)+le(len(h['parentsByLevel']))
 for lev in h['parentsByLevel']:v+=le(len(lev))+b''.join(bytes.fromhex(x)for x in lev)
 v+=b''.join(bytes.fromhex(h[k])for k in ('hashMerkleRoot','acceptedIdMerkleRoot','utxoCommitment'))
 v+=le(h['timestamp'])+le(h['bits'],4)+le(h['nonce'])+le(h['daaScore'])+le(h['blueScore'])
 work=bytes.fromhex(h['blueWork']).lstrip(bytes([0]));return v+le(len(work))+work+bytes.fromhex(h['pruningPoint'])
ids=[bytes.fromhex(x['header']['hash'])for x in rows]
pres=[canonical(x['header'])for x in rows]
assert all(hashlib.blake2b(v,key=b'BlockHash',digest_size=32).digest()==i for v,i in zip(pres,ids))
def coinbase(t):
 assert t['version']<=1 and not t['inputs']
 msg=pp.TransactionMessage(version=t['version'],lockTime=t['lockTime'],subnetworkId=pp.SubnetworkId(bytes=bytes.fromhex(t['subnetworkId'])),gas=t['gas'],payload=bytes.fromhex(t['payload']),storage_mass=t['storageMass'])
 for x in t['outputs']:
  assert x['covenant'] is None;spk=bytes.fromhex(x['scriptPublicKey']);msg.outputs.add(value=x['value'],scriptPublicKey=pp.ScriptPublicKey(script=spk[2:],version=int.from_bytes(spk[:2],'little')))
 return msg
local=b'KBDLOC01'+le(211)
for i in range(1,212):
 assert len(rows[i]['transactions'])==1
 msg=pp.BlockBodyMessage(transactions=[coinbase(rows[i]['transactions'][0])])
 body=msg.SerializeToString(deterministic=True)
 local+=ids[i]+le(len(pres[i]))+pres[i]+le(len(body))+body
assert sha(local)==orig['source_sha'],(sha(local),orig['source_sha'])
prefix=W/'local-prefix.bin'
if prefix.exists():assert prefix.read_bytes()==local
else:prefix.write_bytes(local)
print('Regenerated exact original receiver local prefix',len(local),sha(local),flush=True)
def packet(**kwargs):return msgs.KaspadMessage(**kwargs).SerializeToString(deterministic=True)
def parse(raw):return msgs.KaspadMessage.FromString(raw)
def locator(rows,route=0):return packet(ibdChainBlockLocator=pp.IbdChainBlockLocatorMessage(blockLocatorHashes=[pp.Hash(bytes=ids[i])for i in rows]),response_id=route)
def req(lo=None,hi=None):
 payload=pp.RequestIBDChainBlockLocatorMessage()
 if lo is not None:payload.lowHash.bytes=ids[lo]
 if hi is not None:payload.highHash.bytes=ids[hi]
 return packet(requestIBDChainBlockLocator=payload)
def case_from(name):
 z=next(c for c in F['cases']if c['name']==name)
 return dict(name=name,mode='ok',requests=[bytes.fromhex(x)for x in z['request_wire']],replies=[bytes.fromhex(x)for x in z['response_wire']],common=z['outcome'][1],sink=z['outcome'][0],restarts=1 if 'restart'in name else 0)
direct=case_from('large_direct');reset=case_from('large_restart')
prior=orig['cases'][0]['events']
locator_events=[]
for e in prior:
 if e['field'] not in (53,54):break
 raw=bytes.fromhex(e['wire_hex']);assert sha(raw)==e['wire_sha256'];locator_events.append(e)
original=dict(name='original_320',mode='ok',requests=[bytes.fromhex(x['wire_hex'])for x in locator_events if x['direction']=='send'],replies=[bytes.fromhex(x['wire_hex'])for x in locator_events if x['direction']=='recv'],common=211,sink=320,restarts=0)
assert len(original['requests'])==len(original['replies'])==5
cases=[original,direct,reset]
cases.append(dict(name='wrong_route',mode='route',requests=[req()],replies=[locator([219,215,211,206],route=901)]))
cases.append(dict(name='changed_anchor_after_reset',mode='anchor',requests=reset['requests'][:3],replies=reset['replies'][:2]+[locator([220,215,211,205])]))
cases.append(dict(name='stale_wrong_bounds_after_reset',mode='bounds',requests=reset['requests'][:4],replies=reset['replies'][:3]+[locator([219,215,211,206])]))
cases.append(dict(name='restart_cap',mode='bounds',requests=reset['requests'][:2]*33,replies=reset['replies'][:2]*33))
cases.append(dict(name='late_narrowed_reply',mode='bounds',requests=reset['requests'][:2],replies=reset['replies'][:2],sleep_at=1))
if a.prepare:sys.exit()
# Use the previous verified namespace guard, requiring a distinct namespace and only loopback routes.
iso=runpy.run_path(str(P/'peer-rust-reference-loopback/isolation.py'))
net_receipt,check_routes=iso['activate'](os.environ['OUTER_NETNS'])
def check_version(raw):
 v=parse(raw).version
 assert v.protocolVersion==11 and v.id==bytes([17])*16 and v.network=='kaspa-devnet-bound-archive-reader-lab' and v.disableRelayTx and v.userAgent=='/BloodIndependentArchiveRequester:0.0.22/'
def listener(case):
 seen=[];failures=[]
 def method(iterator,context):
  try:
   check_version(next(iterator))
   yield packet(version=pp.VersionMessage(protocolVersion=11,id=bytes([232])*16,network='kaspa-devnet-bound-archive-reader-lab',disableRelayTx=True,userAgent='/BloodBoundArchiveReader:0.0.22/'))
   assert parse(next(iterator)).HasField('verack')
   yield packet(verack=pp.VerackMessage())
   yield packet(ready=pp.ReadyMessage())
   assert parse(next(iterator)).HasField('ready')
   yield packet(ping=pp.PingMessage(nonce=593))
   msg=parse(next(iterator));assert msg.HasField('pong') and msg.pong.nonce==593
   for i,(request,response) in enumerate(zip(case['requests'],case['replies'],strict=True)):
    got=next(iterator);assert got==request,(i,got.hex(),request.hex());seen.append(got)
    assert parse(got).HasField('requestIBDChainBlockLocator')
    if case.get('sleep_at')==i:time.sleep(10.15)
    yield response
   # Correct client must half-close or cancel, with no ordinary/score/body request.
   assert next(iterator,None) is None
  except GeneratorExit:
   assert len(seen)==len(case["requests"])
   return
  except grpc.RpcError:
   pass # cancelled refusal paths may interrupt the local receive iterator
  except BaseException as exc:
   failures.append(repr(exc));raise
 executor=ThreadPoolExecutor(max_workers=2)
 srv=grpc.server(executor,options=[('grpc.max_receive_message_length',262144),('grpc.max_send_message_length',262144)])
 handler=grpc.stream_stream_rpc_method_handler(method,request_deserializer=lambda x:x,response_serializer=lambda x:x)
 srv.add_generic_rpc_handlers((grpc.method_handlers_generic_handler('protowire.P2P',{'MessageStream':handler}),))
 port=srv.add_insecure_port('127.0.0.1:0');assert port>=1024;srv.start();return srv,executor,port,seen,failures
rec=[]
for case in cases:
 srv,executor,port,seen,errors=listener(case)
 try:
  c=sp.run([str(a.binary.resolve()),'--locator-review',str(port),str(prefix),case['mode']],cwd=W,capture_output=True,text=True,timeout=120)
 finally:srv.stop(grace=0).wait(5);executor.shutdown(wait=True)
 assert c.returncode==0,(case['name'],c.returncode,c.stdout[-1000:],c.stderr)
 assert not errors,(case['name'],errors)
 lines=c.stdout.splitlines(); assert any('LOCAL PREFIX count=212' in l and orig['source_sha']in l and orig['local_root']in l and orig['local_sequence']in l for l in lines)
 assert any('DYNAMIC HANDSHAKE 11 matched_pong=true' in l for l in lines)
 assert len(seen)==len(case['requests']),(case['name'],len(seen),len(case['requests']))
 outbound=[bytes.fromhex(l.split()[2])for l in lines if l.startswith('EVENT send ')]
 inbound=[bytes.fromhex(l.split()[2])for l in lines if l.startswith('EVENT recv ')]
 assert outbound==case['requests'] and inbound==case['replies']
 if case['mode']=='ok':
  assert any('LOCATOR SOURCE BOUND reset='+str(case['restarts']) in l and 'common='+ids[int(case['common'])].hex() in l and 'sink='+ids[int(case['sink'])].hex() in l and 'currentAdmission=false' in l for l in lines),(case['name'],lines[-2:])
  assert lines[-1]=='LOCATOR REVIEW COMPLETE archivalOnly=true currentAdmission=false noHeadersRequested=true'
 else:assert lines[-1]=='LOCATOR REVIEW REFUSED mode='+case['mode']+' currentAdmission=false noHeadersRequested=true'
 assert prefix.read_bytes()==local;check_routes()
 rec.append({'case':case['name'],'actual_requests':len(outbound),'actual_responses':len(inbound),'matched_hello_and_pong':True,'scope':'isolated scripted peer, source-bound locator only','success':case['mode']=='ok'})
 print(case['name'],'actual native wire exchanges',len(outbound),'requests',len(inbound),'responses',flush=True)
# Corrupted local prefix must fail before any actual locator/handshake.
bad=W/'bad-prefix.bin';bad.write_bytes(local[:-1]+bytes([local[-1]^1]))
badresult=sp.run([str(a.binary.resolve()),'--locator-review','12345',str(bad),'ok'],cwd=W,capture_output=True,text=True,timeout=30)
assert badresult.returncode==2 and not badresult.stdout
(D/'live-receipt.json').write_text(json.dumps(dict(network_guard={'separate_namespace':True,'interfaces':net_receipt['interfaces'],'bind_verified':net_receipt['bind_verified'],'external_route':False},source_sha256=orig['source_sha'],root=orig['local_root'],sequence=orig['local_sequence'],cases=rec,tampered_local_refused_before_network=True,public_peer_contact=False,current_authority=False,header_requests=0,body_requests=0,actual_native_requests=sum(r['actual_requests']for r in rec),actual_native_responses=sum(r['actual_responses']for r in rec),executable_sha256=sha(a.binary.read_bytes())),indent=2)+'\n')
