#!/usr/bin/env python3
"""Actual cold native receipt verifier; all forged receipts live only in a temporary test directory."""
import sys,json,hashlib,subprocess,tempfile,re,copy
from pathlib import Path
exe,old,new,tn,manifest,export_receipt,proto,protoc=map(Path,sys.argv[1:])
def sha(b):return hashlib.sha256(b).hexdigest()
def read(p,w):
 b=p.read_bytes();assert sha(b)==w,p;return json.loads(b)
assert sha(proto.read_bytes())=='0527905aee91dd1f65615e2ab1147794d8f1a73f38f0989fafe23618a75dec06'
v=read(export_receipt,'8f5d2b93b2d1915e9507d1e345b5d0969a4de066be17ccd9b571c9553de9358b')['native_cli']
m=read(manifest,'935566eaf4f34b56b3e017b1e16253bab4defc95c60a992843288141b236a625')
watch,absent,tnwatch=m['archive'][0]['address'],m['archive'][0]['absent_address'],m['tn10_watch']
roots={p.parent.resolve()for p in [old,new,tn]}
def tree():return {str(f):sha(f.read_bytes())for p in roots for f in p.rglob('*')if f.is_file()}
start=tree();checks=[];valid=0;malformed=0;scope=0;provenance=0
def call(*args,rc=0,error=None):
 b=tree();r=subprocess.run([str(exe),*map(str,args)],input='',capture_output=True,text=True,timeout=300)
 assert tree()==b
 assert r.returncode==rc,(args,r.returncode,r.stdout[:160],r.stderr[:300]);checks.append([args[0],rc])
 if rc==2:
  assert not r.stdout.strip()and r.stderr.strip()
  if error:assert (error in r.stderr if isinstance(error,str)else any(x in r.stderr for x in error)),(args,r.stderr,error)
  return None
 if args[0]=='--help':return r.stdout
 assert not r.stderr
 return r.stdout
def compact(x):return json.dumps(x,separators=(',',':'),ensure_ascii=True).encode()
def seal(r):return compact(dict(receipt=r,receiptSha256=sha(compact(r))))
def payload(r,key,raw):
 r[key]['payloadHex']=raw.hex();r[key]['sha256']=sha(raw)
def proto_cmd(mode,t,data):
 r=subprocess.run([str(protoc),'-I',str(proto.parent),'--'+mode+'='+t,str(proto)],input=data,capture_output=True,timeout=90)
 assert r.returncode==0,r.stderr.decode(errors='replace');return r.stdout
MAL='Malformed, noncanonical, or corrupt notification export';SCOPE='Unsupported or live notification export scope';PROV='Historical receipt does not match exact sealed archive provenance'
def ok(obj,data,**kw):
 global valid
 path=tmp/'input.json';path.write_bytes(data)
 args=['archive-watch-verify-export',kw.get('a',old),kw.get('ar',4996),kw.get('b',new),kw.get('br',5000),path,*kw.get('w',[watch,absent])]
 digest=sha(path.read_bytes());r=json.loads(call(*args));assert sha(path.read_bytes())==digest
 x=obj['receipt'];assert r['receiptSha256']==obj['receiptSha256']
 for k in ('addedCount','removedCount','pairedMetadataUpdates'):assert r[k]==x[k]
 assert r['utxosChangedPayloadRoundtripped']==(x['utxosChanged']is not None)
 assert r['virtualDaaEndpointRoundtripped']==(x['virtualDaaEndpoint']is not None)
 assert r['canonicalEnvelopeVerified']and r['exactSealedArchiveProvenanceVerified']and r['historicalOnly']
 for k in ('actualNotificationOrderKnown','actualTransportFramesObserved','currentAuthority','liveBalanceAvailable','ownershipVerified','notificationsApplied','persistentWrites'):assert r[k]is False
 valid+=1;return r
def bad(data,error,**kw):
 global malformed,scope,provenance
 path=tmp/'bad.json';path.write_bytes(data)
 args=['archive-watch-verify-export',kw.get('a',old),kw.get('ar',4996),kw.get('b',new),kw.get('br',5000),path,*kw.get('w',[watch,absent])]
 digest=sha(path.read_bytes());call(*args,rc=2,error=error);assert sha(path.read_bytes())==digest
 if error==MAL:malformed+=1
 elif error==SCOPE:scope+=1
 elif error==PROV:provenance+=1
def changed(obj,func):
 r=copy.deepcopy(obj['receipt']);func(r);return seal(r)
assert 'archive-watch-verify-export' in call('--help')
with tempfile.TemporaryDirectory(prefix='wallet-notify-verify-')as tmpname:
 tmp=Path(tmpname)
 fraw=call('archive-watch-export',old,4996,new,5000,watch,absent).encode();f=json.loads(fraw)
 rraw=call('archive-watch-export',new,5000,old,4996,watch,absent).encode();r=json.loads(rraw)
 assert f==v['forward'] and r==v['reverse']
 forward_result=ok(f,fraw)
 assert ok(f,compact(f),w=[absent,watch])==forward_result
 reverse_result=ok(r,rraw,a=new,ar=5000,b=old,br=4996)
 for a,ar,b,br,w in [(old,4996,old,4996,[watch]),(old,4996,new,5000,[absent]),(new,5000,new,5000,[watch])]:
  data=call('archive-watch-export',a,ar,b,br,*w).encode();obj=json.loads(data)
  ok(obj,data,a=a,ar=ar,b=b,br=br,w=w)
 # Integrity tests and fully rehashed malicious candidate envelopes.
 broken=copy.deepcopy(f);broken['receiptSha256']='00'*32;bad(compact(broken),MAL)
 bad(changed(f,lambda x:x['utxosChanged'].__setitem__('sha256','00'*32)),MAL)
 bad(changed(f,lambda x:x.__setitem__('currentAuthority',True)),SCOPE)
 bad(changed(f,lambda x:x.__setitem__('actualNotificationOrderKnown',True)),SCOPE)
 bad(changed(f,lambda x:x.__setitem__('schema','live.wallet.notification.v2')),SCOPE)
 bad(changed(f,lambda x:x['before'].__setitem__('utxoRoot','00'*32)),PROV)
 bad(fraw,PROV,a=new,ar=5000,b=old,br=4996)
 bad(fraw,PROV,w=[watch])
 raw=bytes.fromhex(f['receipt']['utxosChanged']['payloadHex']);assert raw[0]==10
 bad(changed(f,lambda x:payload(x,'utxosChanged',bytes([138,0])+raw[1:])),MAL)
 bad(changed(f,lambda x:payload(x,'utxosChanged',raw+bytes([24,1]))),MAL)
 # Duplicate first canonical repeated entry with a recomputed valid digest/count.
 pos=1;n=0;shift=0
 while True:
  b=raw[pos];pos+=1;n|=(b&127)<<shift;shift+=7
  if b<128:break
 first=raw[:pos+n]
 def dupe(x):
  payload(x,'utxosChanged',first+raw);x['addedCount']+=1
 bad(changed(f,dupe),MAL)
 bad(changed(f,lambda x:payload(x,'virtualDaaEndpoint',bytes.fromhex(x['virtualDaaEndpoint']['payloadHex'])+b'\x08\x01')),MAL)
 bad(changed(f,lambda x:x.__setitem__('addedCount',x['addedCount']+1)),MAL)
 bad(changed(f,lambda x:x['utxosChanged'].__setitem__('payloadHex',x['utxosChanged']['payloadHex'].upper())),MAL)
 # Structurally valid protobuf forged amount; independently encode original schema,
 # recompute both hashes. Only sealed historical provenance should reject it.
 typ='protowire.UtxosChangedNotificationMessage';text=proto_cmd('decode',typ,raw).decode()
 altered,n=re.subn(r'amount: (\d+)',lambda m:'amount: '+str(int(m.group(1))+1),text,count=1);assert n==1
 fake=proto_cmd('encode',typ,altered.encode());assert fake!=raw and proto_cmd('encode',typ,proto_cmd('decode',typ,fake))==fake
 bad(changed(f,lambda x:payload(x,'utxosChanged',fake)),PROV)
 bad(changed(f,lambda x:x.__setitem__('extraField',True)),PROV)
 # Duplicate JSON field carrying the same value, with an internally correct
 # raw receipt hash. Either strict JSON parsing or exact rooted regeneration refuses.
 dup=compact(f['receipt']).replace(b'"historicalOnly":true',b'"historicalOnly":true,"historicalOnly":true',1)
 bad(b'{"receipt":'+dup+b',"receiptSha256":"'+sha(dup).encode()+b'"}',[MAL,PROV])
 bad(compact(f)+b'\n\n',MAL)
 # Bounded no-follow file checks. Only files under the test temp are written.
 path=tmp/'good.json';path.write_bytes(fraw);link=tmp/'symlink.json';link.symlink_to(path)
 call('archive-watch-verify-export',old,4996,new,5000,link,watch,absent,rc=2,error=MAL)
 over=tmp/'oversized.json';over.write_bytes(b'x'*262241)
 call('archive-watch-verify-export',old,4996,new,5000,over,watch,absent,rc=2,error=MAL)
 call('archive-watch-verify-export',old,4996,new,5000,tmp/'absent.json',watch,absent,rc=2,error=MAL)
 call('archive-watch-verify-export',old,4996,new,4996,path,watch,absent,rc=2,error='Archive active checkpoint')
 call('current-watch-verify-export',tn,path,tnwatch,rc=2,error='Unsupported read-only')
 call('sign',tn,rc=2,error='Unsupported read-only')
 call('broadcast',tn,rc=2,error='Unsupported read-only')
 n=json.loads(call('node-balance',tn,tnwatch,rc=3));assert n['balance']is None and n['availability']=='UnavailableUnsynced'
assert tree()==start
print(json.dumps(dict(native_cold_subprocess_checks=len(checks),receipt_verification_commands=sum(c[0]=='archive-watch-verify-export'for c in checks),
 valid_canonical_receipts=valid,refused_malformed_count=malformed,refused_live_scope_count=scope,refused_provenance_count=provenance,
 rehashed_valid_protobuf_forgery_refused=True,symlink_and_oversize_refused=True,cold_files=len(start),all_cold_files_unchanged=True,
 forward_verified=forward_result,reverse_verified=reverse_result,checks=checks),indent=2))
