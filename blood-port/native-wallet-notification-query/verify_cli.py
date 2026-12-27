#!/usr/bin/env python3
"""Cold native CLI query: independent original archive row sums + original protobuf."""
import sys,json,hashlib,subprocess,tempfile,copy,re
from pathlib import Path
exe,old,new,tn,manifest,source_receipt,verifier_receipt,proto,protoc=map(Path,sys.argv[1:])
def sha(b):return hashlib.sha256(b).hexdigest()
def read(p,w):
 b=p.read_bytes();assert sha(b)==w,p;return json.loads(b)
assert sha(proto.read_bytes())=='0527905aee91dd1f65615e2ab1147794d8f1a73f38f0989fafe23618a75dec06'
m=read(manifest,'935566eaf4f34b56b3e017b1e16253bab4defc95c60a992843288141b236a625')
a=read(source_receipt,'67c5e580fe55a943ca97bfb64addc67b0dfb42d920832b5db5a44c6c78d6bd53')
vr=read(verifier_receipt,'8465f0ba61e1f8b83f7032d6e2934a1090efd24841487a47423bd61447e7c89c')['native_cli']
watch,absent,tnwatch=m['archive'][0]['address'],m['archive'][0]['absent_address'],m['tn10_watch']
scripts={watch:'20faf635b55a0dfd8344370b504d282c8dbdf585b0a77ac04cec49229f39a7aa89ac',absent:'20'+'00'*32+'ac'}
totals={};matched={}
for item in m['archive']:
 row=item['row'];x=a['actual_children'][str(row)];assert x['root']==item['root'] and x['row_count']==item['count']==len(x['rows'])
 totals[row]={w:sum(r['value']for r in x['rows']if r['version']==0 and r['script']==spk)for w,spk in scripts.items()}
 matched[row]={w:sum(r['version']==0 and r['script']==spk for r in x['rows'])for w,spk in scripts.items()}
 b=item['balance'];assert totals[row][watch]==b['mature']+b['pending']+b['stasis_amount_diagnostic']
 assert matched[row][watch]==b['mature_utxo_count']+b['pending_utxo_count']+b['stasis_utxo_count']
 assert totals[row][absent]==matched[row][absent]==0
 assert totals[row][watch]>b['mature']
roots={p.parent.resolve()for p in [old,new,tn]}
def tree():return {str(f):sha(f.read_bytes())for p in roots for f in p.rglob('*')if f.is_file()}
start=tree();checks=[];results=[];original_pb_roundtrips=0
def call(*args,rc=0,error=None):
 before=tree();r=subprocess.run([str(exe),*map(str,args)],input='',capture_output=True,text=True,timeout=300)
 assert tree()==before;checks.append([str(args[0]),rc])
 assert r.returncode==rc,(args,r.returncode,r.stdout[:160],r.stderr[:300])
 if rc==2:
  assert not r.stdout.strip()and r.stderr.strip()
  if error:assert error in r.stderr,(args,r.stderr,error)
  return None
 assert not r.stderr
 return r.stdout
def compact(x):return json.dumps(x,separators=(',',':'),ensure_ascii=True).encode()
def seal(r):return compact(dict(receipt=r,receiptSha256=sha(compact(r))))
def proto_cmd(mode,t,data):
 r=subprocess.run([str(protoc),'-I',str(proto.parent),'--'+mode+'='+t,str(proto)],input=data,capture_output=True,timeout=90)
 assert r.returncode==0,r.stderr.decode(errors='replace');return r.stdout
QUERY='archive-watch-query-export';MAL='Malformed, noncanonical, or corrupt notification export';SCOPE='Unsupported or live notification export scope';PROV='Historical receipt does not match exact sealed archive provenance'
def query(path,receipt,ap,ar,bp,br,ws):
 global original_pb_roundtrips
 digest=sha(path.read_bytes())
 r=json.loads(call(QUERY,ap,ar,bp,br,path,*ws))
 assert sha(path.read_bytes())==digest
 assert r['receiptSha256']==receipt['receiptSha256']
 assert r['source']==receipt['receipt']['after']
 assert r['responseStatus']=='VerifiedHistoricalProjection' and r['resultSemantics']=='AllIndexedUnspentAmountsNotSpendableBalance'
 assert r['queryOrder']=='OriginalRequestOrder'
 for k in ('canonicalEnvelopeVerified','exactSealedArchiveProvenanceVerified','historicalOnly'):assert r[k] is True
 for k in ('currentAuthority','liveBalanceAvailable','actualRpcExchange','subscriptionEstablished','notificationsApplied','ownershipVerified','persistentWrites'):assert r[k] is False
 assert r['entries']==[dict(address=w,indexedUtxoTotalSompi=str(totals[br][w]))for w in ws]
 wire=r['rpcResponse'];typ='protowire.GetBalancesByAddressesResponseMessage';assert wire['messageType']==typ
 b=bytes.fromhex(wire['payloadHex']);assert sha(b)==wire['sha256']
 # Independently encode expected request order and original raw archive
 # sums using pinned original protoc; default absent amount omitted.
 txt=''.join(f'entries {{ address: "{w}" balance: {totals[br][w]} }}\n'for w in ws).encode()
 assert proto_cmd('encode',typ,txt)==b
 assert proto_cmd('encode',typ,proto_cmd('decode',typ,b))==b
 assert b'error' not in proto_cmd('decode',typ,b)
 original_pb_roundtrips+=1;results.append(r);return r
def reject(data,error,ap=old,ar=4996,bp=new,br=5000,ws=(watch,absent)):
 path=tmp/'bad.json';path.write_bytes(data);d=sha(data)
 call(QUERY,ap,ar,bp,br,path,*ws,rc=2,error=error)
 assert sha(path.read_bytes())==d
assert QUERY in call('--help')
with tempfile.TemporaryDirectory(prefix='wallet-notify-query-')as t:
 tmp=Path(t);path=tmp/'receipt.json'
 fraw=call('archive-watch-export',old,4996,new,5000,watch,absent).encode();f=json.loads(fraw)
 path.write_bytes(fraw)
 assert json.loads(call('archive-watch-verify-export',old,4996,new,5000,path,watch,absent))==vr['forward_verified']
 x=query(path,f,old,4996,new,5000,[watch,absent])
 y=query(path,f,old,4996,new,5000,[absent,watch])
 assert x['receiptSha256']==y['receiptSha256'] and x['rpcResponse']!=y['rpcResponse']
 revraw=call('archive-watch-export',new,5000,old,4996,watch,absent).encode();rev=json.loads(revraw);path.write_bytes(revraw)
 assert json.loads(call('archive-watch-verify-export',new,5000,old,4996,path,watch,absent))==vr['reverse_verified']
 query(path,rev,new,5000,old,4996,[watch,absent])
 for ap,ar,bp,br,ws in [(old,4996,old,4996,[watch]),(old,4996,new,5000,[absent]),(new,5000,new,5000,[watch,absent])]:
  raw=call('archive-watch-export',ap,ar,bp,br,*ws).encode();path.write_bytes(raw.rstrip(b'\n'));query(path,json.loads(raw),ap,ar,bp,br,ws)
 # Same valid canonical producer receipt must be refused for wrong
 # provenance or watch roster, even if response would otherwise match.
 reject(fraw,PROV,ap=new,ar=5000,bp=old,br=4996)
 reject(fraw,PROV,ws=(watch,))
 reject(fraw,'Archive active checkpoint',br=4996)
 reject(fraw,'Invalid or duplicate watch',ws=(watch,watch))
 reject(fraw,'Invalid or duplicate watch',ws=(tnwatch,))
 # No query result or typed response on any failed verification.
 r=copy.deepcopy(f);r['receiptSha256']='00'*32;reject(compact(r),MAL)
 for k,v,e in [('currentAuthority',True,SCOPE),('actualTransportFramesObserved',True,SCOPE),('schema','live.notification.v1',SCOPE)]:
  r=copy.deepcopy(f['receipt']);r[k]=v;reject(seal(r),e)
 r=copy.deepcopy(f['receipt']);r['after']['utxoRoot']='00'*32;reject(seal(r),PROV)
 # Valid original-schema forged notification, both integrity hashes
 # recomputed, still cannot authorize even the local historical query.
 r=copy.deepcopy(f['receipt']);u=r['utxosChanged'];raw=bytes.fromhex(u['payloadHex']);typ='protowire.UtxosChangedNotificationMessage'
 txt=proto_cmd('decode',typ,raw).decode();changed,n=re.subn(r'amount: (\d+)',lambda m:'amount: '+str(int(m[1])+1),txt,count=1);assert n==1
 newraw=proto_cmd('encode',typ,changed.encode());assert newraw!=raw;u['payloadHex']=newraw.hex();u['sha256']=sha(newraw)
 reject(seal(r),PROV)
 path.write_bytes(fraw);symlink=tmp/'link';symlink.symlink_to(path)
 call(QUERY,old,4996,new,5000,symlink,watch,absent,rc=2,error=MAL)
 over=tmp/'oversized';over.write_bytes(b'x'*262241)
 call(QUERY,old,4996,new,5000,over,watch,absent,rc=2,error=MAL)
 call(QUERY,old,4996,new,5000,tmp/'absent',watch,absent,rc=2,error=MAL)
 call(QUERY,old,4996,tn,5000,path,watch,absent,rc=2,error='Archive active checkpoint')
 call('current-watch-query-export',tn,path,tnwatch,rc=2,error='Unsupported read-only')
 call('notify-utxos-changed',tn,tnwatch,rc=2,error='Unsupported read-only')
 call('sign',tn,rc=2,error='Unsupported read-only')
 call('broadcast',tn,rc=2,error='Unsupported read-only')
 n=json.loads(call('node-balance',tn,tnwatch,rc=3));assert n['balance']is None and n['availability']=='UnavailableUnsynced'
assert tree()==start
print(json.dumps(dict(native_cold_subprocess_checks=len(checks),receipt_query_commands=sum(c[0]==QUERY for c in checks),
 successful_historical_queries=len(results),refused_queries=sum(c==[QUERY,2]for c in checks),original_protobuf_roundtrips=original_pb_roundtrips,
 independent_original_row_totals=totals,independent_original_matching_rows=matched,cold_files=len(start),all_cold_files_unchanged=True,verified_consumer_unchanged=True,results=results,checks=checks),indent=2))
