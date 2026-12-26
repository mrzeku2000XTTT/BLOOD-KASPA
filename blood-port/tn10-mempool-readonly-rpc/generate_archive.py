#!/usr/bin/env python3
"""Exact public original archival fixture projection, no current RPC."""
from pathlib import Path
import argparse,gzip,hashlib,json,re,shutil,subprocess
H=Path(__file__).resolve().parent;P=H.parent;R=P.parent
sha=lambda b:hashlib.sha256(b).hexdigest()
SOURCE="b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970"
PRIOR="fb287a23c881ee032f3555dad0891ae82562e836c3d09e1f835a02177d38da68"
RECEIPT="bcd94316f8427c674f278ec89968c85cf5cd28f8bf01fda837016a0c32b5b78c"
RPC="c22d32154fe42f6f52af6963ad1e7424ee0450831952d6c6a3f673e9c20c4806"
PROTO="0527905aee91dd1f65615e2ab1147794d8f1a73f38f0989fafe23618a75dec06"
def pin(path,p):
 d=path.read_bytes();assert sha(d)==p,path;return d
def arr(b):return "["+",".join(map(str,b))+"]"
def encode_tx_text(t):
 assert t["version"]==0 and all(o["covenant"]is None for o in t["outputs"])
 out=[f'version:{t["version"]}',f'lockTime:{t["lockTime"]}',f'subnetworkId:"{t["subnetworkId"]}"',
      f'gas:{t["gas"]}',f'payload:"{t["payload"]}"',f'storage_mass:{t["storageMass"]}']
 for i in t["inputs"]:
  o=i["previousOutpoint"]
  out+=['inputs { previousOutpoint { transactionId:"'+o["transactionId"]+f'" index:{o["index"]}'+' } '+f'signatureScript:"{i["signatureScript"]}" sequence:{i["sequence"]} sigOpCount:{i["sigOpCount"]} computeBudget:{i["computeBudget"]}'+' }']
 for o in t["outputs"]:
  s=bytes.fromhex(o["scriptPublicKey"]);v=int.from_bytes(s[:2],"little")
  out+=['outputs { '+f'amount:{o["value"]} scriptPublicKey {{ version:{v} scriptPublicKey:"{s[2:].hex()}"'+' } }']
 return " ".join(out)
def generate(protoc):
 archive=R/"testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz"
 pin(archive,SOURCE);pin(R/"rpc/grpc/core/proto/rpc.proto",PROTO);pin(P/"rpc-transaction-admission/rpc.blood",RPC)
 old=pin(P/"mempool-validation/native-full-tests.blood.native",PRIOR).decode()
 receipt=json.loads(pin(P/"mempool-validation/source-receipt.json",RECEIPT))
 with gzip.open(archive,"rt") as f:
  config=json.loads(next(f));blocks=[json.loads(next(f))for _ in range(1985)]
 assert config["skip_proof_of_work"]
 raws=[]
 for title in ("native genuine archive mempool readiness policy duplicate and invalid conflict","native genuine later archive candidate earlier root orphan then exact later rooted recheck"):
  code=old.split(f'test "{title}" {{',1)[1]
  raw=re.search(r'let \.Ok\(c\)=prepare\(hex_bytes\("([0-9a-f]+)"\)\)',code)
  assert raw;raws.append(raw.group(1))
 records=[]
 for label,row,i,orphan in (("ready688",688,0,False),("counterfactual_orphan1984_at688",1984,1,True),("rooted_ready1984",1984,1,False)):
  t=blocks[row]["transactions"][1];q=receipt[f"archive{row}"];fee=0 if orphan else q["fee"]
  msgtext=f'fee:{fee} isOrphan:{str(orphan).lower()} transaction {{ {encode_tx_text(t)} }}'
  wire=subprocess.check_output([protoc,"--experimental_allow_proto3_optional",f"-I{R}/rpc/grpc/core/proto","--encode=protowire.RpcMempoolEntry","rpc.proto"],input=msgtext.encode())
  records.append(dict(name=label,source_row=row,ordinal=1,id=q["id"],full_hash=q["full_hash"],raw_sha256=sha(bytes.fromhex(raws[i])),
       actual_root_row=688 if orphan or i==0 else 1984,fee=None if orphan else fee,is_orphan=orphan,wire_hex=wire.hex(),wire_sha256=sha(wire),
       wire_shape="structural RpcMempoolEntry only, no verbose data, no current success response"))
 ctx='''// Test-only factory reusing exact prior verified original fixture data.
namespace kaspa.mempool_validation
pub fn mempool_query_fixture()->Option<(Pool,Pool)>{
 let .Ok(b)=kaspa.historical_indexed.bind_source(.Custom450,ab688(),seed688()) else{return .None}
 let .Ok(s)=kaspa.utxo_availability.from_archive(b) else{return .None}
 let .Ok(c)=prepare(hex_bytes("'''+raws[0]+'''")) else{return .None}
 let .Ok(o)=prepare(hex_bytes("'''+raws[1]+'''")) else{return .None}
 let .Ok(empty)=new_fixture_pool(b,s,permissive_policy()) else{return .None}
 let opts=Options{allow_orphan:true,rbf:.Forbidden}
 let .Ok(r)=submit_fixture(empty,b,s,c,opts) else{return .None}
 let .Ok(t)=submit_fixture(next_pool(r),b,s,o,opts) else{return .None}
 let p=next_pool(t)
 let .Ok(later)=kaspa.historical_indexed.bind_source(.Custom450,ab1984(),seed1984()) else{return .None}
 let .Ok(state)=kaspa.utxo_availability.from_archive(later) else{return .None}
 let .Ok(next)=new_fixture_pool(later,state,permissive_policy()) else{return .None}
 let .Ok(promote)=retry_orphan(p,next,later,state,candidate_id(o),opts) else{return .None}
 .Some((p,next_pool(promote)))
}
'''
 a=records[0];o=records[1];b=records[2];root1=bytes.fromhex(receipt["orphan_earlier_root"]);root2=bytes.fromhex(receipt["later_root"])
 test='''namespace kaspa.rpc_transaction_admission
test "native exact structural RpcMempoolEntry standalone archived ready orphan and recheck"{
 let .Some((p,later))=kaspa.mempool_validation.mempool_query_fixture() else{assert false;return}
 let a:[u8;32]='''+arr(bytes.fromhex(a["id"]))+'''
 let o:[u8;32]='''+arr(bytes.fromhex(o["id"]))+'''
 let r1:Vec<u8>='''+arr(root1)+'''
 let r2:Vec<u8>='''+arr(root2)+'''
 let .Ok(all)=kaspa.mempool_validation.review_fixture_pool(p,r1,kaspa.mempool_validation.FixtureFlags{include_orphan_pool:true,filter_transaction_pool:false},.None) else{assert false;return}
 assert all.row==688&&all.root==r1&&all.historical_only&&!all.current_membership&&all.entries.len()==2
 let .Ok(ready)=kaspa.mempool_validation.review_fixture_pool(p,r1,kaspa.mempool_validation.FixtureFlags{include_orphan_pool:false,filter_transaction_pool:false},.None) else{assert false;return}
 let .Ok(orphans)=kaspa.mempool_validation.review_fixture_pool(p,r1,kaspa.mempool_validation.FixtureFlags{include_orphan_pool:true,filter_transaction_pool:true},.None) else{assert false;return}
 assert ready.entries.len()==1&&orphans.entries.len()==1
 let re=ready.entries[0];let oe=orphans.entries[0]
 assert kaspa.mempool_validation.fixture_entry_id(re)==a&&kaspa.mempool_validation.fixture_entry_fee(re)==.Some(1)&&!kaspa.mempool_validation.fixture_entry_orphan(re)
 assert kaspa.mempool_validation.fixture_entry_id(oe)==o&&kaspa.mempool_validation.fixture_entry_fee(oe).is_none()&&kaspa.mempool_validation.fixture_entry_orphan(oe)
 assert kaspa.mempool_validation.fixture_entry_missing(oe).len()==1
 assert fixture_mempool_entry_wire(re)==.Ok('''+arr(bytes.fromhex(a["wire_hex"]))+''')
 assert fixture_mempool_entry_wire(oe)==.Ok('''+arr(bytes.fromhex(o["wire_hex"]))+''')
 assert kaspa.mempool_validation.review_fixture_pool(p,r2,kaspa.mempool_validation.FixtureFlags{include_orphan_pool:true,filter_transaction_pool:false},.None) is .Err(.WrongRoot)
 assert kaspa.mempool_validation.review_fixture_pool(p,r1,kaspa.mempool_validation.FixtureFlags{include_orphan_pool:false,filter_transaction_pool:true},.None) is .Err(.ExcludedBoth)
 let .Ok(q)=kaspa.mempool_validation.review_fixture_pool(p,r1,kaspa.mempool_validation.FixtureFlags{include_orphan_pool:false,filter_transaction_pool:false},.Some(o)) else{assert false;return}
 let .Ok(none)=kaspa.mempool_validation.review_fixture_pool(p,r1,kaspa.mempool_validation.FixtureFlags{include_orphan_pool:true,filter_transaction_pool:false},.Some([0u8;32])) else{assert false;return}
 assert q.entries.len()==0&&none.entries.len()==0
 let .Ok(after)=kaspa.mempool_validation.review_fixture_pool(later,r2,kaspa.mempool_validation.FixtureFlags{include_orphan_pool:false,filter_transaction_pool:false},.Some(o)) else{assert false;return}
 assert after.row==1984&&after.historical_only&&!after.current_membership&&after.entries.len()==1
 let le=after.entries[0]
 assert kaspa.mempool_validation.fixture_entry_id(le)==o&&kaspa.mempool_validation.fixture_entry_fee(le)==.Some(1)&&!kaspa.mempool_validation.fixture_entry_orphan(le)
 assert fixture_mempool_entry_wire(le)==.Ok('''+arr(bytes.fromhex(b["wire_hex"]))+''')
 assert kaspa.mempool_validation.ready_count(p)==1&&kaspa.mempool_validation.orphan_count(p)==1&&kaspa.mempool_validation.orphan_count(later)==0
}
'''
 return {"source_archive_sha256":SOURCE,"prior_fixture_source_sha256":PRIOR,"prior_receipt_sha256":RECEIPT,"rpc_codec_sha256":RPC,"official_proto_sha256":PROTO,"entries":records,
   "scope":"Public archive rooted fixture-only structural RPC entry; never current mempool observation or current success envelope"},ctx,test
def main():
 p=argparse.ArgumentParser();p.add_argument("--protoc",default=shutil.which("protoc")or shutil.which("vtkprotoc-pv5.13"));p.add_argument("--write",action="store_true");a=p.parse_args();assert a.protoc
 d,ctx,test=generate(a.protoc)
 for name,s in {"archive-fixture-manifest.json":json.dumps(d,indent=2)+"\n","archive-fixture/pool_test_factory.blood":ctx,"archive-fixture/projection_tests.blood":test}.items():
  path=H/name
  if a.write:path.write_text(s)
  else:assert path.read_text()==s,name
  print(name,sha(s.encode()),flush=True)
if __name__=="__main__":main()
