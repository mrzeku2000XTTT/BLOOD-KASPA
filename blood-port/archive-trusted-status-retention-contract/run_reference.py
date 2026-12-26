#!/usr/bin/env python3
"""Compile original status/retention/dispatch methods against original
source roles and explicit model status/error variables only."""
from pathlib import Path
import argparse,hashlib,json,os,runpy,subprocess,sys
H=Path(__file__).resolve().parent;P=H.parent;R=P.parent;sys.dont_write_bytecode=True
from fixture import build
sha=lambda b:hashlib.sha256(b).hexdigest()
C=P/'contextual-rust-reference-differential/stage_reference.py';assert sha(C.read_bytes())=='bd22711394cb010dd21278a58761ec7f24e31410d8bcd66d8e23d739fb63f799';extract=runpy.run_path(str(C),run_name='prior_original_extract')['extract']
UP={
 'consensus/core/src/blockstatus.rs':'2d46d1d123bad0ebaf5c6881f95e778a56ca453e38129651ab30210bb564de73',
 'consensus/src/consensus/mod.rs':'4ac6d5b83a335dec49071886130e4abc01b4558fd64ac71449a0262b0403814d',
 'consensus/src/pipeline/header_processor/processor.rs':'71c5f6385ffb24ed0a2e457d93d10bbf16d0f8c8d1eb65f36223cbede27a5c0c',
 'consensus/src/pipeline/header_processor/pre_ghostdag_validation.rs':'7a1ca0ec2032d5fd8ed042c30d2ec1bb070a51ba1b918b6d48c68d07083fb767',
 'consensus/src/pipeline/body_processor/processor.rs':'aa39ed16501b8d518dfeefe3f862ad7344fa958179964848ff7fb430e1ddfdd6',
 'consensus/src/pipeline/body_processor/body_validation_in_context.rs':'69b316fe40aeb1f35b57258085cb2fa1fd0d8fd10251eb058568bfd2a864d2f0',
 'consensus/src/pipeline/pruning_processor/processor.rs':'5d9c24024f745eb05200327be9a873f630b12b1d127bbc33114885d3d30203ca',
 'consensus/src/pipeline/deps_manager.rs':'cf305e3b73f0737bcee74f2aedea644ce94f0dfa7ecf2ea314c4513ad0a9da57',
 'consensus/src/processes/parents_builder.rs':'718685cc2b92454640e45235011d2c76e194f619aca3db1226d77938893e931e'}
def original(out):
 src={}
 for p,h in UP.items():b=(R/p).read_bytes();assert sha(b)==h,p;src[p]=b.decode()
 st,con,hp,hpre,bp,bctx,pr,de,pa=[src[p]for p in UP]
 p=extract(pr,'fn prune(&self, new_pruning_point: Hash, retention_period_root: Hash)')
 # Exact initial original role sets and actual higher-level affiliation loop.
 role=p[p.index('let keep_blocks: BlockHashSet'):p.index('info!("Header and Block pruning: waiting for consensus write permissions...")')];high=p[p.index('for (level, level_proof) in proof.iter().enumerate().skip(1)'):p.index('prune_guard = self.pruning_lock.blocking_write();',p.index('for (level, level_proof) in proof.iter().enumerate().skip(1)'))]
 status=p[p.index('if statuses_write.get(current).optional().unwrap().is_some_and(|s| s.is_valid())'):p.index('// delete relations and ghostdag unless current is in level 0 of the pruning proof')]
 for text in ('if !keep_blocks.contains(&current)','if let Some(&affiliated_proof_level) = keep_relations.get(&current)','if affiliated_proof_level > 0','if !keep_headers.contains(&current)','statuses_write.delete_batch(&mut batch, current).unwrap();','self.block_window_cache_for_difficulty.remove(&current);','self.block_window_cache_for_past_median_time.remove(&current);'):
  assert text in p,text
 # Body of original status-update block exact. Remaining field mask is an
 # explicitly modeled effect of the original extracted retention guards.
 proj='''fn retention_project(current:Hash,visited:bool,keep_blocks:&BlockHashSet,keep_relations:&BlockHashMap<BlockLevel>,keep_headers:&BlockHashSet,statuses_write:&StatusStore)->(Option<BlockStatus>,u64){
 let mut mask:u64=2047;let mut batch=();
 if visited{mask&=!(1<<6|1<<7);
 if !keep_blocks.contains(&current){mask&=!(1<<4|1<<5);
 if let Some(&affiliated_proof_level) = keep_relations.get(&current){
 '''+status+'''
 if affiliated_proof_level > 0{mask&=!(1<<1|1<<2)}
 if !keep_headers.contains(&current){mask&=!(1<<8)}
 }else{mask&=!(1<<1|1<<2|1<<3|1<<9|1<<10);statuses_write.delete_batch(&mut batch, current).unwrap();if !keep_headers.contains(&current){mask&=!(1<<0|1<<8)}}}}
 (statuses_write.get(current).ok(),mask)}
'''
 def methods(text,markers):return '\n'.join(extract(text,x)for x in markers)
 hshort='res.is_err() || task.block().is_header_only()';bshort='res.is_err() || !task.requires_virtual_processing()';assert f'if {hshort}'in hp and f'if {bshort}'in bp
 bodyparents=extract(bctx,'fn check_parent_bodies_exist(');assert bodyparents.startswith('fn check_parent_bodies_exist');renamed=bodyparents.replace('fn check_parent_bodies_exist','fn original_check_parent_bodies_exist',1)
 scopes={
 'blockstatus_enum':extract(st,'pub enum BlockStatus {'),'blockstatus_methods':methods(st,['pub fn has_block_header(', 'pub fn is_header_only(', 'pub fn has_block_body(', 'pub fn is_utxo_valid_or_pending(', 'pub fn is_valid(', 'pub fn is_invalid(']),
 'exists':extract(con,'fn validate_block_exists('),'header_dispatch':methods(hp,['fn process_header(', 'fn validate_header(', 'fn validate_trusted_header(']),'header_parents':extract(hpre,'fn check_parents_exist('),
 'body_dispatch':methods(bp,['fn process_body(', 'fn validate_body(']),'body_context':methods(bctx,['pub fn validate_body_in_context(', 'pub fn validate_trusted_body_in_context(']),'body_parents':bodyparents,
 'task':extract(de,'pub enum BlockTask {')+'\n'+extract(de,'impl BlockTask {'),'parents_at_level':extract(pa,'pub fn parents_at_level'), 'roles_initial':role,'roles_higher':high,'retained_status_guard':status,'header_queue_condition':hshort,'body_queue_condition':bshort}
 code='#[derive(Clone,Copy,Debug,Eq,PartialEq)]\n'+scopes['blockstatus_enum']+'\nimpl BlockStatus{\n'+scopes['blockstatus_methods']+'\n}\nimpl ExistenceRef<\'_>{\n'+scopes['exists']+'\n}\nimpl HeaderProcessor<\'_>{\n'+scopes['header_dispatch']+'\n'+scopes['header_parents']+'\n}\nimpl BlockBodyProcessor{\n'+scopes['body_dispatch']+'\n'+scopes['body_context']+'\n'+renamed+'\nfn check_parent_bodies_exist(self:&Arc<Self>,block:&Block)->BlockProcessResult<()>{self.mark(512);self.original_check_parent_bodies_exist(block)}\n}\n'+scopes['task']+'\nimpl ParentsManager{\n'+scopes['parents_at_level']+'\n}\nimpl PruningRolesRef<\'_>{fn roles(&self,proof:&Proof,data:&Data)->(BlockHashSet,BlockHashMap<BlockLevel>,BlockHashSet){\n'+role+'\n'+high+'\n(keep_blocks,keep_relations,keep_headers)}}\n'+proj+'\nfn header_short_circuit(res:&BlockProcessResult<BlockStatus>,task:&BlockTask)->bool{'+hshort+'}\nfn body_short_circuit(res:&BlockProcessResult<BlockStatus>,task:&BlockTask)->bool{'+bshort+'}\n'
 (out/'original_selected.rs').write_text(code);(out/'reference.rs').write_bytes((H/'reference.rs').read_bytes());return dict(method_pins={k:sha(v.encode())for k,v in scopes.items()},selected_sha256=sha(code.encode()))
def compare(out,cases,scenarios):
 for x in cases:
  point=x['point'];f=out/f'roles-{point}.bin';assert sha(f.read_bytes())==x['role_digest']
  x['projection_digest']=sha((out/f'project-{point}.bin').read_bytes());x['exists_digest']=sha((out/f'exists-{point}.bin').read_bytes());x['modeled_projection_rows']=x['n']*12
 b=(out/'dispatch.bin').read_bytes();assert b[:8]==b'KBDISP01';p=8
 def u():
  nonlocal p;assert p+8<=len(b);x=int.from_bytes(b[p:p+8],'little');p+=8;return x
 assert u()==len(scenarios);results=[]
 for s in scenarios:
  a=[u()for _ in range(15)];assert tuple(a[:7])==s;results.append(a)
 assert p==len(b)
 return dict(scope='Original actual source role inputs from pinned original descriptors and trusted cover; explicit modeled status/retention/validator outcomes only. No actual status, DB, physical retention, current or admission.',roles=cases,dispatch_cases=len(results),dispatch_digest=sha(b),dispatch=results,actual_runtime_status=False,actual_retention=False,current_admission=False)
def main():
 p=argparse.ArgumentParser();p.add_argument('--stage',type=Path,required=True);p.add_argument('--rustc',type=Path,required=True);a=p.parse_args();d=a.stage;d.mkdir(parents=True,exist_ok=True)
 cases,scenarios=build(d/'input.txt');m=original(d);subprocess.run([str(a.rustc.resolve(strict=True)),'--edition=2024','-C','opt-level=1','-C','debuginfo=0',str(d/'reference.rs'),'-o',str(d/'reference')],check=True);cmd=[str(d/'reference'),str(d/'input.txt'),str(d)];pre=['unshare','--user','--map-root-user','--net','--pid','--fork','--kill-child=KILL'];subprocess.run(pre+cmd,check=True);r=compare(d,cases,scenarios);subprocess.run(pre+cmd,check=True);assert compare(d,cases,scenarios)==r;r.update(m,source_pins=UP,input_sha256=sha((d/'input.txt').read_bytes()),deterministic_original_repeat=True,private_network_pid_namespace=True,observed_binary_sha256=sha((d/'reference').read_bytes()));(d/'report.json').write_text(json.dumps(r,indent=2,sort_keys=True)+'\n');print('exact original output',r['dispatch_cases'],r['dispatch_digest'],r['roles'])
if __name__=='__main__':main()
