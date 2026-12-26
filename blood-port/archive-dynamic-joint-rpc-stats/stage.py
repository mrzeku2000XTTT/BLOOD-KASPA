#!/usr/bin/env python3
from pathlib import Path
import argparse,hashlib,shutil
H=Path(__file__).resolve().parent;P=H.parent;OLD=P/'archive-dynamic-joint-rpc-acceptance'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def exact(p,h):assert sha(p)==h,(p,sha(p));return p
def rep(s,a,b):assert s.count(a)==1,(a,s.count(a));return s.replace(a,b)
def ledger(root):return ''.join(f'{sha(p)}  {p.relative_to(root)}\n'for p in sorted(root.rglob('*'))if p.is_file())
def overlay(root,record=False):
 exact(OLD/'STAGED-SHA256.txt','617a4719faa6b9673dec42129d7844cbfd90f3b6a26953b5b5366c9ff35c9b31');assert ledger(root)==(OLD/'STAGED-SHA256.txt').read_text()
 d=root/'dynamic-receiver';shutil.copyfile(H/'stats.blood',d/'joint_rpc_stats.blood')
 f=d/'joint_rpc_query.blood';s=rep(f.read_text(),'priv fn qdispatch(v:QView,r:QReq)->Result<Vec<u8>,QError>{','''priv fn qdispatch(v:QView,r:QReq)->Result<Vec<u8>,QError>{
 if r.field==0{return qarchive_stats(v,r)}
 if r.field==1012||r.field==1054||r.field==1033||r.field==1035{return qofficial_stats(v,r)}''');f.write_text(s)
 f=d/'joint_rpc_service.blood';s=rep(f.read_text(),'priv method:str,priv started:bool=false','priv method:str,priv stats_method:str,priv stats:bool=false,priv started:bool=false')
 s=rep(s,'if h.started||!call.path_eq(h.method){fail grpc.Status.unimplemented("generation-pinned skip-PoW historical archive route only; no current RPC")}','''if h.started{fail grpc.Status.unimplemented("generation-pinned skip-PoW historical archive route only; no current RPC")}
  if call.path_eq(h.stats_method){h.stats=true}else if !call.path_eq(h.method){fail grpc.Status.unimplemented("generation-pinned skip-PoW historical archive route only; no current RPC")}''')
 s=rep(s,'let .Some(r)=qparse(payload) else','let .Some(r)=if h.stats{qstats_parse(payload)}else{qparse(payload)} else')
 s=rep(s,'let m=z.state.physical.marker;let method=','let stats_method="/blood.archive.v1.ChainArchive/ReadStats_${hex(z.generation)}"\n let m=z.state.physical.marker;let method=')
 s=rep(s,'let count=if rev==1{7u64}else{5u64}','let count=if rev==1{8u64}else{6u64}')
 s=rep(s,'QHandler{view:move v,method:method.clone()}','QHandler{view:move v,method:method.clone(),stats_method:stats_method.clone()}')
 f.write_text(s);t=ledger(root);out=H/'STAGED-SHA256.txt'
 if record:out.write_text(t)
 else:assert out.read_text()==t
 print('Exact original archived statistics RPC stage',len(t.splitlines()),flush=True)
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--stage',type=Path,required=True);a.add_argument('--base',type=Path,required=True);a.add_argument('--record',action='store_true');o=a.parse_args();shutil.copytree(o.base,o.stage);overlay(o.stage,o.record)
