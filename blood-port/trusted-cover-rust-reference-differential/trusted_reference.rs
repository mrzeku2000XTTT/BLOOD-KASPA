// Additional complete known archive adapters for original trusted-data
// cover methods; no constructor for actual current history.
use std::collections::hash_map::Entry;
use processes::{difficulty::SampledDifficultyManager,past_median_time::SampledPastMedianTimeManager};
pub mod errors{pub use crate::RuleError;}
#[derive(Clone)]pub struct GenesisBlock{hash:Hash,bits:u32,timestamp:u64}
pub trait DaaStoreReader{}impl DaaStoreReader for DbHeadersStore{}
include!("heap_selected.rs");
#[derive(Clone)]struct Cache(Arc<RwLock<HashMap<Hash,Arc<BlockWindowHeap>>>>);
impl Cache{fn new()->Self{Self(Arc::new(RwLock::new(HashMap::new())))}}
impl BlockWindowCacheReader for Cache{fn get(&self,h:&Hash)->Option<Arc<BlockWindowHeap>>{self.0.read().get(h).cloned()}}
impl BlockWindowCacheWriter for Cache{fn insert(&self,h:Hash,w:Arc<BlockWindowHeap>){self.0.write().insert(h,w);}}
include!("window_selected.rs");
impl<T:GhostdagStoreReader,U:BlockWindowCacheReader+BlockWindowCacheWriter,V:HeaderStoreReader,W:DaaStoreReader> SampledWindowManager<T,U,V,W>{
 fn run_row(&self,g:&GhostdagData)->Result<(DaaWindow,u32,u64,Arc<BlockWindowHeap>),RuleError>{
  let d=self.block_daa_window(g)?;let b=self.difficulty_manager.calculate_difficulty_bits(&d.window,g);let(p,pw)=self.calc_past_median_time(g)?;
  if g.selected_parent!=self.genesis_hash{let(a,nd)=self.difficulty_manager.calc_daa_score_and_mergeset_non_daa_blocks(g,self.ghostdag_store.deref());assert_eq!(a,d.daa_score);assert_eq!(nd,d.mergeset_non_daa)}
  Ok((d,b,p,pw))
 }
}
type WM=SampledWindowManager<DbGhostdagStore,Cache,DbHeadersStore,DbHeadersStore>;
trait ReachabilityStoreReader{fn get_parent(&self,h:Hash)->StoreResult<Hash>;}
impl ReachabilityStoreReader for DbReachabilityStore{fn get_parent(&self,h:Hash)->StoreResult<Hash>{self.parent(h)}}
include!("backward_selected.rs");
#[derive(Debug)]enum TraversalError{ReachedMaxTraversalAllowed(u64,u64)}
type TraversalResult<T>=Result<T,TraversalError>;
struct Traversal{relations_store:DbRelationsStore,reachability_service:MTReachabilityService<DbReachabilityStore>}
include!("traversal_selected.rs");
type GD=GhostdagManager<DbGhostdagStore,DbRelationsStore,MTReachabilityService<DbReachabilityStore>,DbHeadersStore>;
struct TrustedReference{
 traversal_manager:Traversal,ghostdag_manager:GD,ghostdag_store:Arc<DbGhostdagStore>,
 window_manager:WM,headers_store:Arc<DbHeadersStore>,relations_store:RwLock<DbRelationsStore>,
 reachability_service:MTReachabilityService<DbReachabilityStore>,genesis_hash:Hash,ghostdag_k:KType,finality_depth:u64,
}
include!("seq_threshold.rs");
include!("trusted_selected.rs");
fn collect_ordered(w:&BlockWindowHeap,ix:&BlockHashMap<u64>)->Vec<u64>{
 let mut v:Vec<_>=w.iter().map(|x|x.0.clone()).collect();v.sort();v.iter().map(|x|ix[&x.hash]).collect()
}
fn emit_hashes(w:&mut Vec<u8>,v:&[Hash],ix:&BlockHashMap<u64>){list(w,v.iter().map(|x|ord(*x,ix)))}
fn emit_metadata(w:&mut Vec<u8>,g:&ExternalGhostdagData){
 le(w,g.blue_score);w.extend(g.blue_work.to_be_bytes());w.extend(g.selected_parent.0);
 le(w,g.mergeset_blues.len()as u64);for h in &g.mergeset_blues{w.extend(h.0)}
 le(w,g.mergeset_reds.len()as u64);for h in &g.mergeset_reds{w.extend(h.0)}
 let mut sizes:Vec<_>=g.blues_anticone_sizes.iter().collect();sizes.sort_by_key(|(h,_)|**h);
 le(w,sizes.len()as u64);for(h,z)in sizes{w.extend(h.0);le(w,*z as u64)}
}
fn report_case(r:&TrustedReference,point:Hash,relay:Hash,ix:&BlockHashMap<u64>,out:&mut Vec<u8>){
 let d=r.calculate_pruning_point_anticone_and_trusted_data(point,[relay].into_iter());
 assert_eq!(d.anticone[0],point);assert_eq!(r.headers_store.get_header(relay).unwrap().pruning_point,point);
 // Diagnostic re-run of exact primitive cover/legacy/PMT functions.
 let mut dc=HashSet::new();let mut lg=HashSet::new();let mut windows=Vec::new();
 for h in d.anticone.iter().copied(){
  let g=r.ghostdag_store.get_data(h).unwrap();let(w,_,p,pw)=r.window_manager.run_row(&g).unwrap();
  let cover=r.window_manager.consecutive_cover_for_window(g,&w.window);
  for x in cover.iter().copied(){dc.insert(x);}
  for x in r.get_ghostdag_chain_k_depth(h,r.ghostdag_k){lg.insert(x);}
  windows.push((h,p,collect_ordered(&w.window,ix),collect_ordered(&pw,ix),cover));
 }
 let mut roster=d.daa_window_blocks;roster.sort_by_key(|x|ix[&x.header.hash]);let mut legacy=d.ghostdag_blocks;legacy.sort_by_key(|x|ix[&x.hash]);
 let retained:HashSet<Hash>=roster.iter().map(|x|x.header.hash).collect();let seen_legacy:HashSet<Hash>=legacy.iter().map(|x|x.hash).collect();assert_eq!(seen_legacy,lg);
 let minimum=dc.iter().chain(lg.iter()).map(|h|r.headers_store.get_header(*h).unwrap().blue_work).min().unwrap();
 let selected=r.headers_store.get_header(point).unwrap().direct_parents()[0];let context_score=r.headers_store.get_blue_score(selected).unwrap();
 let mut cutoff=point;for h in r.reachability_service.default_backward_chain_iterator(point){cutoff=h;if !seq_commit_within_threshold(context_score,r.headers_store.get_blue_score(h).unwrap(),r.finality_depth){break}}
 le(out,ix[&point]);le(out,ix[&relay]);le(out,ix[&relay]+1);le(out,r.headers_store.get_blue_score(relay).unwrap()+1);le(out,ix[&cutoff]);out.extend(minimum.to_be_bytes());
 emit_hashes(out,&d.anticone,ix);
 let mut dcr:Vec<_>=dc.iter().map(|x|ix[x]).collect();dcr.sort();list(out,dcr);
 let mut lgr:Vec<_>=lg.iter().map(|x|ix[x]).collect();lgr.sort();list(out,lgr);
 list(out,roster.iter().map(|x|ix[&x.header.hash]));
 emit_hashes(out,&d.header_only_chain_segment,ix);
 le(out,windows.len()as u64);
 for(h,p,dw,pw,cv)in windows{
  le(out,ix[&h]);le(out,p);list(out,dw);list(out,pw.clone());
  let mut cv:Vec<_>=cv.iter().map(|x|ix[x]).collect();cv.sort();list(out,cv);
  let missing=pw.into_iter().filter(|i|!retained.iter().any(|k|ix[k]==*i));list(out,missing);
 }
 // Actual original TrustedHeader sparse map output, sorted by source row
 // and raw hash only to normalize unspecified HashMap iteration order.
 le(out,roster.len()as u64);
 for t in &roster{le(out,ix[&t.header.hash]);out.extend(t.header.hash.0);emit_metadata(out,&t.ghostdag)}
 // Verify legacy metadata is byte-identical to corresponding retained
 // trusted GHOSTDAG records from the original method.
 for l in &legacy{let t=roster.iter().find(|x|x.header.hash==l.hash).unwrap();let mut a=vec![];let mut b=vec![];emit_metadata(&mut a,&l.ghostdag);emit_metadata(&mut b,&t.ghostdag);assert_eq!(a,b)}
 println!("original trusted-data point={} relay={} owners={} retained={} tail={}",ix[&point],ix[&relay],d.anticone.len(),roster.len(),d.header_only_chain_segment.len());
}
fn main(){
 let args:Vec<_>=std::env::args().collect();assert_eq!(args.len(),3);let t=std::fs::read_to_string(&args[1]).unwrap();let out=Path::new(&args[2]);let mut it=t.split_whitespace();
 assert_eq!(it.next(),Some("KBTCIRS1"));let n=num(&mut it);assert_eq!(n,1053);
 let db=Arc::new(DB);let cp=CachePolicy::Count(32);let hdr=Arc::new(DbHeadersStore::new(db.clone(),cp,cp));let mut keys=Vec::new();let mut hs=Vec::new();
 for i in 0..n{
  let id=Hash(behex(it.next().unwrap()));keys.push(id);let score=num(&mut it);let work=Uint192::from_be_bytes(behex(it.next().unwrap()));let bits=num(&mut it)as u32;let ts=num(&mut it);let daa=num(&mut it);let level=num(&mut it)as u8;let point=num(&mut it);let count=num(&mut it);assert!(count<=255);
  let mut parents=Vec::new();for _ in 0..count{let p=vecn(&mut it,n);assert!(p.iter().all(|x|*x<i));parents.push(ids(&p,&keys))}
  let pp=if point==n{blockhash::NONE}else{keys[point as usize]};
  let h=Arc::new(Header{hash:id,blue_score:score,blue_work:work,bits,timestamp:ts,daa_score:daa,parents_by_level:ParentLevels(parents),measured_level:level,pruning_point:pp});
  hs.push(h)
 }
 assert!(it.next().is_none());let ix:BlockHashMap<u64>=keys.iter().copied().enumerate().map(|(i,h)|(h,i as u64)).collect();
 let genesis=keys[0];let gen_cfg=GenesisBlock{hash:genesis,bits:hs[0].bits,timestamp:hs[0].timestamp};
 let mut rs=DbRelationsStore::new(db.clone(),0,cp,cp);let reach_store=Arc::new(RwLock::new(DbReachabilityStore::empty()));reachability::init(&mut reach_store.write()).unwrap();
 let reach=MTReachabilityService::new(reach_store.clone());let gd=Arc::new(DbGhostdagStore::new(db.clone(),0,cp,cp));
 let mgr=GD::new(genesis,20,gd.clone(),rs.clone(),hdr.clone(),reach.clone());
 let dc=Cache::new();let pc=Cache::new();let max=Uint256::from_be_bytes({let mut v=[255;32];v[0]=127;v});
 let wm=WM::new(&gen_cfg,gd.clone(),hdr.clone(),hdr.clone(),Arc::new(dc.clone()),Arc::new(pc.clone()),max,1000,32,16,2,27,10);
 rs.insert(ORIGIN,Arc::new(vec![])).unwrap();gd.insert(ORIGIN,mgr.origin_ghostdag_data()).unwrap();
 hdr.insert(genesis,hs[0].clone(),hs[0].measured_level).unwrap();gd.insert(genesis,Arc::new(mgr.genesis_ghostdag_data())).unwrap();rs.insert(genesis,Arc::new(vec![ORIGIN])).unwrap();
 reachability::add_block(&mut reach_store.write(),genesis,ORIGIN,&mut [].into_iter()).unwrap();
 dc.insert(genesis,Arc::new(BlockWindowHeap::new()));pc.insert(genesis,Arc::new(BlockWindowHeap::new()));
 let r=TrustedReference{traversal_manager:Traversal{relations_store:rs.clone(),reachability_service:reach.clone()},ghostdag_manager:mgr.clone(),ghostdag_store:gd.clone(),window_manager:wm,
 headers_store:hdr.clone(),relations_store:RwLock::new(rs.clone()),reachability_service:reach.clone(),genesis_hash:genesis,ghostdag_k:20,finality_depth:200};
 let mut rows=b"KBTCROW1".to_vec();le(&mut rows,n-1);let mut report=b"KBTCRPT1".to_vec();le(&mut report,2);
 for i in 1..n as usize{
  let h=hs[i].clone();let ps=h.direct_parents();assert!(!ps.is_empty());let g=Arc::new(mgr.ghostdag_with_checked_parents(ps).unwrap());
  assert_eq!((g.blue_score,g.blue_work,g.selected_parent),(h.blue_score,h.blue_work,ps[0]));
  // Original window reconstruction reads only predecessor/current GD
  // and caches. Exact original current bits/DAA must match declared header.
  let (dw,b,pmt,pw)=r.window_manager.run_row(&g).unwrap();assert_eq!((b,dw.daa_score),(h.bits,h.daa_score));assert!(pmt<h.timestamp);
  let d=collect_ordered(&dw.window,&ix);let p=collect_ordered(&pw,&ix);
  le(&mut rows,i as u64);le(&mut rows,b as u64);le(&mut rows,dw.daa_score);le(&mut rows,pmt);list(&mut rows,d);list(&mut rows,p);
  hdr.insert(h.hash,h.clone(),h.measured_level).unwrap();gd.insert(h.hash,g.clone()).unwrap();rs.insert(h.hash,Arc::new(ps.to_vec())).unwrap();
  let mut lm=g.unordered_mergeset_without_selected_parent();reachability::add_block(&mut reach_store.write(),h.hash,g.selected_parent,&mut lm).unwrap();
  dc.insert(h.hash,dw.window);pc.insert(h.hash,pw);
  if i==657||i==1052{let point=if i==657{206}else{602};assert!(reach.is_chain_ancestor_of(keys[point],h.hash));assert!(h.blue_score+1>=hs[point].blue_score+450);
   assert!(r.traversal_manager.anticone(keys[point],[h.hash].into_iter(),Some(0)).is_err());
   report_case(&r,keys[point],h.hash,&ix,&mut report);
  }
 }
 std::fs::write(out.join("rows.bin"),rows).unwrap();std::fs::write(out.join("report.bin"),report).unwrap();
 println!("original trusted-data methods completed ordinary_rows={} archive_cases=2 bounded traversal refusals=2",n-1);
}
