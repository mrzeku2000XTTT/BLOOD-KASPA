#!/usr/bin/env python3
from pathlib import Path
import argparse,hashlib,shutil,sys
H=Path(__file__).resolve().parent;P=H.parent;OLD=P/'archive-dynamic-joint-rpc';sys.dont_write_bytecode=True
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def exact(p,h):assert sha(p)==h,(p,sha(p));return p
def rep(s,a,b):assert s.count(a)==1,(a,s.count(a));return s.replace(a,b)
def ledger(root):return ''.join(f'{sha(p)}  {p.relative_to(root)}\n'for p in sorted(root.rglob('*'))if p.is_file())
def overlay(root,record=False):
 exact(OLD/'STAGED-SHA256.txt','4fc656d38d17ae883c0d62e26e14b850ca3a06c82f44be5f006c64bb4162f01f')
 assert ledger(root)==(OLD/'STAGED-SHA256.txt').read_text()
 d=root/'dynamic-receiver';shutil.copyfile(H/'body.blood',d/'joint_rpc_body.blood');shutil.copyfile(H/'synthetic_tests.blood',d/'joint_rpc_body_synthetic_tests.blood')
 f=d/'joint_rpc_query.blood';s=rep(f.read_text(),' if op.large{return .Ok(qfailure(r,"archive header projection only; transaction RPC unavailable"))}\n','');s=rep(s,' let block:Vec<u8>=[];qbytes(mut block,1,header);let body:Vec<u8>=[];qbytes(mut body,3,block);.Ok(qwrap(r,body))',''' let block:Vec<u8>=[];qbytes(mut block,1,header)
 if op.large{
  let txs=match qbody_block(b,b.body_wire){
   .Ok(items)=>items.clone(),
   .Err(.Missing)=>{return .Ok(qfailure(r,"full body unavailable in bounded archive"))},
   .Err(.Unsupported)=>{return .Ok(qfailure(r,"archival body version or covenant projection unsupported"))},
   .Err(.Identity)=>{return .Err(.Identity)},
   .Err(.Bounds)=>{return .Err(.Bounds)}
  }
  for tx in txs{if block.len()+tx.len()+10>QUERY_LIMIT{return .Err(.Bounds)};qbytes(mut block,2,tx)}
 }
 let body:Vec<u8>=[];qbytes(mut body,3,block);.Ok(qwrap(r,body))''');s=rep(s,' // A deliberately header-only RpcBlock projection; no invented verbose\n // current difficulty, children, status, transactions or timing claims.',' // Exact original header and optional fully available body. Never\n // fabricate verbose/current difficulty, children, status or timing.')
 f.write_text(s)
 f=d/'joint_rpc_service.blood';s=rep(f.read_text(),'let .Some(_v)=qview(p,route,prefix,z,rev) else{return 2}','''let .Some(v)=qview(p,route,prefix,z,rev) else{return 2}
 if !qbody_control(v,z.marker.row){return 2};mark("DYNAMIC ARCHIVE RPC BODY GATE missingBody=refused corruptBody=refused wrongBody=refused originalBody=verified currentAdmission=false\\n")?''')
 s=rep(s,'let count=if rev==1{8u64}else{4u64}','let count=if rev==1{29u64}else{4u64}')
 f.write_text(s)
 t=ledger(root);out=H/'STAGED-SHA256.txt'
 if record:out.write_text(t)
 else:assert out.read_text()==t
 print('Exact original scope6 archive protobuf BODY RPC staged',len(t.splitlines()),flush=True)
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--stage',type=Path,required=True);a.add_argument('--base',type=Path,required=True);a.add_argument('--record',action='store_true');o=a.parse_args();shutil.copytree(o.base,o.stage);overlay(o.stage,o.record)
