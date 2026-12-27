#!/usr/bin/env python3
"""Native canonical historical query consumer against cold original roots."""
import sys,json,hashlib,subprocess,tempfile,copy,re
from pathlib import Path
exe,old,new,tn,manifest,query_receipt,proto,protoc=map(Path,sys.argv[1:])
def sha(b):return hashlib.sha256(b).hexdigest()
def read(p,w):
 b=p.read_bytes();assert sha(b)==w,p;return json.loads(b)
assert sha(proto.read_bytes())=='0527905aee91dd1f65615e2ab1147794d8f1a73f38f0989fafe23618a75dec06'
m=read(manifest,'935566eaf4f34b56b3e017b1e16253bab4defc95c60a992843288141b236a625')
prior=read(query_receipt,'a61674f310f4049865165de83ae69b72ee20d940c7fba7c8c0862af385141583')['native_cli']['results']
watch,absent,tnwatch=m['archive'][0]['address'],m['archive'][0]['absent_address'],m['tn10_watch']
roots={p.parent.resolve()for p in [old,new,tn]}
def tree():return {str(f):sha(f.read_bytes())for p in roots for f in p.rglob('*')if f.is_file()}
start=tree();checks=[];accepted=[];roundtrips=0
def call(*args,rc=0,error=None):
 before=tree();r=subprocess.run([str(exe),*map(str,args)],input='',capture_output=True,text=True,timeout=300)
 assert tree()==before;checks.append([str(args[0]),rc])
 assert r.returncode==rc,(args,r.returncode,r.stdout[:160],r.stderr[:300])
 if rc==2:
  assert not r.stdout.strip()and r.stderr.strip()
  if error:assert (error in r.stderr if isinstance(error,str)else any(x in r.stderr for x in error)),(args,r.stderr,error)
  return None
 assert not r.stderr;return r.stdout
def compact(x):return json.dumps(x,separators=(',',':'),ensure_ascii=True).encode()
def seal(r):return compact(dict(receipt=r,receiptSha256=sha(compact(r))))
def proto_cmd(mode,t,data):
 r=subprocess.run([str(protoc),'-I',str(proto.parent),'--'+mode+'='+t,str(proto)],input=data,capture_output=True,timeout=90)
 assert r.returncode==0,r.stderr.decode(errors='replace');return r.stdout
CONSUME='archive-watch-verify-query';QUERY='archive-watch-query-export'
MAL='Malformed, noncanonical, or corrupt notification export';SCOPE='Unsupported or live notification export scope';PROV='Historical receipt does not match exact sealed archive provenance'
def verify(ap,ar,bp,br,rfile,qfile,addresses,*args,**kw):
 before={p:sha(p.read_bytes())for p in (rfile,qfile)if p.is_file()}
 result=call(CONSUME,ap,ar,bp,br,rfile,qfile,*addresses,*args,**kw)
 assert all(sha(p.read_bytes())==h for p,h in before.items());return result
def success(ap,ar,bp,br,rfile,qfile,ws,obj):
 global roundtrips
 result=json.loads(verify(ap,ar,bp,br,rfile,qfile,ws))
 assert result['receiptSha256']==obj['receiptSha256']
 assert result['rpcPayloadSha256']==obj['rpcResponse']['sha256']
 assert result['entryCount']==len(ws)
 for k in ('canonicalQueryEnvelopeVerified','canonicalTypedResponseRoundtripped','exactSealedArchiveProvenanceVerified','exactReceiptBindingVerified','originalRequestOrderVerified','historicalOnly'):assert result[k] is True
 for k in ('currentAuthority','liveBalanceAvailable','actualRpcExchange','subscriptionEstablished','notificationsApplied','ownershipVerified','persistentWrites'):assert result[k] is False
 raw=bytes.fromhex(obj['rpcResponse']['payloadHex']);typ='protowire.GetBalancesByAddressesResponseMessage'
 assert sha(raw)==result['rpcPayloadSha256']
 assert proto_cmd('encode',typ,proto_cmd('decode',typ,raw))==raw
 roundtrips+=1;accepted.append(result);return result
def reject(data,error,ap=old,ar=4996,bp=new,br=5000,ws=(watch,absent),receipt=None):
 qfile=tmp/'bad-query.json';qfile.write_bytes(data);r=receipt if receipt else rp
 verify(ap,ar,bp,br,r,qfile,ws,rc=2,error=error)
assert CONSUME in call('--help')
with tempfile.TemporaryDirectory(prefix='wallet-query-consume-')as t:
 tmp=Path(t);rp=tmp/'receipt.json';qp=tmp/'query.json'
 fraw=call('archive-watch-export',old,4996,new,5000,watch,absent).encode();rp.write_bytes(fraw)
 fquery=call(QUERY,old,4996,new,5000,rp,watch,absent).encode();f=json.loads(fquery);assert f==prior[0]
 qp.write_bytes(fquery);success(old,4996,new,5000,rp,qp,[watch,absent],f)
 qp.write_bytes(fquery.rstrip(b'\n'));success(old,4996,new,5000,rp,qp,[watch,absent],f)
 reversed_query=call(QUERY,old,4996,new,5000,rp,absent,watch).encode();q=json.loads(reversed_query);assert q==prior[1]
 qp.write_bytes(reversed_query);success(old,4996,new,5000,rp,qp,[absent,watch],q)
 # Both query order and exact receipt binding matter.
 reject(fquery,PROV,ws=(absent,watch))
 reject(fquery,PROV,ws=(watch,))
 reject(reversed_query,PROV)
 reject(fquery,PROV,ap=new,ar=5000,bp=old,br=4996)
 rr=tmp/'reverse-receipt.json';rr.write_text(call('archive-watch-export',new,5000,old,4996,watch,absent))
 rq=call(QUERY,new,5000,old,4996,rr,watch,absent).encode();v=json.loads(rq);assert v==prior[2]
 qp.write_bytes(rq);success(new,5000,old,4996,rr,qp,[watch,absent],v)
 # Valid alternate receipt for reverse roots cannot authorize forward query.
 reject(fquery,PROV,receipt=rr)
 for index,(ap,ar,bp,br,ws) in enumerate([(old,4996,old,4996,[watch]),(old,4996,new,5000,[absent]),(new,5000,new,5000,[watch,absent])],3):
  pp=tmp/'other-receipt.json';pp.write_text(call('archive-watch-export',ap,ar,bp,br,*ws))
  qr=call(QUERY,ap,ar,bp,br,pp,*ws).encode();o=json.loads(qr);assert o==prior[index]
  qp.write_bytes(qr);success(ap,ar,bp,br,pp,qp,ws,o)
 # Forge original canonical response with wrong amount and consistent JSON
 # value + newly hashed valid payload; only sealed recomputation can refuse.
 forged=copy.deepcopy(f);wire=forged['rpcResponse'];typ='protowire.GetBalancesByAddressesResponseMessage'
 raw=bytes.fromhex(wire['payloadHex']);text=proto_cmd('decode',typ,raw).decode()
 amt=int(forged['entries'][0]['indexedUtxoTotalSompi']);altered,n=re.subn(r'balance: '+str(amt),f'balance: {amt+1}',text,count=1);assert n==1
 newraw=proto_cmd('encode',typ,altered.encode());assert newraw!=raw and proto_cmd('encode',typ,proto_cmd('decode',typ,newraw))==newraw
 wire['payloadHex']=newraw.hex();wire['sha256']=sha(newraw);forged['entries'][0]['indexedUtxoTotalSompi']=str(amt+1)
 reject(compact(forged),PROV)
 forged=copy.deepcopy(f);forged['entries'][0]['indexedUtxoTotalSompi']='0';reject(compact(forged),PROV)
 forged=copy.deepcopy(f);forged['receiptSha256']='00'*32;reject(compact(forged),PROV)
 forged=copy.deepcopy(f);forged['source']['utxoRoot']='00'*32;reject(compact(forged),PROV)
 forged=copy.deepcopy(f);forged['rpcResponse']['sha256']='00'*32;reject(compact(forged),MAL)
 for k,val in [('actualRpcExchange',True),('liveBalanceAvailable',True),('subscriptionEstablished',True),('resultSemantics','SpendableBalance')]:
  forged=copy.deepcopy(f);forged[k]=val;reject(compact(forged),SCOPE)
 forged=copy.deepcopy(f);forged['rpcResponse']['messageType']='protowire.NotifyUtxosChangedResponseMessage';reject(compact(forged),SCOPE)
 def mutate_wire(b):
  out=copy.deepcopy(f);out['rpcResponse']['payloadHex']=b.hex();out['rpcResponse']['sha256']=sha(b);return compact(out)
 raw=bytes.fromhex(f['rpcResponse']['payloadHex']);assert raw[0]==10
 reject(mutate_wire(bytes([138,0])+raw[1:]),MAL)
 reject(mutate_wire(raw+bytes([194,62,3,10,1,65])),MAL) # field1000 error: never accepted as query status
 # Duplicate valid repeated entry
 assert raw[1]<128
 reject(mutate_wire(raw+raw[:2+raw[1]]),MAL)
 forged=copy.deepcopy(f);forged['x']=1;reject(compact(forged),PROV)
 reject(fquery.rstrip(b'\n')+b'\n\n',[MAL,PROV])
 duplicate=compact(f).replace(b'"historicalOnly":true',b'"historicalOnly":true,"historicalOnly":true',1)
 reject(duplicate,[MAL,PROV])
 # Receipt fails even when the query is untouched; no genuine result
 # from a rehashed live-scope producer receipt.
 badr=tmp/'bad-receipt.json';orig=json.loads(fraw)['receipt'];orig['currentAuthority']=True;badr.write_bytes(seal(orig))
 reject(fquery,SCOPE,receipt=badr)
 qp.write_bytes(fquery);link=tmp/'link';link.symlink_to(qp);verify(old,4996,new,5000,rp,link,[watch,absent],rc=2,error=MAL)
 over=tmp/'oversized';over.write_bytes(b'x'*32770);verify(old,4996,new,5000,rp,over,[watch,absent],rc=2,error=MAL)
 verify(old,4996,new,5000,rp,tmp/'missing',[watch,absent],rc=2,error=MAL)
 verify(old,4996,tn,5000,rp,qp,[watch,absent],rc=2,error='Archive active checkpoint')
 call('current-watch-verify-query',tn,rp,qp,tnwatch,rc=2,error='Unsupported read-only')
 call('notify-utxos-changed',tn,tnwatch,rc=2,error='Unsupported read-only')
 call('sign',tn,rc=2,error='Unsupported read-only')
 call('broadcast',tn,rc=2,error='Unsupported read-only')
 n=json.loads(call('node-balance',tn,tnwatch,rc=3));assert n['balance']is None and n['availability']=='UnavailableUnsynced'
assert tree()==start
print(json.dumps(dict(native_cold_subprocess_checks=len(checks),query_consumer_commands=sum(c[0]==CONSUME for c in checks),accepted=len(accepted),refused=sum(c==[CONSUME,2]for c in checks),original_protobuf_roundtrips=roundtrips,
 rehashed_valid_forgery_refused=True,original_query_producer_results_unchanged=6,cold_files=len(start),all_cold_files_unchanged=True,results=accepted,checks=checks),indent=2))
