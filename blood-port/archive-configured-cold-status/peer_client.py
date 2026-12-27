"""Separate official-protobuf P2P keepalive client, namespace-local only."""
import argparse,hashlib,json,sys,os,queue,subprocess as sp
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--port',type=int,required=True);p.add_argument('--upstream',type=Path,required=True);p.add_argument('--protoc',required=True);p.add_argument('--grpc-site',type=Path);p.add_argument('--case',choices=('hello_only','locator_refused','wrong_network'),required=True);p.add_argument('--root',type=Path,required=True);a=p.parse_args();assert __debug__
assert set(l.split(':',1)[0].strip()for l in Path('/proc/net/dev').read_text().splitlines()if ':'in l)=={'lo'} and os.readlink('/proc/self/ns/net')!=os.environ['OUTER_NETNS'] and len(Path('/proc/net/route').read_text().splitlines())<=1
a.root.mkdir();proto=a.root/'proto';proto.mkdir();u=a.upstream/'protocol/p2p/proto';sha=lambda b:hashlib.sha256(b).hexdigest();assert sha((u/'p2p.proto').read_bytes())=='6d372d73c5b4148b6ff8bfce8967135e03807e660efe295815dee93397bfc4c4' and sha((u/'messages.proto').read_bytes())=='d75d4b0f4b3eb62412cca70aad33226e6d75a3cc5bb501bd3eca303a12a34eb3';sp.check_call([a.protoc,'-I'+str(u),'--python_out='+str(proto),'messages.proto','p2p.proto']);sys.path.insert(0,str(proto));
if a.grpc_site:sys.path.insert(0,str(a.grpc_site))
import grpc,google.protobuf,messages_pb2 as m,p2p_pb2 as p
assert grpc.__version__=='1.71.0' and google.protobuf.__version__=='5.29.5'
sendq=queue.Queue();sent=[];received=[];frames=[]
def ser(x):return x.SerializeToString(deterministic=True)
def send(**d):b=ser(m.KaspadMessage(**d));sent.append(b);sendq.put(b)
def iterator():
 while True:
  v=sendq.get(timeout=50)
  if v is None:return
  yield v
network='kaspa-devnet-cold-archive-status-lab';agent='/BloodColdArchiveStatusClient:0.0.22/'
send(version=p.VersionMessage(protocolVersion=11,id=bytes([240])*16,network='kaspa-testnet-10'if a.case=='wrong_network'else network,disableRelayTx=True,userAgent=agent))
code=grpc.StatusCode.OK
with grpc.insecure_channel('127.0.0.1:'+str(a.port))as channel:
 call=channel.stream_stream('/protowire.P2P/MessageStream',request_serializer=lambda b:b,response_deserializer=lambda b:b)
 try:
  for raw in call(iterator(),timeout=60):
   z=m.KaspadMessage.FromString(raw);assert ser(z)==raw;received.append(raw);f=z.WhichOneof('payload');frames.append(f)
   if f=='version':
    v=z.version;assert len(received)==1 and v.protocolVersion==11 and v.services==0 and v.id==bytes([241])*16 and v.network==network and v.disableRelayTx and v.userAgent=='/BloodColdArchiveStatus:0.0.22/'
    if a.case!='wrong_network':send(verack=p.VerackMessage())
   elif f=='verack':assert a.case!='wrong_network' and frames==['version','verack']
   elif f=='ready':assert frames==['version','verack','ready'];send(ready=p.ReadyMessage())
   elif f=='ping':
    assert frames==['version','verack','ready','ping'] and z.ping.nonce==604;send(pong=p.PongMessage(nonce=604))
    if a.case=='locator_refused':send(requestIBDChainBlockLocator=p.RequestIBDChainBlockLocatorMessage())
    sendq.put(None)
   else:raise AssertionError(f)
 except grpc.RpcError as e:code=e.code()
 finally:sendq.put(None)
if a.case=='wrong_network':assert code==grpc.StatusCode.INVALID_ARGUMENT and frames in ([],['version']) and len(sent)==1
elif a.case=='locator_refused':assert code==grpc.StatusCode.UNIMPLEMENTED and frames==['version','verack','ready','ping'] and len(sent)==5
else:assert code==grpc.StatusCode.OK and frames==['version','verack','ready','ping'] and len(sent)==4
r=dict(case=a.case,client_pid=os.getpid(),status=code.value[0],sent=len(sent),received=len(received),received_kinds=frames,matched_pong=a.case!='wrong_network',exact_official_protobuf=True,response_hashes=[sha(x)for x in received]);print(json.dumps(r),flush=True)
