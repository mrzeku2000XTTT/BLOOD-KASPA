#!/usr/bin/env python3
"""Official protowire request and error response byte fixtures. No current
UTXO query outside this local read-only experiment. No wallet secrets."""
from pathlib import Path
import hashlib,json,argparse,shutil,subprocess,sys
H=Path(__file__).resolve().parent;P=H.parent;R=P.parent
sha=lambda b:hashlib.sha256(b).hexdigest()
def read(p,want=None):
 b=p.read_bytes()
 if want:assert sha(b)==want,p
 return b
def put(p,s,c):
 if c:assert p.read_text()==s,p
 else:p.write_text(s)
def var(n):
 b=b''
 while n>=128:b+=bytes([(n&127)|128]);n>>=7
 return b+bytes([n])
def msg(f,b):return var(f*8+2)+var(len(b))+b
def sc(f,n):return var(f*8)+var(n)
def scalar(f,n):return sc(f,n)if n else b''
def txt(f,s):return msg(f,s.encode())
def arr(b):return '['+','.join(map(str,b))+']'
def main():
 a=argparse.ArgumentParser();a.add_argument('--check',action='store_true');a.add_argument('--protoc',default=shutil.which('protoc')or shutil.which('vtkprotoc-pv5.13'));o=a.parse_args()
 refs={x:sha(read(R/x))for x in ['rpc/grpc/core/proto/rpc.proto','rpc/grpc/core/proto/messages.proto','rpc/grpc/core/src/convert/message.rs','rpc/grpc/core/src/convert/utxo_cursor.rs','rpc/service/src/service.rs','rpc/core/src/error.rs','rpc/core/src/model/address.rs','rpc/core/src/model/message.rs','indexes/utxoindex/src/stores/script_public_keys.rs','indexes/utxoindex/src/index.rs','indexes/core/src/indexed_utxos.rs','rpc/service/src/converter/index.rs']}
 sdk=json.loads(read(P/'wallet/fixtures/sdk-v2.3.0-addresses.json','c21300a52d54b5297a347c090067fe9f03b3f066589ef217088329d9326cfdce'))
 test=next(x['address']for x in sdk if x['prefix']=='kaspatest'and x['version']==0 and x['payloadHex']=='00'*32)
 mainaddr=next(x['address']for x in sdk if x['prefix']=='kaspa'and x['version']==0 and x['payloadHex']=='00'*32)
 histlook='00'*32;cid='11'*32;spk='20'+'00'*32+'ac';pt=txt(1,histlook)+sc(2,7)
 pc=f'startAddress:"{test}" startDaaScore:123 startOutpoint {{ transactionId:"{histlook}" index:7 }}'
 v2cursor=txt(1,test)+sc(2,123)+msg(3,pt)
 spkmsg=txt(2,spk);cc=txt(1,cid)+sc(2,123)+msg(3,spkmsg)+msg(4,pt)
 noindex='Method unavailable. Run the node with the --utxoindex argument.'
 nohistory='Current UTXO return-address history unavailable: no authenticated current accepted history'
 nomempool='Current address mempool unavailable: no active authenticated current mempool'
 badaddr='The address is invalid';badconvert='Invalid wallet or UTXO index request fields';badfilter='transaction query must either not filter transactions or include orphans'
 rows=[
  ('utxos','Utxos','getUtxosByAddresses',1052,txt(1,test)+txt(1,mainaddr),f'addresses:"{test}" addresses:"{mainaddr}"',noindex,None,2,0,False),
  ('single_balance','Balance','getBalanceByAddress',1077,txt(1,test),f'address:"{test}"',noindex,None,1,0,False),
  ('multi_balance','Balances','getBalancesByAddresses',1079,txt(1,test)+txt(1,test),f'addresses:"{test}" addresses:"{test}"',noindex,None,2,0,False),
  ('utxos_v2_cursor','UtxosV2','getUtxosByAddressesV2',1120,txt(1,test)+sc(2,0)+sc(3,2**64-1)+msg(4,v2cursor)+sc(8,50),f'addresses:"{test}" fromDaaScore:0 toDaaScore:{2**64-1} Cursor {{ {pc} }} limit:50',noindex,None,1,0,True),
  ('utxos_v2_empty','UtxosV2','getUtxosByAddressesV2',1120,b'','',noindex,None,0,0,False),
  ('covenant_page','CovenantUtxos','getUtxosByCovenantIds',1122,txt(1,cid)+sc(2,1)+sc(3,123)+msg(4,spkmsg)+msg(5,cc)+sc(6,100),f'covenantIds:"{cid}" fromDaaScore:1 toDaaScore:123 scriptPublicKeys {{scriptPublicKey:"{spk}"}} Cursor {{startCovenantId:"{cid}" startDaaScore:123 startScriptPublicKey {{scriptPublicKey:"{spk}"}} startOutpoint {{transactionId:"{histlook}" index:7}}}} budget:100',noindex,None,0,1,True),
  ('covenant_empty','CovenantUtxos','getUtxosByCovenantIds',1122,b'','',noindex,None,0,0,False),
  ('supply','CoinSupply','getCoinSupply',1086,b'','',noindex,None,0,0,False),
  ('return_addr','ReturnAddress','getUtxoReturnAddress',1112,txt(1,histlook)+sc(2,42),f'txid:"{histlook}" accepting_block_daa_score:42',nohistory,None,0,0,False),
  ('mempool_addr','MempoolByAddress','getMempoolEntriesByAddresses',1084,txt(1,test)+sc(2,1)+sc(3,1),f'addresses:"{test}" includeOrphanPool:true filterTransactionPool:true',nomempool,None,1,0,False),
  ('mempool_bad_filter','MempoolByAddress','getMempoolEntriesByAddresses',1084,txt(1,test)+sc(3,1),f'addresses:"{test}" filterTransactionPool:true',badfilter,'InconsistentMempool',0,0,False),
  ('invalid_address','Balance','getBalanceByAddress',1077,txt(1,'invalid'),'address:"invalid"',badaddr,'InvalidAddress',0,0,False),
  ('invalid_return_id','ReturnAddress','getUtxoReturnAddress',1112,txt(1,'invalid'),'txid:"invalid"',badconvert,'InvalidConversion',0,0,False),
 ]
 proto=R/'rpc/grpc/core/proto'
 def encode(kind,s):return subprocess.check_output([o.protoc,f'-I{proto}',f'--encode=protowire.{kind}','messages.proto'],input=s.encode())
 def decode(kind,b):return subprocess.check_output([o.protoc,f'-I{proto}',f'--decode=protowire.{kind}','messages.proto'],input=b).decode()
 cases=[]
 for j,(name,m,route,field,payload,text,err,invalid,addresses,covenants,cursor)in enumerate(rows):
  id=0 if j==0 else 2**64-1 if j==3 else 200+j
  req=scalar(101,id)+msg(field,payload);actual=encode('KaspadRequest',f'id:{id} {route}Request {{ {text} }}');assert req==actual,(name,req.hex(),actual.hex())
  answer=scalar(101,id)+msg(field+1,msg(1000,txt(1,err)))
  assert encode('KaspadResponse',f'id:{id} {route}Response {{error {{message:{json.dumps(err)}}}}}')==answer
  d=decode('KaspadResponse',answer);assert route+'Response {' in d and 'error {'in d
  cases.append(dict(name=name,method=m,route=route,field=field,id=id,payload=payload.hex(),request=req.hex(),response=answer.hex(),error=err,invalid=invalid,addresses=addresses,covenants=covenants,cursor=cursor))
 malformed=[('duplicate_balance','Balance',1077,txt(1,test)+txt(1,test)),('unknown_field','Utxos',1052,txt(2,test)),('bad_utf8','Balance',1077,msg(1,b'\xff')),
 ('wrong_wire','Balances',1079,sc(1,1)),('nonminimal','Balance',1077,b'\x0a\x81\x00a'),('bad_nested_cursor','UtxosV2',1120,msg(4,b'\x1a\x05x')),
 ('duplicate_from','UtxosV2',1120,sc(2,1)+sc(2,2)),('oversize','Balance',1077,b'x'*4097),('bad_bool','MempoolByAddress',1084,sc(2,2)),('supply_unknown','CoinSupply',1086,sc(1,0))]
 result=dict(reference_sha256=refs,address_fixture_sha256=sha(read(P/'wallet/fixtures/sdk-v2.3.0-addresses.json')),cases=cases,
    malformed=[dict(name=n,method=m,field=f,payload=b.hex())for n,m,f,b in malformed],malformed_envelope=(sc(101,400)+msg(malformed[0][2],malformed[0][3])).hex(),
    current_index_available=False,current_balances_available=False,current_mempool_available=False,noindex_error=noindex)
 put(H/'rpc-fixture-manifest.json',json.dumps(result,indent=2)+'\n',o.check)
 s=['namespace kaspa.wallet_index_rpc','test "vm pinned wallet and index request schema bounds and conversion" {']
 for x in cases:
  if x['invalid']:s += [f'    assert inspect(.{x["method"]},{arr(bytes.fromhex(x["payload"]))}) is .Err(.{x["invalid"]})']
  else:s += [f'    let .Ok(q)=inspect(.{x["method"]},{arr(bytes.fromhex(x["payload"]))}) else{{assert false;return}}',f'    assert q.addresses=={x["addresses"]} && q.covenants=={x["covenants"]} && q.has_cursor=={str(x["cursor"]).lower()}']
  if x['invalid'] is None:
   opts={'utxos_v2_cursor':('Some(0)','Some(std.u64.MAX)','Some(50)','None','None',0,False,False),
         'covenant_page':('Some(1)','Some(123)','None','Some(100)','None',1,False,False),
         'return_addr':('None','None','None','None','Some(42)',0,False,False),
         'mempool_addr':('None','None','None','None','None',0,True,True)}
   a,b,c,d,e,g,h,i=opts.get(x['name'],('None','None','None','None','None',0,False,False))
   s += [f'    assert q.from_daa==.{a} && q.to_daa==.{b} && q.limit==.{c} && q.budget==.{d} && q.accepting_daa==.{e} && q.script_filters=={g} && q.include_orphan_pool=={str(h).lower()} && q.filter_transaction_pool=={str(i).lower()}']
 for name,meth,f,b in malformed:s+=['    assert inspect(.Balance,Vec.filled(4097,0u8)) is .Err(.Malformed)'if name=='oversize' else f'    assert inspect(.{meth},{arr(b)}) is .Err(.Malformed)']
 s+=['}','test "vm exact official RPCError response only and no current index values" {']
 for x in cases:
  err='unavailable(.'+x['method']+')'if x['invalid'] is None else json.dumps(x['error'])
  s+=[f'    assert error_wire({x["id"]},.{x["method"]},{err})=={arr(bytes.fromhex(x["response"]))}']
 s+=['}'];put(H/'app/tests.blood','\n'.join(s)+'\n',o.check)
 print('Official protoc request/error reference cases',len(cases),'bounded malformed parser cases',len(malformed),flush=True)
if __name__=='__main__':main()
