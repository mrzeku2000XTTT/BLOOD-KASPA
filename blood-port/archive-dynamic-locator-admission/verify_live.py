"""Exact independently regenerated archive transcript, actual native receiver and existing sealed admission.
Scripted fixture producer, not a live peer or a chain authority. Only loopback fresh isolated namespace.
"""
from pathlib import Path
import argparse,hashlib,gzip,json,sys,os,runpy,subprocess as sp
from concurrent.futures import ThreadPoolExecutor
H=Path(__file__).resolve().parent
assert __debug__
p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,required=True);p.add_argument('--upstream',type=Path,required=True);p.add_argument('--binary',type=Path,required=True);p.add_argument('--run-root',type=Path,required=True);p.add_argument('--grpc-site',type=Path);p.add_argument('--protoc',default='protoc');p.add_argument('--prepare',action='store_true');a=p.parse_args()
M=a.repo.resolve()/'blood-port';U=a.upstream.resolve();W=a.run_root.resolve();W.mkdir(parents=True,exist_ok=True);sha=lambda b:hashlib.sha256(b).hexdigest();le=lambda n,w=8:n.to_bytes(w,'little');hx=bytes.fromhex
for line in (H/'REUSED-SOURCE-SHA256.txt').read_text().splitlines():
 h,n=line.split('  ');assert sha((M/n).read_bytes())==h,n
if a.grpc_site:sys.path.insert(0,str(a.grpc_site.resolve()))
import grpc,google.protobuf
assert grpc.__version__=='1.71.0' and google.protobuf.__version__=='5.29.5'
proto=W/'proto';proto.mkdir(exist_ok=True);schema=U/'protocol/p2p/proto'
assert sha((schema/'messages.proto').read_bytes())=='d75d4b0f4b3eb62412cca70aad33226e6d75a3cc5bb501bd3eca303a12a34eb3'
assert sha((schema/'p2p.proto').read_bytes())=='6d372d73c5b4148b6ff8bfce8967135e03807e660efe295815dee93397bfc4c4'
sp.check_call([str(a.protoc),'-I'+str(schema),'--python_out='+str(proto),'p2p.proto','messages.proto']);sys.path.insert(0,str(proto));import messages_pb2 as m;import p2p_pb2 as pp
source=U/'testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz'
assert sha(source.read_bytes())=='b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970'
with gzip.open(source,'rt') as f:
 cfg=json.loads(next(f));assert cfg['skip_proof_of_work'] and cfg['blockrate']['pruning_depth']==450;rows=[json.loads(next(f))for _ in range(321)]
orig=json.loads((M/'archive-live-dynamic-receiver/FIXTURES.json').read_text());ad=json.loads((M/'archive-dynamic-admission/FIXTURES.json').read_text())
hs=[x['header']for x in rows];ids=[hx(h['hash'])for h in hs];ix={h:i for i,h in enumerate(ids)};assert len(ix)==321
Hsh=lambda b:pp.Hash(bytes=b)
def canonical(h):
 v=le(h['version'],2)+le(len(h['parentsByLevel']))+b''.join(le(len(g))+b''.join(hx(x)for x in g)for g in h['parentsByLevel'])
 v+=b''.join(hx(h[k])for k in ('hashMerkleRoot','acceptedIdMerkleRoot','utxoCommitment'))+le(h['timestamp'])+le(h['bits'],4)+le(h['nonce'])+le(h['daaScore'])+le(h['blueScore'])
 work=hx(h['blueWork']).lstrip(b'\0');return v+le(len(work))+work+hx(h['pruningPoint'])
def wire_header(h):
 x=pp.BlockHeader(**{k:h[k]for k in ('version','timestamp','bits','nonce','daaScore','blueScore')},**{k:Hsh(hx(h[k]))for k in ('hashMerkleRoot','acceptedIdMerkleRoot','utxoCommitment','pruningPoint')},blueWork=hx(h['blueWork']).lstrip(b'\0'))
 for i,parents in enumerate(h['parentsByLevel'],1):
  if i>1 and parents==h['parentsByLevel'][i-2]:x.parents[-1].cumulativeLevel=i
  else:x.parents.add(cumulativeLevel=i,parentHashes=[Hsh(hx(t))for t in parents])
 return x
def tx(t):
 v=t['version'];assert v in (0,1);x=pp.TransactionMessage(version=v,lockTime=t['lockTime'],subnetworkId=pp.SubnetworkId(bytes=hx(t['subnetworkId'])),gas=t['gas'],payload=hx(t['payload']),storage_mass=t['storageMass'])
 for j in t['inputs']:
  op=j['previousOutpoint'];x.inputs.add(previousOutpoint=pp.Outpoint(transactionId=pp.TransactionId(bytes=hx(op['transactionId'])),index=op['index']),signatureScript=hx(j['signatureScript']),sequence=j['sequence'],compute_commit=j['sigOpCount']if v==0 else j['computeBudget'])
 for j in t['outputs']:
  assert j['covenant'] is None;s=hx(j['scriptPublicKey']);x.outputs.add(value=j['value'],scriptPublicKey=pp.ScriptPublicKey(script=s[2:],version=int.from_bytes(s[:2],'little')))
 return x
pre=[canonical(x)for x in hs];assert all(hashlib.blake2b(b,key=b'BlockHash',digest_size=32).digest()==i for b,i in zip(pre,ids))
header=[wire_header(x)for x in hs];txs=[[tx(t)for t in r['transactions']]for r in rows]
def ser(q):return q.SerializeToString(deterministic=True)
def packet(**kwargs):return ser(m.KaspadMessage(**kwargs))
def parse(b):return m.KaspadMessage.FromString(b)
def field(b):z=parse(b);return z.DESCRIPTOR.fields_by_name[z.WhichOneof('payload')].number
def body(i):return ser(pp.BlockBodyMessage(transactions=txs[i]))
def block(i,route):return packet(block=pp.BlockMessage(header=header[i],transactions=txs[i]),response_id=route)
local=b'KBDLOC01'+le(211)+b''.join(ids[i]+le(len(pre[i]))+pre[i]+le(len(body(i)))+body(i)for i in range(1,212))
assert sha(local)==orig['source_sha']==ad['local_prefix_pin'];prefix=W/'local-prefix.bin';prefix.write_bytes(local)
extra=b'KBDARC01'+le(321)+b''.join(ids)+le(319)+le(len(pre[319]))+pre[319]+le(len(body(319)))+body(319)
assert len(extra)==ad['supplement_bytes']==11219 and sha(extra)==ad['supplement_sha256'];supp=W/'local319-archive.bin';supp.write_bytes(extra)
# Explicit original source topology and selected chain; no transport fixture guides the receiver.
parents=[];past=[];merges=[]
for i,h in enumerate(hs):
 ps=[ix[hx(x)]for x in h['parentsByLevel'][0]]if h['parentsByLevel']else[];assert all(j<i for j in ps)
 g={i}
 for j in ps:g|=past[j]
 parents.append(ps);past.append(g);merges.append([ps[0]]+sorted(g-{i}-past[ps[0]],key=lambda j:(int(hs[j]['blueWork'],16),ids[j]))if ps else[])
chain=[320]
while chain[-1]!=206:chain.append(parents[chain[-1]][0])
chain.reverse();assert len(chain)==42

def locator(lo,hi):
 l=chain.index(lo);j=chain.index(hi);step=1;out=[]
 while j>l:out.append(chain[j]);j-=step;step*=2
 return out+[lo]
def lr(rr,route=0):return packet(ibdChainBlockLocator=pp.IbdChainBlockLocatorMessage(blockLocatorHashes=[Hsh(ids[i])for i in rr]),response_id=route)
def req(lo=None,hi=None):
 d={}if lo is None else {'lowHash':Hsh(ids[lo]),'highHash':Hsh(ids[hi])};return packet(requestIBDChainBlockLocator=pp.RequestIBDChainBlockLocatorMessage(**d))
def bounds(rr):
 u=None
 for j in rr:
  if j<=211:return j,u
  u=j
 raise AssertionError('No common original prefix')
events=[]
def send(b):events.append(('send',b))
def recv(b):events.append(('recv',b))
send(req());rr=locator(206,320);recv(lr(rr));zoom=0
while True:
 lo,hi=bounds(rr);send(req(lo,hi));rr=locator(lo,hi);recv(lr(rr));zoom+=1
 if len(rr)==2:break
assert lo==211 and zoom==4
send(packet(requestBlockLocator=pp.RequestBlockLocatorMessage(highHash=Hsh(ids[320])),request_id=801));recv(packet(blockLocator=pp.BlockLocatorMessage(hashes=[Hsh(ids[i])for i in (320,320,320,316,312,296,265,206)]),response_id=801))
send(packet(requestHeaders=pp.RequestHeadersMessage(lowHash=Hsh(ids[211]),highHash=Hsh(ids[320]))))
order=[j for c in chain[chain.index(211)+1:]for j in merges[c]if j not in past[211]]+[320]
assert order==orig['header_order'] and len(order)==112 and set(order)==past[320]-past[211] and 319 not in past[320]
for i in range(0,len(order),24):
 recv(packet(blockHeaders=pp.BlockHeadersMessage(blockHeaders=[header[j]for j in order[i:i+24]])));send(packet(requestNextHeaders=pp.RequestNextHeadersMessage()))
recv(packet(DoneHeaders=pp.DoneHeadersMessage()))
ready=set(range(212));missing=[j for j in order if j>211];topo=[]
while len(topo)<len(missing):
 j=next(x for x in missing if x not in ready and all(y in ready for y in parents[x]));topo.append(j);ready.add(j)
assert topo==orig['body_order'] and len(topo)==108
for i in range(0,len(topo),8):
 route=802+i//8;batch=topo[i:i+8];send(packet(requestRelayBlocks=pp.RequestRelayBlocksMessage(hashes=[Hsh(ids[j])for j in batch]),request_id=route))
 for j in batch:recv(block(j,route))
# Match every independently regenerated byte and direction with historical prior verified transcript.
assert [(z['direction'],hx(z['wire_hex']))for z in orig['cases'][0]['events']]==events
assert all(sha(b)==z['wire_sha256'] and field(b)==z['field'] for (_,b),z in zip(events,orig['cases'][0]['events']))
assert len(events)==146
# A fully authentic earlier tip313 locator, then empty narrowed reply (peer restarts/reorgs)
# and a fresh complete actual 320 locator. No engineered fake original IDs in positive test.
old=locator(206,313);l,h=bounds(old);prelude=[('send',req()),('recv',lr(old)),('send',req(l,h)),('recv',lr([]))];restart=prelude+events
cases=[('original_320','full',events,0,True,supp),('restart_313_to_320','full',restart,1,True,supp)]
for name in ('header-route','body-route'):
 ev=next(c for c in orig['cases'] if c['mode']==name)['events'];raw=[(z['direction'],hx(z['wire_hex']))for z in ev];assert raw[:-1]==events[:len(raw)-1]
 cases.append(('reset_'+name,name,prelude+raw,1,False,supp))
bad=W/'corrupt-local319.bin';badbytes=extra[:-2]+bytes([extra[-2]^1,extra[-1]^1]);bad.write_bytes(badbytes);cases.append(('reset_corrupt_complement','full',restart,1,False,bad))
missing_extra=W/'missing-local319.bin';assert not missing_extra.exists();cases.append(('reset_missing_complement','full',restart,1,False,missing_extra))
# Preserve a real original wire header and route but mutate its first
# transaction payload, independently exercising the native Merkle gate.
j=next(i for i,(d,b) in enumerate(restart)if d=='recv' and field(b)==2);z=parse(restart[j][1]);assert z.block.transactions[0].payload
payload=z.block.transactions[0].payload;z.block.transactions[0].payload=payload[:-1]+bytes([payload[-1]^1]);tamper=restart[:j]+[('recv',ser(z))]
cases.append(('reset_body_merkle','full',tamper,1,False,supp))
print('Independent original source: 321 canonical IDs, 146 exact prior frames, regenerated local211 and separate local319 complement',flush=True)
if a.prepare:sys.exit()
# Native client binary contains no future raw remote header/body or envelope.
binbytes=a.binary.resolve().read_bytes();inputs=(binbytes,local,extra);absent=0
for d,b in events:
 if d!='recv' or field(b) not in (2,41,5,54) or len(b)<=32:continue
 z=parse(b);payload=ser(getattr(z,z.WhichOneof('payload')))
 assert all(b not in x and b.hex().encode()not in x and payload not in x for x in inputs),field(b)
 absent+=1
assert absent>=108
iso=runpy.run_path(str(M/'peer-rust-reference-loopback/isolation.py'));net,check_routes=iso['activate'](os.environ['OUTER_NETNS'])
def check_version(raw):
 v=parse(raw).version;assert v.protocolVersion==11 and v.id==bytes([17])*16 and v.network=='kaspa-devnet-bound-archive-reader-lab' and v.disableRelayTx and v.userAgent=='/BloodIndependentArchiveRequester:0.0.22/'
def listen(schedule):
 seen=[];errors=[]
 def method(iterator,context):
  try:
   check_version(next(iterator));yield packet(version=pp.VersionMessage(protocolVersion=11,id=bytes([232])*16,network='kaspa-devnet-bound-archive-reader-lab',disableRelayTx=True,userAgent='/BloodBoundArchiveReader:0.0.22/'))
   assert parse(next(iterator)).HasField('verack');yield packet(verack=pp.VerackMessage());yield packet(ready=pp.ReadyMessage());assert parse(next(iterator)).HasField('ready')
   yield packet(ping=pp.PingMessage(nonce=593));z=parse(next(iterator));assert z.HasField('pong') and z.pong.nonce==593
   for d,b in schedule:
    if d=='send':
     got=next(iterator);assert got==b,(field(b),field(got),len(seen));seen.append((d,got))
    else:seen.append((d,b));yield b
   assert next(iterator,None) is None
  except GeneratorExit:
   assert len(seen)==len(schedule)
  except grpc.RpcError:pass
  except BaseException as exc:errors.append(repr(exc));raise
 executor=ThreadPoolExecutor(max_workers=2);srv=grpc.server(executor,options=[('grpc.max_receive_message_length',262144),('grpc.max_send_message_length',262144)])
 handler=grpc.stream_stream_rpc_method_handler(method,request_deserializer=lambda x:x,response_serializer=lambda x:x)
 srv.add_generic_rpc_handlers((grpc.method_handlers_generic_handler('protowire.P2P',{'MessageStream':handler}),));port=srv.add_insecure_port('127.0.0.1:0');assert port>=1024;srv.start();return srv,executor,port,seen,errors
z=orig['expected'];acquisition=' '.join(f'{k}={z[k]}'for k in ('point','known','high','scoreAnchor','zoom','scoreHashes','headers','localEcho','missing','bodies','transactions','batches','graph','body'))
x=ad['checkpoints'];dr=ad['expected_diff']
archive=f'DYNAMIC ARCHIVE STATE identity={ad["identity"]} local={ad["local_prefix_pin"]} complement={ad["supplement_sha256"]} pointRoot={ad["point"]["root"]} localRoot={x["211"]["root"]} highRoot={x["320"]["root"]} highSequence={x["320"]["sequence"]} highCheckpoint={x["320"]["pin"]} diff={dr["digest"]} localCount=203 highCount=422 remoteBodies=108 localPrefixBodies=211 localExtraBodies=1 localExtraRow=319 localExtraInHighPast=false originalOrdinary=109 removed=11 added=230 selectedSteps=40 archiveOnly=true trustedPruningAdoption=false currentAdmission=false activeCurrentWrite=false'
rec=[]
for name,mode,sched,resets,success,side in cases:
 srv,executor,port,seen,errors=listen(sched)
 home=W/name;home.mkdir(exist_ok=False);env=iso['isolated_env'](home)
 try:c=sp.run([str(a.binary.resolve()),str(port),str(prefix),mode,str(side)],env=env,cwd=home,capture_output=True,text=True,timeout=240)
 finally:srv.stop(grace=0).wait(5);executor.shutdown(wait=True)
 assert not errors,(name,errors)
 lines=c.stdout.splitlines();seen_client=[(l.split()[1],hx(l.split()[2]))for l in lines if l.startswith('EVENT ')];assert sched==seen==seen_client,(name,len(sched),len(seen),len(seen_client),c.returncode,c.stdout[-2000:],c.stderr)
 assert any('DYNAMIC HANDSHAKE 11 matched_pong=true' in l for l in lines)
 assert any('LOCAL PREFIX count=212' in l and orig['source_sha']in l and orig['local_root']in l and orig['local_sequence']in l for l in lines)
 assert any('LOCATOR SOURCE BOUND reset='+str(resets)+' zoom=4' in l and 'common='+ids[211].hex() in l and 'sink='+ids[320].hex()in l for l in lines)
 if success:
  assert c.returncode==0 and not c.stderr and archive in lines,(name,c.returncode,c.stdout[-2500:],c.stderr)
  assert any('DYNAMIC ACQUIRED '+acquisition in l for l in lines)
  assert 'DYNAMIC STATE GATE missingComplement=refused mutatedComplement=refused currentAdmission=false'in lines
  assert lines.index(archive)>next(i for i,l in enumerate(lines)if l.startswith('DYNAMIC ACQUIRED '))
 elif side in (bad,missing_extra):
  why='Complement' if side==bad else 'MissingLocalComplement'
  assert c.returncode==1 and any('DYNAMIC ACQUIRED '+acquisition in l for l in lines) and not any(l.startswith('DYNAMIC ARCHIVE STATE ')for l in lines) and 'dynamic archive state refused: '+why in c.stderr,(name,c.stderr)
 elif name=='reset_body_merkle':
  assert c.returncode==1 and not any(l.startswith('DYNAMIC ACQUIRED ')or l.startswith('DYNAMIC ARCHIVE STATE ')for l in lines)
 else:
  assert c.returncode==0 and not c.stderr and any('DYNAMIC REFUSED mode='+mode in l for l in lines) and not any(l.startswith('DYNAMIC ACQUIRED ')or l.startswith('DYNAMIC ARCHIVE STATE ')for l in lines)
 assert prefix.read_bytes()==local and supp.read_bytes()==extra and bad.read_bytes()==badbytes and not missing_extra.exists();assert not list(home.glob('*.bin'));check_routes()
 sent=sum(d=='send'for d,b in sched);received=len(sched)-sent
 rec.append(dict(case=name,requests=sent,responses=received,restarts=resets,archival_proof_verified=success,refused=not success,transport_acquired=success or side in (bad,missing_extra),exact_native_wire=True,matched_pong=True))
 print(name, 'actual events',sent,received,'proof verified'if success else 'refused',flush=True)
receipt=dict(scope='Actual native original bounded receiver plus sealed archival (skip-PoW) 211->320 original state validation, independent reconstructed local fixture peer; neither public sync nor state write',compiler='Blood 0.0.22',binary_sha256=sha(binbytes),namespace_distinct=True,interfaces=net['interfaces'],external_route=False,regenerated_prior_events=146,remote_response_bytes_absent_count=absent,local_source_sha256=sha(local),separate_local319_sha256=sha(extra),archival_checkpoint=ad,cases=rec,actual_requests=sum(r['requests']for r in rec),actual_responses=sum(r['responses']for r in rec),current_authority=False,public_peers=False,current_state_written=False,durable_state_written=False)
(W/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
