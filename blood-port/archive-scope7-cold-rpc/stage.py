#!/usr/bin/env python3
"""Cold recorded source + existing scope7 query projection. Separate
read-only stage removes active writer and outbound acquisition entry."""
from pathlib import Path
import argparse,hashlib,runpy,shutil,sys
D=Path(__file__).resolve().parent;P=D.parent;C=P/'archive-scope7-cold-inverse';Q=P/'archive-sparse-mixed-rpc'
sys.dont_write_bytecode=True
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def rep(s,a,b):assert s.count(a)==1,(a,s.count(a));return s.replace(a,b)
def ledger(root):return ''.join(f'{sha(p)}  {p.relative_to(root)}\n'for p in sorted(root.rglob('*'))if p.is_file())
def verify(root,f,pin):
 assert sha(f)==pin and ledger(root)==f.read_text(),(f,sha(f))
def stage(cold,rpc,root,record=False):
 verify(cold,C/'COLD-STAGED-SHA256.txt','a3e4f6fb9cd6f914e95a9ad01dd760625a133762695b618ac1c2301da1c01325')
 verify(rpc,Q/'STAGED-SHA256.txt','a4e0a1e39091f212ac774fdc86e99ecd10a4f6c9cd1c4fa2deab7f242d00a893')
 shutil.copytree(cold,root);r=root/'dynamic-receiver'
 # Reuse the exact existing retained acceptance/lane receipts, including
 # immutable rooted History. No additional consensus/transaction math.
 for n,old in [('integrated/replay.blood','d28ad439888c1067df6d059f92dc1e9ec18d223a74f82bc0128f594b030393be'),('bridge/bridge.blood','6bf674267b489b89d162e030cca6b10920fb040c7df8d6174ba966ee2f89b9aa')]:
  assert sha(root/n)==old;shutil.copyfile(rpc/n,root/n)
 for n in ('query','body','range','acceptance','stats','service'):
  f='joint_rpc_'+n+'.blood';shutil.copyfile(rpc/'dynamic-receiver'/f,r/f)
 # Read-only entry: no candidate publication or joint successor writes.
 (r/'inverse.blood').unlink()
 f=r/'joint_storage_map.blood';s=f.read_text();a=s.index('priv fn joint_stage(');b=s.index('pub fn joint_archive_view(');f.write_text(s[:a]+s[b:])
 f=r/'joint_storage_disk.blood';s=f.read_text();a=s.index('priv fn immutable(');b=s.index('priv fn load(');f.write_text(s[:a]+s[b:])
 f=r/'disk.blood';s=f.read_text();a=s.index('priv fn c_stable(');b=s.index('priv fn c_pointer(');s=s[:a]+s[b:];s=s[:s.index('priv fn c_plan(')];f.write_text(s)
 f=r/'package.blood';s=f.read_text()
 s=rep(s,'caps:[.Fs,.Process,.Stdio,.Env],deps:[','caps:[.Clock,.Fs,.Net,.Process,.Random,.Scheduler,.Stdio,.Env],deps:[Dep{name:"grpc",caps:[.Clock,.Fs,.Net,.Process,.Random,.Scheduler]},Dep{name:"http",caps:[.Clock,.Fs,.Net,.Process,.Random,.Scheduler]},')
 f.write_text(s)
 # No outbound transport reintroduced. Add only local listener and narrow
 # stats/view proof rebind around frozen cold read-only entry.
 shutil.copyfile(D/'cold_audit.blood',r/'cold_audit.blood')
 f=r/'cold_entry.blood';s=f.read_text()
 s=rep(s,'needs {std.sys.Fs,std.sys.Stdio,std.sys.Process}','needs {std.sys.Fs,std.sys.Stdio,std.sys.Process,std.sys.Net,std.sys.Poll,std.sys.Clock}')
 a=s.index(' if action=="status"');b=s.index('\n}\npriv struct ColdArgs',a)
 s=s[:a]+''' if action!="rpc"||(rev!=1&&rev!=2){mark("COLD RPC REFUSED revision or action\\n")?;return 2}
 let audit=ColdQueryAudit{local:local_path.clone(),old:oldpath.clone(),fresh:freshpath.clone(),supplement:supplement.clone(),old_pin:cp(oldpin),fresh_pin:cp(freshpin),events:fresh.events}
 if !cold_audit_ok(audit,z){mark("COLD RPC REFUSED source changed\\n")?;return 2}
 if joint_emit(jointpath,j,states[rev],rev,"COLD MIXED STATE")?!=0{return 2}
 qserve(p,j,jointpath,states[rev],rev,audit)?
'''+s[b:]
 s=rep(s,'--archive-skip-pow-isolated-copy','--archive-skip-pow-read-only-copy')
 s=rep(s,'(action!="status"&&action!="stage-inverse"&&action!="inverse")','action!="rpc"')
 s=rep(s,'needs {std.sys.Env,std.sys.Fs,std.sys.Stdio,std.sys.Process}','needs {std.sys.Env,std.sys.Fs,std.sys.Stdio,std.sys.Process,std.sys.Net,std.sys.Poll,std.sys.Clock}')
 f.write_text(s)
 f=r/'joint_rpc_query.blood';f.write_text(rep(f.read_text(),'priv mixed:MixedArchiveReport}','priv mixed:MixedArchiveReport,priv audit:ColdQueryAudit}'))
 f=r/'joint_rpc_service.blood';s=f.read_text()
 s=rep(s,'priv pop:PopTable,priv lanes:LaneTable,','')
 s=rep(s,'let result=if r.field==1114{pop_chain(h.view,r,h.pop)}else if r.field==1124{pop_by_accepting(h.view,r,h.pop)}else if r.field==1118{lane_rpc(h.view,r,h.lanes)}else{qdispatch(h.view,r)}','let result=qdispatch(h.view,r)')
 s=s.replace('rev:u64)->Option<QView>','rev:u64,audit:ColdQueryAudit)->Option<QView>').replace('rev:u64)->u8 needs','rev:u64,audit:ColdQueryAudit)->u8 needs')
 s=rep(s,'if !mix.full_original_context','if !cold_audit_ok(audit,mix)||!mix.full_original_context')
 s=rep(s,'mixed:move mix})','mixed:move mix,audit:audit.clone()})')
 s=s.replace('qview(p,route,prefix,z,rev)','qview(p,route,prefix,z,rev,audit)')
 s=s.replace('/blood.archive.v1.MixedChainArchive/','/blood.archive.v1.ColdMixedArchive/')
 a=s.index(' let .Some(pop)=pop_table');b=s.index(' let m=z.state.physical.marker;',a);s=s[:a]+s[b:]
 s=rep(s,'if rev!=1{return 2};let count=14u64','if rev!=1&&rev!=2{return 2};let count=6u64')
 s=rep(s,'pop:pop.clone(),lanes:lanes.clone(),','')
 s=s.replace('MIXED JOINT RPC READY','COLD MIXED RPC READY').replace('MIXED JOINT RPC CONNECTION','COLD MIXED RPC CONNECTION').replace('MIXED JOINT RPC CLOSED','COLD MIXED RPC CLOSED')
 f.write_text(s)
 f=r/'joint_rpc_stats.blood';s=f.read_text().replace('Custom450 skip-PoW mixed source archive;','Custom450 skip-PoW cold mixed source archive;')
 s=rep(s,'qbytes(mut x,46,st.marker.source)','qbytes(mut x,46,st.marker.source);qbytes(mut x,47,v.audit.fresh_pin);qnum(mut x,48,v.audit.events);qnum(mut x,49,1);qnum(mut x,50,1);qnum(mut x,51,1)')
 s=rep(s,'KBMSTAT1','KBCSTAT1')
 f.write_text(s)
 for f in r.glob('*.blood'):
  s=f.read_text();assert 'write_durable(' not in s and 'joint_commit(' not in s and 'grpc.Channel' not in s,(f.name,'writer/acquisition method')
 t=ledger(root);out=D/'STAGED-SHA256.txt'
 if record:out.write_text(t)
 else:assert out.read_text()==t
 print(len(t.splitlines()),'exact cold read-only scope7 source files',flush=True)
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--cold-base',type=Path,required=True);a.add_argument('--rpc-base',type=Path,required=True);a.add_argument('--stage',type=Path,required=True);a.add_argument('--record',action='store_true');o=a.parse_args();stage(o.cold_base,o.rpc_base,o.stage,o.record)
