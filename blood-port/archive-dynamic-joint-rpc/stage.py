#!/usr/bin/env python3
from pathlib import Path
import argparse,hashlib,shutil,runpy,sys
H=Path(__file__).resolve().parent;P=H.parent;OLD=P/'archive-dynamic-joint-replay';sys.dont_write_bytecode=True
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def exact(p,h):assert sha(p)==h,(p,sha(p));return p
def rep(s,a,b):assert s.count(a)==1,(a,s.count(a));return s.replace(a,b)
def ledger(root):return ''.join(f'{sha(p)}  {p.relative_to(root)}\n'for p in sorted(root.rglob('*'))if p.is_file())
def overlay(root,record=False):
 exact(OLD/'STAGED-SHA256.txt','6db44ff6dfa0ded683ab3bea4f36432dc69c931f0c9d31f19ac786a0e881ca96');assert ledger(root)==(OLD/'STAGED-SHA256.txt').read_text()
 d=root/'dynamic-receiver'
 for n in ('query.blood','service.blood'):shutil.copyfile(H/n,d/('joint_rpc_'+n))
 f=d/'joint_route.blood';s=f.read_text();s=rep(s,'action:str,prefix:str)->u8 needs {std.sys.Fs,std.sys.Stdio}','action:str,prefix:str)->u8 needs {std.sys.Fs,std.sys.Stdio,std.sys.Net,std.sys.Poll,std.sys.Clock,std.sys.Process}')
 s=rep(s,'if action=="reverse"{','if action=="reverse"||action=="reverse-query"{');s=rep(s,'if states.len()==3{return joint_emit(prefix,route,states[2],2,"DYNAMIC JOINT STATE")?}','if states.len()==3{if joint_emit(prefix,route,states[2],2,"DYNAMIC JOINT STATE")?!=0{return 1};return if action=="reverse-query"{qserve(p,route,prefix,states[2],2)?}else{0}}')
 s=rep(s,'return joint_emit(prefix,route,z,2,"DYNAMIC JOINT STATE")?','if joint_emit(prefix,route,z,2,"DYNAMIC JOINT STATE")?!=0{return 1};return if action=="reverse-query"{qserve(p,route,prefix,z,2)?}else{0}')
 s=rep(s,'if action!="run"&&!pause','if action!="run"&&action!="run-query"&&!pause')
 s=rep(s,'joint_emit(prefix,route,states[1],1,"DYNAMIC JOINT STATE")?','if joint_emit(prefix,route,states[1],1,"DYNAMIC JOINT STATE")?!=0{return 1};if action=="run-query"{qserve(p,route,prefix,states[1],1)?}else{0}');f.write_text(s)
 f=d/'post_receive.blood';s=rep(f.read_text(),'->u8 needs {std.sys.Fs,std.sys.Stdio}','->u8 needs {std.sys.Fs,std.sys.Stdio,std.sys.Net,std.sys.Poll,std.sys.Clock,std.sys.Process}');f.write_text(s)
 f=d/'entry.blood';s=rep(f.read_text(),'action!="run"&&action!="status"','action!="run"&&action!="run-query"&&action!="reverse-query"&&action!="status"');f.write_text(s)
 f=root/'smt-live-client/peer_service.blood';f.write_text(rep(f.read_text(),'ONDEMAND_CONNECTIONS:u64=8','ONDEMAND_CONNECTIONS:u64=2'))
 t=ledger(root);out=H/'STAGED-SHA256.txt'
 if record:out.write_text(t)
 else:assert out.read_text()==t
 print('Exact original scope6 archive protobuf RPC staged',len(t.splitlines()),flush=True)
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--stage',type=Path,required=True);a.add_argument('--base',type=Path,required=True);a.add_argument('--record',action='store_true');o=a.parse_args();shutil.copytree(o.base,o.stage);overlay(o.stage,o.record)
