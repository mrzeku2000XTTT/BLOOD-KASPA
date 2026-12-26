#!/usr/bin/env python3
"""Read-only official protobuf query fixtures and bounded malformed controls."""
from pathlib import Path
import argparse,hashlib,json,shutil,subprocess
H=Path(__file__).resolve().parent;P=H.parent;R=P.parent
sha=lambda b:hashlib.sha256(b).hexdigest()
PINS={
"rpc/grpc/core/proto/rpc.proto":"0527905aee91dd1f65615e2ab1147794d8f1a73f38f0989fafe23618a75dec06",
"rpc/grpc/core/proto/messages.proto":"d94b75a4b67e7d087353869b94b79a48b503716a54be3edfc6707d344651a31e",
"rpc/grpc/core/src/convert/message.rs":"557290fffcf46ff9103bdf512855c7291d327acffaaa190d70804a33a6639a19",
"rpc/service/src/service.rs":"0b0a85b1f6dd61bcd916d9b4d0f825e0dc586b51c15fb9eb9f258c9a111ce079",
"rpc/core/src/error.rs":"4e4a221d24a66a2b15826932fa0f57d283bad742a3ea7ff4e293f9afa43c605b",
"rpc/service/src/converter/consensus.rs":"b73e3e4ced7073469aef74664a4818e57a48e5bee6e225117d64c3dbf978e810",
"crypto/hashes/src/lib.rs":"e4105fddf80926de1b985f1a2d1749a251ae001ed3f7041e02987e2f96773696"}
MEMPOOL_RECEIPT="bcd94316f8427c674f278ec89968c85cf5cd28f8bf01fda837016a0c32b5b78c"
UNAVAILABLE="Current mempool unavailable: no active authenticated current mempool"
INVALID="Invalid mempool transaction ID"
FILTER="transaction query must either not filter transactions or include orphans"
def var(n):
 a=b""
 while n>=128:a+=bytes([128|(n&127)]);n>>=7
 return a+bytes([n])
def msg(f,d):return var(f*8+2)+var(len(d))+d
def number(f,n):return var(f*8)+var(n)
def string(f,t):return msg(f,t.encode())
def arr(b):return "["+",".join(map(str,b))+"]"
def fixtures(protoc):
 for f,h in PINS.items():assert sha((R/f).read_bytes())==h,f
 r=(P/"mempool-validation/source-receipt.json").read_bytes();assert sha(r)==MEMPOOL_RECEIPT
 m=json.loads(r);archive=m["archive688"]["id"];later=m["archive1984"]["id"];current=m["actual_current"][0]["id"]
 assert len(archive)==len(later)==len(current)==64 and len(set([archive,later,current]))==3
 # Query ID fixtures contain only known public original archived/captured
 # hashes; never treat these as observed local current mempool membership.
 inputs=[
 ("entry_archived","Entry",archive,False,False,0),
 ("entry_uppercase","Entry",archive.upper(),True,False,301),
 ("entry_orphans","Entry",later,True,True,302),
 ("entry_current_capture","Entry",current,False,False,303),
 ("entry_unknown","Entry","00"*32,False,False,304),
 ("entry_impossible_filter","Entry",archive,False,True,305),
 ("entry_invalid_hex","Entry","g9"*32,False,False,306),
 ("entry_short_id","Entry","abcd",False,False,307),
 ("entry_missing_id","Entry",None,False,False,308),
 ("list_default","Entries",None,False,False,309),
 ("list_all","Entries",None,True,False,310),
 ("list_orphans","Entries",None,True,True,2**64-1),
 ("list_impossible_filter","Entries",None,False,True,311),
 ]
 cases=[];tests=["namespace kaspa.wallet_index_rpc",'test "vm official mempool flags and exact transaction id query conversion" {']
 responses=['test "vm exact official mempool error-only envelope byte fixtures" {']
 def protoc_wire(kind,t):return subprocess.check_output([protoc,f"-I{R}/rpc/grpc/core/proto",f"--encode=protowire.Kaspad{kind}","messages.proto"],input=t.encode())
 for i,(name,method,ident,orphan,filter,id) in enumerate(inputs):
  request_name="getMempool"+method
  field=1014 if method=="Entry" else 1043
  first=2 if method=="Entry" else 1
  typetxt=[]
  raw=b""
  if ident is not None:raw+=string(1,ident);typetxt.append('txId:"'+ident+'"')
  if orphan:raw+=number(first,1);typetxt.append("includeOrphanPool:true")
  if filter:raw+=number(first+1,1);typetxt.append("filterTransactionPool:true")
  req=(number(101,id) if id else b"")+msg(field,raw)
  error=INVALID if method=="Entry" and (ident is None or len(ident)!=64 or any(c.lower() not in "0123456789abcdef" for c in ident)) else FILTER if filter and not orphan else UNAVAILABLE
  text=(f'id:{id} 'if id else "")+request_name+"Request { "+" ".join(typetxt)+" }"
  assert protoc_wire("Request",text)==req,name
  reply=(number(101,id)if id else b"")+msg(field+1,msg(1000,string(1,error)))
  replytxt=(f'id:{id} 'if id else "")+request_name+'Response { error { message:"'+error+'" } }'
  assert protoc_wire("Response",replytxt)==reply,name
  cases.append(dict(name=name,route=request_name,id=id,method=method,payload=raw.hex(),request=req.hex(),response=reply.hex(),error=error,
                    selected=None if error!=UNAVAILABLE else "OrphansOnly" if filter else "All" if orphan else "TransactionsOnly",
                    txid=ident.lower()if ident and error==UNAVAILABLE else None,include_orphan_pool=orphan,filter_transaction_pool=filter))
  op=f"inspect_mempool(.{method},{arr(raw)})"
  if error==UNAVAILABLE:
   tests+=[f" let .Ok(z{i})={op} else{{assert false;return}}",f" assert z{i}.method==MempoolMethod.{method}&&z{i}.selection==MempoolSelection.{cases[-1]['selected']}"]
   if ident:tests+=[f" assert z{i}.transaction_id==.Some({arr(bytes.fromhex(ident))})"]
   else:tests+=[f" assert z{i}.transaction_id.is_none()"]
  else:tests.append(f" assert {op} is .Err(.{'InvalidConversion' if error==INVALID else 'InconsistentMempool'})")
  responses.append(f' assert mempool_error_wire({id},.{method},"{error}")=={arr(reply)}')
  responses.append(f' assert mempool_error({op})==.Some("{error}")')
 tests+=[' assert mempool_method(1014)==.Some(.Entry)&&mempool_method(1043)==.Some(.Entries)',
         ' assert mempool_method(1015).is_none()&&mempool_method(1044).is_none()&&mempool_method(1084).is_none()','}']
 responses+=['}']
 malformed=[
 ("wrong_type", "Entry",number(1,1)),
 ("duplicate_id","Entry",string(1,archive)*2),
 ("duplicate_bool","Entries",number(1,1)+number(1,0)),
 ("unknown_field","Entries",number(3,1)),
 ("truncated_id","Entry",bytes([10,64,48])),
 ("bad_utf8","Entry",msg(1,b"\xff")),
 ("noncanonical_varint","Entries",bytes([8,129,0])),
 ("bad_bool","Entries",number(1,2)),
 ("bad_wire","Entries",bytes([13,0,0,0,0])),
 ("invalid_zero_field","Entries",bytes([0,0])),
 ("oversize","Entry",bytes(4097)),
 ]
 declines=['test "vm bounded malformed mempool controls fail closed" {']
 for name,method,payload in malformed:
  if len(payload)>4096:lit="Vec.filled(4097,0u8)"
  else:lit=arr(payload)
  declines.append(f" assert inspect_mempool(.{method},{lit}) is .Err(.Malformed)")
 declines+=[' assert mempool_error(.Err(.Malformed)).is_none()','}']
 # Malformed example goes last in a second stream (gRPC invalid argument).
 bad=number(101,312)+msg(1043,number(3,1))
 return dict(scope="Unsynchronized actual local native node: error-only; no archive pool substitution",
             reference_sha256=PINS,previous_fixture_sha256=MEMPOOL_RECEIPT,archive_id=archive,later_id=later,captured_id=current,
             cases=cases,malformed_payload_cases=[dict(name=p,method=m,payload=x.hex())for p,m,x in malformed],malformed_envelope=bad.hex()),"\n".join(tests+responses+declines)+"\n"
def main():
 p=argparse.ArgumentParser();p.add_argument("--protoc",default=shutil.which("protoc")or shutil.which("vtkprotoc-pv5.13"));p.add_argument("--write",action="store_true");a=p.parse_args();assert a.protoc
 d,b=fixtures(a.protoc)
 for name,s in {"fixture-manifest.json":json.dumps(d,indent=2)+"\n","app/mempool_tests.blood":b}.items():
  path=H/name
  if a.write:path.write_text(s)
  else:assert path.read_text()==s,name
  print(name,sha(s.encode()),flush=True)
 print("Exact official protoc request/response pairs",len(d["cases"]),"malformed",len(d["malformed_payload_cases"]),flush=True)
if __name__=="__main__":main()
