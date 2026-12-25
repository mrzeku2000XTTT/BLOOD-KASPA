#!/usr/bin/env python3
"""Exact official protobuf compiler fixture reference for mining RPC errors.
No network, real mining template, job, recipient submission or signing."""
from pathlib import Path
import argparse,hashlib,json,shutil,subprocess,sys
H=Path(__file__).resolve().parent;P=H.parent;R=P.parent
sha=lambda b:hashlib.sha256(b).hexdigest()
def read(p,want=None):
 b=p.read_bytes()
 if want:assert sha(b)==want,p
 return b
def write(p,t,check):
 if check:assert p.read_text()==t,p
 else:p.write_text(t)
def var(n):
 a=b''
 while n>=128:a+=bytes([128|(n&127)]);n>>=7
 return a+bytes([n])
def msg(f,p):return var(f*8+2)+var(len(p))+p
def scalar(f,v):return var(f*8)+var(v)if v else b''
def arr(b):return '['+','.join(map(str,b))+']'
def main():
 p=argparse.ArgumentParser();p.add_argument('--check',action='store_true');p.add_argument('--protoc',default=shutil.which('protoc')or shutil.which('vtkprotoc-pv5.13'));o=p.parse_args();assert o.protoc
 refs={x:sha(read(R/x))for x in ['rpc/grpc/core/proto/rpc.proto','rpc/grpc/core/proto/messages.proto','rpc/grpc/core/src/convert/message.rs','rpc/service/src/service.rs','rpc/core/src/error.rs','crypto/addresses/src/lib.rs']}
 sdk=json.loads(read(P/'wallet/fixtures/sdk-v2.3.0-addresses.json','c21300a52d54b5297a347c090067fe9f03b3f066589ef217088329d9326cfdce'))
 addr=next(x['address']for x in sdk if x['prefix']=='kaspatest'and x['version']==0 and x['payloadHex']=='00'*32)
 mainaddr=next(x['address']for x in sdk if x['prefix']=='kaspa'and x['version']==0 and x['payloadHex']=='00'*32)
 wrong=next(x['address']for x in sdk if x['prefix']=='kaspadev'and x['version']==0 and x['payloadHex']=='00'*32)
 proto=R/'rpc/grpc/core/proto'
 def enc(kind,s):return subprocess.check_output([o.protoc,f'-I{proto}',f'--encode=protowire.{kind}','messages.proto'],input=s.encode())
 def dec(kind,b):return subprocess.check_output([o.protoc,f'-I{proto}',f'--decode=protowire.{kind}','messages.proto'],input=b).decode()
 genesis='Current block template unavailable: node is unsynchronized (configured genesis only; no authenticated current virtual state)'
 partial='Current block template unavailable: node is unsynchronized (partial evidence; no authenticated current virtual state)'
 valid=[]
 for name,id,pay,extra in [('valid_empty_extra',101,addr,''),('valid_utf8',2**64-1,addr,'Fixture © 雪'),('valid_empty_id',0,addr,''),('invalid_address',102,'invalid',''),('wrong_prefix_main',103,mainaddr,''),('wrong_prefix_dev',104,wrong,''),('missing_address',105,'','hello')]:
  fields=(msg(1,pay.encode())if pay else b'')+(msg(2,extra.encode())if extra else b'')
  envelope=scalar(101,id)+msg(1005,fields)
  text=f'id: {id}\ngetBlockTemplateRequest {{ payAddress: {json.dumps(pay)} extraData: {json.dumps(extra,ensure_ascii=False)} }}'
  assert enc('KaspadRequest',text)==envelope,(name,text)
  def answer(message):
   b=scalar(101,id)+msg(1006,msg(1000,msg(1,message.encode())))
   assert enc('KaspadResponse',f'id: {id}\ngetBlockTemplateResponse {{ error {{ message: {json.dumps(message)} }} }}')==b
   t=dec('KaspadResponse',b);assert 'block {' not in t and 'isSynced:' not in t and 'error {' in t
   return b.hex()
  status='ValidTestnet' if pay==addr else ('WrongPrefix' if pay in (mainaddr,wrong) else 'Invalid')
  error=None if pay==addr else ('The address has an invalid prefix '+pay.split(':')[0] if status=='WrongPrefix' else 'The address is invalid')
  valid.append(dict(name=name,id=id,address_status=status,extra_bytes=len(extra.encode()),payload=fields.hex(),request=envelope.hex(),genesis=answer(error or genesis),partial=answer(error or partial)))
 # Valid noncanonical order allowed by protobuf, exact response same.
 id=106;fields=msg(2,b'Z')+msg(1,addr.encode());envelope=msg(1005,fields)+scalar(101,id)
 assert 'getBlockTemplateRequest' in dec('KaspadRequest',envelope)
 def answer(message):return enc('KaspadResponse',f'id: {id}\ngetBlockTemplateResponse {{ error {{ message: {json.dumps(message)} }} }}').hex()
 valid.append(dict(name='reverse_fields',id=id,address_status='ValidTestnet',extra_bytes=1,payload=fields.hex(),request=envelope.hex(),genesis=answer(genesis),partial=answer(partial)))
 malformed={name:payload.hex()for name,payload in {'duplicate_pay':msg(1,addr.encode())+msg(1,addr.encode()),'duplicate_extra':msg(1,addr.encode())+msg(2,b'a')+msg(2,b'b'),
    'bad_utf8_pay':msg(1,b'\xff'),'bad_utf8_extra':msg(1,addr.encode())+msg(2,b'\xff'),'truncated':b'\x0a\x05\x01',
    'unknown_field':msg(1,addr.encode())+msg(3,b'x'),'wrong_wire':b'\x08\x01','nonminimal':b'\x0a\x81\x00a','oversized':msg(2,b'x'*4097)}.items()}
 # The actual unified service continues refusing SubmitBlock/SubmitTransaction
 # as unsupported transport, rather than accepting a job. Only read-only
 # GetBlockTemplate is intercepted; no submission is tested with a block.
 denied=scalar(101,200)+msg(1003,b'');assert enc('KaspadRequest','id: 200 submitBlockRequest {}')==denied
 result=dict(reference_sha256=refs,request_field=1005,response_field=1006,error_field=1000,request_payload_fields={'payAddress':1,'extraData':2},response_default_fields={'block':3,'isSynced':2},
   address_fixture_sha256=sha(read(P/'wallet/fixtures/sdk-v2.3.0-addresses.json')),genesis_message=genesis,partial_message=partial,cases=valid,malformed=malformed,
   malformed_envelope=(scalar(101,201)+msg(1005,bytes.fromhex(malformed['duplicate_pay']))).hex(),existing_unsupported_submit_empty=denied.hex(),no_block_or_synced_true=True)
 write(H/'fixture-manifest.json',json.dumps(result,indent=2)+'\n',o.check)
 s=['namespace kaspa.mining_rpc','test "vm exact pinned mining request fields, canonical bounded parser" {']
 for x in valid:
  s += [f'    let .Ok(q)=inspect_request({arr(bytes.fromhex(x["payload"]))}) else{{assert false;return}}',f'    assert q.address is .{x["address_status"]} && q.extra_bytes=={x["extra_bytes"]}']
 for k,v in malformed.items():
  if k=='oversized':s+=['    assert inspect_request(Vec.filled(4097,0u8)) is .Err(.Malformed)']
  else:s+=[f'    assert inspect_request({arr(bytes.fromhex(v))}) is .Err(.Malformed)']
 s+=['}','test "vm official protobuf error-only response bytes exact" {']
 for x in valid:
  g=x['genesis'];q=x['partial'];kind=x['address_status']
  if kind=='ValidTestnet':s += [f'    assert refusal_wire({x["id"]},unavailable(.GenesisOnly))=={arr(bytes.fromhex(g))}',f'    assert refusal_wire({x["id"]},unavailable(.PartialWaitingRoutes))=={arr(bytes.fromhex(q))}',f'    assert refusal_wire({x["id"]},unavailable(.PartialStagedReplies))=={arr(bytes.fromhex(q))}']
  else:
   ep='The address is invalid' if kind=='Invalid' else 'The address has an invalid prefix '+('kaspa'if x['name']=='wrong_prefix_main'else 'kaspadev')
   s+=[f'    assert refusal_wire({x["id"]},"{ep}")=={arr(bytes.fromhex(g))}']
 s+=['}'];write(H/'app/tests.blood','\n'.join(s)+'\n',o.check)
 print('Independent official protoc request/refusal exact cases',len(valid),'malformed parser cases',len(malformed),flush=True)
if __name__=='__main__':main()
