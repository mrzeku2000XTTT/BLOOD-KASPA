#!/usr/bin/env python3
"""Exact existing native shard and joint map implementation staged into the
same package as the sealed dynamic archive proof, avoiding dependency cycle.
No prior source edited. New scope6 only; state-only activation is removed."""
from pathlib import Path
import hashlib,shutil,sys
H=Path(__file__).resolve().parent;P=H.parent
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def exact(p,h):assert sha(p)==h,(p,sha(p));return p
def rep(s,a,b):assert s.count(a)==1,(a,s.count(a));return s.replace(a,b)
def apply(root):
 d=root/'dynamic-receiver';f=exact(root/'shards/shards.blood','794037f1c0aca889fb5825eddfcd35aa19efab94f43a3f9db22bd8551460b341');s=f.read_text().replace('namespace kaspa.archive_shards','namespace kaspa.dynamic_store')
 # Only proof issuer dyn_range can access the same private sealer; remove
 # prior unrelated historical/large witness constructor APIs entirely.
 a=s.index('// Only sealed native original replay');b=s.index('priv fn image(',a);s=s[:a]+s[b:]
 s=rep(s,'(scope!=1&&scope!=2&&scope!=3)||(scope==3&&row!=206&&row!=320)','scope!=6||!(((rev==0||rev==2)&&row==211)||(rev==1&&row==320))')
 a=s.index('        // Rooted large checkpoint transition');b=s.index('        if !check_delta',a);s=s[:a]+'''        if w.scope!=6||!((m.revision==0&&w.row==211&&next.row==320)||(m.revision==1&&w.row==320&&next.row==211)){return .Err(.Authority)}
'''+s[b:]
 s=rep(s,'    let objects:Vec<Vec<u8>>=[];let images:Vec<Vec<u8>>=[];let entries:Vec<Entry>=[]','    if next.scope!=6||!(((rev==0||rev==2)&&next.row==211)||(rev==1&&next.row==320)){return .Err(.Authority)}\n    let objects:Vec<Vec<u8>>=[];let images:Vec<Vec<u8>>=[];let entries:Vec<Entry>=[]')
 s=s.replace('pub fn initial(','priv fn initial(');a=s.index('pub fn prepare(');b=s.index('pub fn plan_image_digests(',a);s=s[:a]+s[b:];s=s.replace('pub fn plan_image_digests','priv fn plan_image_digests');s=s.replace('pub fn marker(a:Active)->Marker{a.marker.clone()}\n','');s=s.replace('pub fn active_digest','priv fn active_digest');s=s[:s.index('pub fn lookup(')];(d/'joint_storage_core.blood').write_text(s)
 f=exact(root/'shards/disk.blood','5539355488cee39a9c87f946cd4cc2c342d650dae0605a1d5bd994bec85c9870');s=f.read_text().replace('namespace kaspa.archive_shards','namespace kaspa.dynamic_store');s=s[:s.index('pub fn reopen(')];(d/'joint_storage_disk.blood').write_text(s)
 f=exact(P/'archive-live-intermediate-joint-reorg/joint.blood','44d3eefa0659ea1c3193b2ddf7112c31a20bbc242bd7a58017c823761aeafd02');s=f.read_text().replace('namespace kaspa.archive_shards','namespace kaspa.dynamic_store').replace('VirtualMilestones','DynamicRange').replace('milestone_route()','dyn_route()').replace('KBVJMAP1','KBDJMAP1')
 a=s.index('// The prior actual IBD body Proof');b=s.index('priv fn joint_map_object',a)
 s=s[:a]+'''// The actual dynamic ArchiveProof is the only accepted historical scope.
pub fn joint_milestones(p:kaspa.archive_dynamic.ArchiveProof)->Result<JointMilestones,Error>{
 let base=dyn_range(p)?;let h=kaspa.archive_dynamic.archived_history(p);let source=dyn_source(kaspa.archive_dynamic.archive_report(p))
 let chains:Vec<Vec<JointRef>>=[];let groups:Vec<Vec<Vec<kaspa.persist.Row>>>=[];let plans:Vec<JointPlan>=[]
 for rev in 0..base.plans.len(){
  let row=base.paths[rev].row;let .Some(path)=kaspa.archive_history.selected_chain(h,row) else{return .Err(.Authority)}
  let .Some(pin)=milestone_path_pin(h,path) else{return .Err(.Authority)}
  if pin!=base.paths[rev].pin||path.contains(319){return .Err(.Identity)}
  let chain:Vec<JointRef>=[]
  for i in 0..path.len(){let .Some(b)=kaspa.archive_history.block(h,path[i]) else{return .Err(.Authority)};chain.push(JointRef{row:path[i],id:b.id.clone()})}
  let .Some(g)=joint_groups(chain) else{return .Err(.Row)}
  let q=joint_plan(base,source,rev,chain,g,if rev==0{.None}else{.Some(groups[rev-1].clone())},if rev==0{.None}else{.Some(plans[rev-1].clone())})?
  plans.push(q);chains.push(chain);groups.push(g)
 }
 .Ok(JointMilestones{base:move base,chains:move chains,groups:move groups,joint:move plans})
}
'''+s[b:]
 a=s.index('// Actual process-death lab only');b=s.index('// Generation-pinned read-only',a)
 s=s[:a]+'''// Supervised scope6 forward barrier, all state objects plus first changed
// map page or complete successor; old single joint pointer remains active.
pub fn joint_stage_forward(prefix:str,j:JointMilestones,partial:bool)->Result<JointStatus,Error> needs {std.sys.Fs}{
 let before=joint_reopen(prefix,j)?;if before.len()!=1{return .Err(.Stale)}
 joint_stage(prefix,j,1,partial)?;if !partial{let _=joint_load(prefix,j,1)?}
 let after=joint_reopen(prefix,j)?;if after.len()!=1||after[0].generation!=before[0].generation{return .Err(.Stale)}
 .Ok(after[0].clone())
}
'''+s[b:]
 s=s.replace('// Original scope4 IBD milestones, now one immutable joint generation for','// Original dynamic acquisition scope6, one immutable joint generation for').replace('// no full5000 Proof substitution or current admission capability.','// no full5000 Proof substitution or current admission capability.')
 (d/'joint_storage_map.blood').write_text(s)
 for n in ('range.blood','route.blood','controls.blood'):shutil.copyfile(H/n,d/('joint_'+n))
 f=exact(d/'package.blood','1f8f9d636f424c5c805a4930ac62f8dc6122cb48b60d433fb17495211afb632d');s=rep(f.read_text(),'Dep{name:"kaspa_archive_history_bridge"}','Dep{name:"kaspa_archive_history_bridge"},Dep{name:"kaspa_utxo_key_codec"},Dep{name:"kaspa_utxo_value_codec"},Dep{name:"kaspa_utxo_persistence",caps:[.Fs]},Dep{name:"kaspa_storage_journal",caps:[.Fs]}');f.write_text(s)
 f=exact(d/'post_receive.blood','5ca3565a0c84a19b4aca57156fb40cec9d72c4002f911c9ae5d637c4357b2169');s=f.read_text();s=rep(s,'local:[u8],path:str)->u8','local:[u8],path:str,action:str,prefix:str)->u8');s=rep(s,'activeCurrentWrite=false\\n")?;0','activeCurrentWrite=false\\n")?;joint_after(p,action,prefix)?');f.write_text(s)
 f=exact(d/'entry.blood','7382bb07e531fe4bc410e49e259890d50e32551f7abb6281736413fae1b1553f');s=f.read_text();s=rep(s,'mode:str,supplement:str)->u8','mode:str,supplement:str,action:str,prefix:str)->u8');s=rep(s,'final_archive(l,a,raw.view_of(),supplement)?','final_archive(l,a,raw.view_of(),supplement,action,prefix)?');s=rep(s,'let .Some(supplement)=std.sys.Env.arg(3) else{return 3};if std.sys.Env.arg(4).is_some()','let .Some(supplement)=std.sys.Env.arg(3) else{return 3};let .Some(action)=std.sys.Env.arg(4) else{return 3};let .Some(prefix)=std.sys.Env.arg(5) else{return 3};if std.sys.Env.arg(6)!=.Some("--archive-skip-pow-only")||std.sys.Env.arg(7).is_some()||prefix.len()==0||prefix.len()>2048||(action!="run"&&action!="status"&&action!="reverse"&&action!="seed-stage"&&action!="seed-stage-complete")');s=rep(s,'run(n,path,mode,supplement)?','run(n,mode,JointInput{path:path,supplement:supplement,action:action,prefix:prefix})?');s=rep(s,'priv fn run(p:u16,path:str,mode:str,supplement:str,action:str,prefix:str)','priv struct JointInput{path:str,supplement:str,action:str,prefix:str}\npriv fn run(p:u16,mode:str,input:JointInput)');s=rep(s,'read_regular_bounded_nofollow(path,MAX_SOURCE)','read_regular_bounded_nofollow(input.path,MAX_SOURCE)');s=rep(s,'final_archive(l,a,raw.view_of(),supplement,action,prefix)?','final_archive(l,a,raw.view_of(),input.supplement,input.action,input.prefix)?');f.write_text(s)
 # Same prior on-demand validated serving process; all eight connections
 # normal. Existing previous route-corruption-only variants are not used.
 f=exact(root/'smt-live-client/peer_service.blood','d9f4e5d466382be2eb95a0a70a4437f42372f5e38e227c32cf67d3a0ebb5299a');s=rep(f.read_text(),'ONDEMAND_CONNECTIONS:u64=5','ONDEMAND_CONNECTIONS:u64=8');s=rep(s,'mode:k},grpc.EnvelopeLimits','mode:0},grpc.EnvelopeLimits');f.write_text(s)
