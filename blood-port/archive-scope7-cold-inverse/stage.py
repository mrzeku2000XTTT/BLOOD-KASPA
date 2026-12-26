#!/usr/bin/env python3
from pathlib import Path
import argparse,hashlib,runpy,shutil,sys
D=Path(__file__).resolve().parent;P=D.parent;U=P.parent;S=P/'archive-sparse-mixed-admission';sys.dont_write_bytecode=True
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def rep(s,a,b):assert s.count(a)==1,(a,s.count(a));return s.replace(a,b)
def sources(write=False):
 assert sha(S/'PACKAGE-SHA256.txt')=='1e46af8f55d2c8d30f1039a10d1c2cb17fa03eec169c021b0bd9c4d2011ae9a9';fs=[S/'PACKAGE-SHA256.txt']
 for l in (S/'PACKAGE-SHA256.txt').read_text().splitlines():h,n=l.split('  ');p=S/n;assert sha(p)==h,n;fs.append(p)
 text=''.join(f'{sha(p)}  {p.relative_to(U)}\n'for p in sorted(fs));f=D/'SOURCE-SHA256.txt'
 if write:f.write_text(text)
 else:assert f.read_text()==text
 print(len(fs),'exact prior source-only scope7 proof/joint refs',flush=True)
def stage(root,net,smt,write=False):
 m=runpy.run_path(str(S/'stage.py'),run_name='source_only_mixed_scope7_stage');m['sources'](False);m['stage'](root,net,smt,False);r=root/'dynamic-receiver'
 for n in ('cold_record.blood','record_fresh.blood','inverse.blood','cold_entry.blood','cold_tests.blood'):shutil.copyfile(D/'app'/n,r/n)
 # Both actual mixed source and cold replay use exact same independently
 # rechecking material validator. No cold path creates SparseMixedEvidence.
 f=r/'receipt.blood';s=f.read_text();s=rep(s,'priv fn verify_mixed_source(l:Local,old:RecordedSparse,e:SparseMixedEvidence)->Option<MixedSourceReceipt>{','''priv struct MixedMaterial{graph:Graph,bodies:Vec<Vec<u8>>,recorded_pin:Vec<u8>,body_pin:Vec<u8>,route_pin:Vec<u8>,new_count:u64,recorded_count:u64,transactions:u64,routes:u64,peak:u64,nonces:Vec<u64>,route_log:Vec<ClosedTicket>}
priv fn verify_mixed_material(l:Local,old:RecordedSparse,e:MixedMaterial)->Option<MixedSourceReceipt>{''')
 s+='''\npriv fn verify_mixed_source(l:Local,old:RecordedSparse,e:SparseMixedEvidence)->Option<MixedSourceReceipt>{
 let material=MixedMaterial{graph:e.graph.clone(),bodies:e.bodies.clone(),recorded_pin:e.recorded_pin.clone(),body_pin:e.body_pin.clone(),route_pin:e.route_pin.clone(),new_count:e.new_count,recorded_count:e.recorded_count,transactions:e.transactions,routes:e.routes,peak:e.peak,nonces:e.nonces.clone(),route_log:e.route_log.clone()}
 verify_mixed_material(l,old,material)
}
''';f.write_text(s)
 f=r/'sparse_client.blood';s=f.read_text();s=rep(s,'priv struct MixedResult{evidence:Option<SparseMixedEvidence>,reason:Option<ScheduleError>,accepted:u64,ordered:u64}','priv struct MixedResult{evidence:Option<SparseMixedEvidence>,reason:Option<ScheduleError>,accepted:u64,ordered:u64,observations:Vec<SparseObservation>=[]}')
 s=rep(s,'let c=Transient{};let no=MixedResult','let c=Transient{};let events:Vec<SparseObservation>=[];let no=MixedResult')
 s=rep(s,'!qualify(mut a,at,ar,l,mut c,0)?||!qualify(mut b,bt,br,l,mut c,1)?','!fresh_record_qualify(mut a,at,ar,l,0,mut c,mut events)?||!fresh_record_qualify(mut b,bt,br,l,1,mut c,mut events)?')
 for a,b in [('send_ticket(mut a,at,p,t)?','fresh_record_send(mut a,at,p,t,mut events)?'),('send_ticket(mut b,bt,p,t)?','fresh_record_send(mut b,bt,p,t,mut events)?'),('drain(mut a,ar,mut p,t)?','fresh_record_drain(mut a,ar,mut p,t,mut events)?'),('drain(mut b,br,mut p,t)?','fresh_record_drain(mut b,br,mut p,t,mut events)?')]:s=rep(s,a,b)
 s=rep(s,'MixedResult{evidence:e,reason:.None,accepted:p.accepted,ordered:p.ordered}','MixedResult{evidence:e,reason:.None,accepted:p.accepted,ordered:p.ordered,observations:move events}')
 s=rep(s,'supplement:str,joint_prefix:str)->u8','supplement:str,joint_prefix:str,cold_prefix:str)->u8')
 s=rep(s,'return mixed_after(l,old,e,local,supplement,joint_prefix)?','let m=ColdMeta{seed:seed,protocol:protocol,discovery_nonce:fresh.nonce,response:fresh.raw.clone(),nonces:e.nonces.clone()};let .Ok(cold)=cold_commit(cold_prefix,l,old,e,m,r.observations) else{std.sys.Stdio.eprintln("cold receipt commit refused");return 1};mark("COLD RECEIPT COMMITTED pin=${hex(cold.digest)} events=${cold.events} source=${hex(cold.source.receipt_pin)} old=${hex(cold.old)} currentAdmission=false\\n")?;return mixed_after(l,old,e,local,supplement,joint_prefix)?')
 s=rep(s,'if std.sys.Env.arg(9)!=.Some("--archive-candidate-only")||std.sys.Env.arg(10).is_some()','let .Some(cold_prefix)=std.sys.Env.arg(9) else{return 3};if std.sys.Env.arg(10)!=.Some("--archive-candidate-only")||std.sys.Env.arg(11).is_some()')
 s=rep(s,'resume_run_sparse(seed,protocol,l,prefix,d,mode,raw,supplement,joint_prefix)?','resume_run_sparse(seed,protocol,l,prefix,d,mode,raw,supplement,joint_prefix,cold_prefix)?');f.write_text(s)
 text=''.join(f'{sha(f)}  {f.relative_to(root)}\n'for f in sorted(root.rglob('*'))if f.is_file());out=D/'STAGED-SHA256.txt'
 if write:out.write_text(text)
 else:assert out.read_text()==text
 print(len(text.splitlines()),'exact scope7 complete recorded receipt and no-redial cold inverse stage',flush=True)
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--stage',type=Path,required=True);a.add_argument('--net',type=Path,required=True);a.add_argument('--smt',type=Path,required=True);a.add_argument('--write-pins',action='store_true');o=a.parse_args();sources(o.write_pins);[p.mkdir(parents=True)for p in(o.stage,o.net,o.smt)];stage(o.stage,o.net,o.smt,o.write_pins)
