#!/usr/bin/env python3
"""Compile exact vendored Rust policy methods/constructor statements. Only
layout sizes, explicit RAM input and controllable random draw source substitute
for DB/host/runtime. The reference has no RocksDB, networking or daemon."""
from pathlib import Path
import argparse,hashlib,json,re,subprocess
D=Path(__file__).resolve().parent;U=D.parent.parent
sha=lambda b:hashlib.sha256(b).hexdigest()
def get(s,a,b):return s[s.index(a):s.index(b,s.index(a))].rstrip()
def method(s,a):return get(s,a,'\n    }')+'\n    }'
PATHS=['consensus/src/consensus/cache_policy_builder.rs','consensus/src/consensus/storage.rs','consensus/core/src/config/constants.rs','consensus/core/src/config/params.rs','consensus/core/src/config/bps.rs','database/src/cache.rs','utils/src/mem_size.rs']
NAMES=['statuses','relations_parents','relations_children','reachability_data','reachability_sets','reachability_relations_parents','reachability_relations_children','ghostdag','ghostdag_compact','daa_excluded','headers','headers_compact','depth','selected_chain','past_pruning_points','pruning_meta','pruning_samples','block_transactions','utxo_diffs','utxo_multisets','acceptance_data','difficulty_window','median_time_window','virtual_utxo','smt_metadata']
BUILDS=['statuses_builder','parents_builder.downscale(0)','children_builder.downscale(0)','reachability_data_builder','reachability_sets_builder','parents_builder','children_builder','ghostdag_builder.downscale(0)','ghostdag_compact_builder.downscale(0)','daa_excluded_builder','headers_builder','headers_compact_builder','header_data_builder','header_data_builder','past_pruning_points_builder','utxo_set_builder','header_data_builder','transactions_builder','utxo_diffs_builder','block_data_builder','acceptance_data_builder','difficulty_window_builder','median_window_builder','utxo_set_builder','smt_metadata_builder']

def compile_ref(w,rustc):
 w.mkdir();sources={p:(U/p).read_text() for p in PATHS};m={}
 def pin(k,v):m[k]=sha(v.encode());return v
 c=sources[PATHS[2]];p=sources[PATHS[3]];b=sources[PATHS[4]];s=sources[PATHS[1]]
 # The original CachePolicy and MemMode shape is retained without DB implementation.
 cache=pin('CachePolicy enum',get(sources[PATHS[5]],'pub enum CachePolicy {','\n}\n')+'\n}')
 mode=pin('MemMode enum',get(sources[PATHS[6]],'pub enum MemMode {','\n}\n')+'\n}')
 config='mod config { pub mod params {use crate::Blockrate; #[derive(Clone,Copy)] pub struct Params {pub blockrate:Blockrate,pub pruning_proof_m:u64,pub difficulty_window_size:usize,pub past_median_time_window_size:usize} impl Params{'+ '\n'.join(pin('Params::'+n,method(p,'pub fn '+n+'(&self) -> u64')) for n in ['bps','finality_depth','pruning_depth'])+'} } }'
 perf=pin('perf module',get(c,'pub mod perf {','\n#[cfg(test)]'))
 consts=[]
 for name in ['TIMESTAMP_DEVIATION_TOLERANCE','PAST_MEDIAN_TIME_SAMPLE_INTERVAL','MEDIAN_TIME_SAMPLED_WINDOW_SIZE','DIFFICULTY_WINDOW_DURATION','DIFFICULTY_WINDOW_SAMPLE_INTERVAL','DIFFICULTY_SAMPLED_WINDOW_SIZE','FINALITY_DURATION','PRUNING_DURATION','MERGE_DEPTH_DURATION','PRUNING_PROOF_M','COINBASE_MATURITY_SECONDS']:
  z=re.search(r'pub const '+name+r':[^;]+;',c);assert z;consts.append(z[0])
 bps=pin('BPS methods and K table',get(b,'pub struct Bps<','\n#[cfg(test)]'))
 pol=pin('CachePolicyBuilder original complete source',sources[PATHS[0]])
 pol=pol.replace('use kaspa_database::prelude::CachePolicy;','').replace('use kaspa_utils::mem_size::MemMode;','')
 # Exact calculation block and actual original .build() expressions found in constructor order.
 fragment=pin('ConsensusStorage::new budget and builder expressions',get(s,'let scale_factor = config.ram_scale;','// TODO: consider tracking UtxoDiff'))
 replacements={'Hash':'layout[0]','BlockHashSet':'layout[1]','BlockStatus':'layout[2]','ReachabilityData':'layout[3]','CompactGhostdagData':'layout[4]','CompactHeaderData':'layout[5]','SortableBlock':'layout[6]'}
 for typ,v in replacements.items():fragment=fragment.replace('size_of::<'+typ+'>()',v)
 assert 'size_of::<' not in fragment
 calls=get(s,'// Headers\n','// Ensure that reachability stores');expressions=re.findall(r'\b\w+_builder(?:\.downscale\(0\))?\.build\(\)',calls);assert expressions==[x+'.build()' for x in BUILDS]
 pin('Actual constructor build order','\n'.join(expressions))
 smt=re.search(r'let smt_stores = Arc::new\(SmtStores::new\(db.clone\(\), (scaled\(500_000\), scaled\(100_000\))\)\);',calls);assert smt;pin('SMT capacities',smt[0])
 smd=re.search(r'let smt_metadata_builder = [^;]+;',calls);assert smd;pin('SMT metadata policy',smd[0])
 # The pinned network defaults all share the same blockrate and window fields.
 for name in ['MAINNET_PARAMS','TESTNET_PARAMS','DEVNET_PARAMS','SIMNET_PARAMS']:
  entry=get(p,'pub const '+name+': Params = Params {','\n};')+'\n};';assert 'BlockrateParams::new::<10>()' in entry and 'MEDIAN_TIME_SAMPLED_WINDOW_SIZE as usize' in entry and 'DIFFICULTY_SAMPLED_WINDOW_SIZE as usize' in entry;assert re.search(r'pruning_proof_m: (1000|PRUNING_PROOF_M),',entry);pin(name,entry)
 head='''use std::{cell::RefCell,collections::VecDeque};
mod rand { use super::*; thread_local!{static D:RefCell<VecDeque<usize>>=RefCell::new(VecDeque::new());} pub trait Rng {fn gen_range(&mut self,_:std::ops::Range<usize>)->usize;} pub struct R;impl Rng for R{fn gen_range(&mut self,_:std::ops::Range<usize>)->usize{D.with(|d|d.borrow_mut().pop_front().unwrap_or(0))}} pub fn thread_rng()->R{R} pub fn set(v:Vec<usize>){D.with(|d|*d.borrow_mut()=v.into())} pub fn empty()->bool{D.with(|d|d.borrow().is_empty())}}
type KType=u16;
#[derive(Clone,Copy)]pub struct Blockrate{pub target_time_per_block:u64,pub finality_depth:u64,pub pruning_depth:u64}
'''
 # Stand-in enum derive only, exact original fields/discriminants.
 code=head+'\n#[derive(Debug,Clone,Copy)]\n'+mode+'\n#[derive(Debug,Clone,Copy)]\n'+cache+'\n'+config+'\nuse config::params::Params;\n'+'\n'.join(consts)+'\n'+bps+'\n'+perf+'\n'+pol+'\n'
 code+='''use CachePolicyBuilder as PolicyBuilder;use perf::{PerfParams,PERF_PARAMS};
struct Config{ram_scale:f64,params:Params,perf:PerfParams}
fn shape(p:CachePolicy)->(u64,usize,usize){match p{CachePolicy::Count(n)=>(0,n,0),CachePolicy::Tracked{max_size,min_items,mem_mode:MemMode::Units}=>(1,max_size,min_items),CachePolicy::Tracked{max_size,min_items,mem_mode:MemMode::Bytes}=>(2,max_size,min_items),_=>panic!("unexpected policy")}}
fn drawn<F:Fn()->CachePolicy>(f:F,m:usize,n:usize)->(u64,usize,usize){rand::set(vec![]);let b=shape(f());let mut v=vec![];if b.1!=0{v.push(m)};if b.2!=0{v.push(n)};rand::set(v);let q=shape(f());assert!(rand::empty());q}
fn print(p:(u64,usize,usize)){println!("{} {} {}",p.0,p.1,p.2)}
fn storage(config:Config,layout:[usize;7],seed:usize){
'''+fragment+'\n'+smd[0]+ '\nprintln!("{} {} {} {} {} {} {} {} {} {}",perf_params.header_data_cache_size,perf_params.block_data_cache_size,perf_params.utxo_set_cache_size,perf_params.block_window_cache_size,perf_params.block_processors_num_threads,perf_params.virtual_processor_num_threads,pruning_size_for_caches,level_lower_bound,'+smt[1]+');\n'+'\n'.join(f'print(drawn(||{e},(seed+{i}*7)%16,(seed+{i}*11+3)%16));' for i,e in enumerate(expressions))+'\n}\n'
 code+=(D/'reference_tail.rs').read_text();src=w/'reference.rs';src.write_text(code);exe=w/'reference';subprocess.run([str(rustc),'--edition=2021','-Awarnings','-O',str(src),'-o',str(exe)],check=True,timeout=120)
 pins={'sources':{p:sha((U/p).read_bytes()) for p in PATHS},'methods':m,'adapter_sha256':sha((D/'reference_tail.rs').read_bytes()),'extracted_source_sha256':sha(src.read_bytes()),'reference_binary_sha256':sha(exe.read_bytes())};(w/'pins.json').write_text(json.dumps(pins,indent=2)+'\n');return exe

def generate(exe):
 def run(*a):return subprocess.check_output([str(exe),*map(str,a)],text=True,timeout=5).strip().splitlines()
 rows=[]
 layouts=[[32,32,1,56,64,32,56],[32,48,1,72,80,40,64],[64,16,4,128,96,64,128]]
 cases=[]
 for i in range(15):cases.append(('network', ['Mainnet','Testnet10','Devnet','Simnet'][i%4], [0.1,0.125,0.3333333,1.0,1.25,5.0,10.0][i%7],layouts[i%3],i))
 for i in range(12):cases.append(('custom',[i%12,100+i*5,25+i,1000+i*250,661+i*10,27+i], [0.1,0.99,0.3333333,1.0][i%4],layouts[i%3],16-i))
 out=['namespace kaspa.cache_policy','priv fn fixture_draws(seed:u64)->Vec<Draws>{let v:Vec<Draws>=[];for i in 0..25{v.push(Draws{maximum:(seed+i*7)%16,minimum:(seed+i*11+3)%16})};v}','priv fn fixture_layout(z:[u64;7])->Layout{Layout{hash:z[0],block_hash_set:z[1],block_status:z[2],reachability_data:z[3],compact_ghostdag:z[4],compact_header:z[5],sortable_block:z[6]}}']
 for idx,(kind,arg,scale,layout,seed) in enumerate(cases):
  if kind=='network':inp=['network',scale,*layout,seed];expr=f'network_plan(kaspa.consensus_params.Network.{arg},{scale},fixture_layout({layout}),fixture_draws({seed}))'
  else:inp=['custom',*arg,scale,*layout,seed];x=arg;expr=f'storage_plan(Limits{{bps:{x[0]},pruning:{x[1]},finality:{x[2]},proof_m:{x[3]},difficulty_window:{x[4]},median_window:{x[5]}}},adjust_perf(default_perf(),{x[0]})?,{scale},fixture_layout({layout}),fixture_draws({seed}))'
  raw=run(*inp);fields=list(map(int,raw[0].split()));assert len(fields)==10
  vals=[list(map(int,x.split())) for x in raw[1:]];assert len(vals)==25
  if kind=='custom':expr=expr.replace(f'adjust_perf(default_perf(),{arg[0]})?',f'perf_or_zero({arg[0]})')
  out+= [f'test "original storage plan {idx}"{{',f' let .Ok(p)={expr}else{{assert false;return}}',f' assert p.perf==Perf{{header_data:{fields[0]},block_data:{fields[1]},utxo_set:{fields[2]},block_window:{fields[3]},block_threads:{fields[4]},virtual_threads:{fields[5]}}} && p.pruning_size=={fields[6]} && p.level_minimum=={fields[7]} && p.smt_branches=={fields[8]} && p.smt_lanes=={fields[9]}', ' assert p.policies.len()==25']
  for j,(mode,top,low) in enumerate(vals):out.append(f' assert p.policies[{j}].name=="{NAMES[j]}" && p.policies[{j}].policy==Policy{{mode:.{["Count","TrackedUnits","TrackedBytes"][mode]},maximum:{top},minimum_items:{low}}}')
  out+=['}'];rows.append({'input':inp,'perf':fields,'policies':vals})
 out.insert(1,'priv fn perf_or_zero(b:u64)->Perf{if adjust_perf(default_perf(),b) is .Ok(p){p}else{default_perf()}}')
 # Generic builder fixture matrix, including original sentinels, max of lower
 # bound, integer division, tracked min independent, checked shift >63 and zero noise.
 maxv=(1<<64)-1;gen=[]
 for mode in range(3):
  for i in range(28):
   budget=[maxv,0,3,40,1024,50000000,99][i%7];desired=[maxv,0,2,50,1000][i%5];minimum=[0,1,5,2000][i%4];unit=[0,1,8,32,64,4096][i%6];level=[0,1,5,63,64,250][i%6];m=i%16;n=(i*9+1)%16
   if mode==2:desired=maxv
   if budget==maxv and desired==maxv:budget=128
   if mode!=2 and budget!=maxv and unit==0:unit=1
   gen.append([mode,budget,desired,minimum,unit,level,m,n])
 for i,g in enumerate(gen):
  mode,budget,desired,minimum,unit,level,m,n=g;v=list(map(int,run('builder',*g)[0].split()));name=['count','tracked_units','tracked_bytes'][mode];field=['Count','TrackedUnits','TrackedBytes'][v[0]]
  out+= [f'test "original independent builder {i}"{{',f' let b={name}(unit_bytes(min_items(max_items(bytes_budget(builder(),{budget}),{desired}),{minimum}),{unit}))',f' assert build(downscale(b,{level}u8),Draws{{maximum:{m},minimum:{n}}})==.Ok(Policy{{mode:.{field},maximum:{v[1]},minimum_items:{v[2]}}})','}'];rows.append({'input':['builder',*g],'policy':v})
 return '\n'.join(out)+'\n',{'storage_cases':len(cases),'policy_cases':len(gen),'per_storage_case_policies':25,'cases':rows,'explicit_model_layout':True,'random_draws_injected_only':True}

if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--work',type=Path,required=True);a.add_argument('--rustc',type=Path,required=True);a.add_argument('--record',action='store_true');o=a.parse_args();x=compile_ref(o.work,o.rustc);fixtures,receipt=generate(x);receipt['reference']=json.loads((o.work/'pins.json').read_text());js=json.dumps(receipt,indent=2)+'\n'
 if o.record:(D/'reference_tests.blood').write_text(fixtures);(D/'REFERENCE.json').write_text(js)
 else:
  assert (D/'reference_tests.blood').read_text()==fixtures
  old=json.loads((D/'REFERENCE.json').read_text());old['reference'].pop('reference_binary_sha256');receipt['reference'].pop('reference_binary_sha256');assert old==receipt
 print('Compiled exact original Rust: 27 storage plans / 675 policies +84 generic policies. All fixture outputs exact.')
