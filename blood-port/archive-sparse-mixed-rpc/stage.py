#!/usr/bin/env python3
"""Scope7 read-only RPC overlay. Reuses native original accepted/lane
receipts, never converts mixed provenance into an all-live ArchiveProof."""
from pathlib import Path
import argparse,hashlib,runpy,shutil,sys
D=Path(__file__).resolve().parent;P=D.parent;M=P/'archive-sparse-mixed-admission';R=P/'archive-dynamic-joint-rpc-lane-proof';A=P/'archive-dynamic-joint-rpc-acceptance'
sys.dont_write_bytecode=True
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def exact(p,h):
 assert sha(p)==h,(p,sha(p));return p
def rep(s,a,b):
 assert s.count(a)==1,(a,s.count(a));return s.replace(a,b)
def ledger(root):return ''.join(f'{sha(p)}  {p.relative_to(root)}\n' for p in sorted(root.rglob('*'))if p.is_file())
def check(root,expected,pin):
 exact(expected,pin);assert ledger(root)==expected.read_text()
def stage(mixed,rpc,root,record=False):
 check(mixed,M/'STAGED-SHA256.txt','8e335997dfc02adc801f810ba4629c232ac1e3284fc82200c3ea57228ab6dafd')
 check(rpc,R/'STAGED-SHA256.txt','ff42cc9ab8e91d671af2f91bbb2e8e7595361ee15bc06d6654504e82639deba9')
 shutil.copytree(mixed,root);r=root/'dynamic-receiver'
 runpy.run_path(str(A/'stage.py'),run_name='prior_acceptance_overlay')['retain_acceptance'](root)
 runpy.run_path(str(R/'stage.py'),run_name='prior_lane_overlay')['retain_lane_receipts'](root)
 for n in ('integrated/replay.blood','bridge/bridge.blood'):assert (root/n).read_bytes()==(rpc/n).read_bytes()
 for f in sorted((rpc/'dynamic-receiver').glob('joint_rpc_*.blood')):shutil.copyfile(f,r/f.name)
 shutil.copytree(rpc/'rpc-public-address',root/'rpc-public-address')
 f=root/'workspace.blood';f.write_text(rep(f.read_text(),'"dynamic-receiver"','"dynamic-receiver", "rpc-public-address"'))
 f=r/'package.blood';s=f.read_text()
 # Add exact imported packages not otherwise supplied as direct dependencies.
 for name in ('kaspa_kip21_smt_proof_stream','kaspa_peer_pruning_wire_sync','kaspa_sequence_commit','kaspa_active_sequence_state','kaspa_archive_rpc_public_address','kaspa_transaction_validation'):
  assert f'name:"{name}"' not in s;s=rep(s,'deps:[','deps:[Dep{name:"'+name+'"},')
 f.write_text(s)
 f=r/'joint_rpc_query.blood';f.write_text(rep(f.read_text(),'priv joint:kaspa.dynamic_store.JointArchiveView}','priv joint:kaspa.dynamic_store.JointArchiveView,priv mixed:MixedArchiveReport}'))
 f=r/'joint_rpc_service.blood';s=f.read_text().replace('p:ArchiveProof','p:MixedArchiveProof').replace('archived_history(p)','mixed_history(p)').replace('request_current(p)','mixed_request_current(p)')
 s=rep(s,'let h=mixed_history(p);let b=','''let mix=mixed_archive_report(p)
 if !mix.full_original_context||!mix.archival_only||!mix.skip_pow||mix.current_admission||mix.active_current_write||mix.trusted_pruning_adoption||mix.complement_in_high_past||
    mix.identity==mix.original_identity||mix.recorded_count!=11||mix.new_count!=97||mix.received_bodies!=108||
    mix.identity!=t.marker.receipt||mix.identity!=t.state.physical.proof_receipt||t.marker.source!=z.marker.source||t.state.physical.marker.scope!=7{return .None}
 let h=mixed_history(p);let b=''')
 s=rep(s,'QView{history:move h,joint:move v}','QView{history:move h,joint:move v,mixed:move mix}')
 s=s.replace('/blood.archive.v1.ChainArchive/','/blood.archive.v1.MixedChainArchive/')
 s=rep(s,'let count=if rev==1{16u64}else{5u64}','if rev!=1{return 2};let count=14u64')
 s=rep(s,'DYNAMIC JOINT RPC READY','MIXED JOINT RPC READY')
 s=rep(s,'DYNAMIC JOINT RPC CONNECTION','MIXED JOINT RPC CONNECTION')
 s=rep(s,'DYNAMIC JOINT RPC CLOSED','MIXED JOINT RPC CLOSED')
 s=rep(s,'PATH ${method} archivalOnly=true','PATH ${method} archiveScope=7 archivalOnly=true')
 f.write_text(s)
 f=r/'joint_rpc_stats.blood';s=f.read_text().replace('scope6','scope7').replace('m.scope!=6','m.scope!=7').replace('Custom450 skip-PoW archive;','Custom450 skip-PoW mixed source archive;')
 s=rep(s,'qbytes(mut b,36,st.marker.path_pin);let pre=cp(b"KBASTAT1");pre.push_bytes(b);qbytes(mut b,37,sha(pre));qnum(mut b,101,r.id)','''qbytes(mut b,36,st.marker.path_pin)
 let x:Vec<u8>=[];qnum(mut x,38,7);qbytes(mut x,39,v.mixed.identity);qbytes(mut x,40,v.mixed.original_identity)
 qbytes(mut x,41,v.mixed.recorded_pin);qbytes(mut x,42,v.mixed.route_pin);qbytes(mut x,43,v.mixed.source_receipt)
 qnum(mut x,44,v.mixed.recorded_count);qnum(mut x,45,v.mixed.new_count);qbytes(mut x,46,st.marker.source)
 let pre=cp(b"KBMSTAT1");pre.push_bytes(b);pre.push_bytes(x);qbytes(mut b,37,sha(pre));b.push_bytes(x);qnum(mut b,101,r.id)''')
 f.write_text(s)
 f=r/'handoff.blood';s=f.read_text()
 s=rep(s,'needs {std.sys.Fs,std.sys.Stdio,std.sys.Process}','needs {std.sys.Fs,std.sys.Stdio,std.sys.Process,std.sys.Net,std.sys.Poll,std.sys.Clock}')
 s=rep(s,'if joint_after(p,"run",prefix)?!=0{return 1};joint_after(p,"status",prefix)?','''if joint_after(p,"run",prefix)?!=0||joint_after(p,"status",prefix)?!=0{return 1}
 let .Ok(route)=kaspa.dynamic_store.joint_milestones(p) else{return 1};let .Ok(states)=kaspa.dynamic_store.joint_reopen(prefix,route) else{return 1}
 if states.len()!=2||!joint_ok(states[1],1){return 1}
 // Explicit wrong generation/scope preflights cannot create a query view.
 let wrong=states[1].clone();wrong.generation[0]^=1;if qview(p,route,prefix,wrong,1).is_some(){return 1}
 let wrong_scope=states[1].clone();wrong_scope.state.physical.marker.scope=6;if qview(p,route,prefix,wrong_scope,1).is_some(){return 1}
 mark("MIXED RPC REOPEN wrongGeneration=refused wrongScope=refused nativeScope=7 currentAuthority=false\\n")?
 qserve(p,route,prefix,states[1],1)?''')
 f.write_text(s)
 out=D/'STAGED-SHA256.txt';t=ledger(root)
 if record:out.write_text(t)
 else:assert out.read_text()==t
 print(len(t.splitlines()),'exact source files in distinct scope7 mixed archival query stage',flush=True)
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--mixed-base',type=Path,required=True);a.add_argument('--rpc-base',type=Path,required=True);a.add_argument('--stage',type=Path,required=True);a.add_argument('--record',action='store_true');o=a.parse_args();stage(o.mixed_base,o.rpc_base,o.stage,o.record)
