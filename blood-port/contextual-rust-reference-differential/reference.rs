// Actual independently compiled original Rust contextual methods.
// Std-only complete archive test adapters (not node persistence/authority).
#![allow(dead_code,unused_imports)]
#![feature(let_chains,unsigned_is_multiple_of)]
extern crate self as kaspa_consensus_core;
extern crate self as kaspa_hashes;
extern crate self as kaspa_math;
extern crate self as itertools;
use std::{collections::{HashMap,HashSet,BinaryHeap,VecDeque},sync::{Arc,RwLock},cell::{OnceCell,RefCell},ops::{Deref,DerefMut},cmp::{Ordering,Reverse,max},iter::once,path::Path};
#[derive(Clone,Copy,Default,Hash,Eq,PartialEq,Ord,PartialOrd,Debug)]pub struct Hash(pub [u8;32]);
impl std::fmt::Display for Hash{fn fmt(&self,f:&mut std::fmt::Formatter<'_>)->std::fmt::Result{for x in self.0{write!(f,"{:02x}",x)?};Ok(())}}
pub mod uint{#[derive(Debug,Copy,Clone,Eq,PartialEq)]pub struct TryFromIntError;}
include!("uint_selected.rs");
pub type BlueWorkType=Uint192;pub type BlockLevel=u8;pub const MAX_WORK_LEVEL:BlockLevel=128;
pub type KType=u16;pub type BlockHashSet=HashSet<Hash>;pub type BlockHashMap<T>=HashMap<Hash,T>;pub type HashKTypeMap=Arc<BlockHashMap<KType>>;
pub trait HashMapCustomHasher{}
pub mod blockhash{
 use super::*;pub const ORIGIN:Hash=Hash([0xfe;32]);pub const NONE:Hash=Hash([0;32]);
 pub type BlockHashes=Arc<Vec<Hash>>;
 pub trait BlockHashExtensions{fn is_none(&self)->bool;fn is_origin(&self)->bool;}
 impl BlockHashExtensions for Hash{fn is_none(&self)->bool{*self==NONE}fn is_origin(&self)->bool{*self==ORIGIN}}
}
pub use blockhash::{BlockHashes,BlockHashExtensions,ORIGIN};
// Semantic substitutes for itertools' ordering operations; tested keys are
// distinct, so position-minmax ties cannot be ambiguous on valid windows.
pub enum EitherOrBoth<A,B>{Left(A),Right(B),Both(A,B)}
pub struct MinMax(Option<(usize,usize)>);impl MinMax{fn into_option(self)->Option<(usize,usize)>{self.0}}
pub trait Itertools:Iterator+Sized{
 fn position_minmax(self)->MinMax where Self::Item:Ord+Clone{
  let mut it=self.enumerate();let Some((j,x))=it.next()else{return MinMax(None)};
  let(mut min,mut max)=(x.clone(),x);let(mut mi,mut ma)=(j,j);
  for(i,y)in it{if y<min{min=y.clone();mi=i};if y>=max{max=y;ma=i}}
  MinMax(Some((mi,ma)))
 }
 fn merge_join_by<J,F>(self,b:J,mut cmp:F)->std::vec::IntoIter<EitherOrBoth<Self::Item,J::Item>>
 where J:IntoIterator,F:FnMut(&Self::Item,&J::Item)->Ordering{
  let mut a=self.peekable();let mut b=b.into_iter().peekable();let mut r=Vec::new();
  loop{match(a.peek(),b.peek()){
   (Some(x),Some(y))=>match cmp(x,y){Ordering::Less=>r.push(EitherOrBoth::Left(a.next().unwrap())),Ordering::Greater=>r.push(EitherOrBoth::Right(b.next().unwrap())),Ordering::Equal=>r.push(EitherOrBoth::Both(a.next().unwrap(),b.next().unwrap()))},
   (Some(_),None)=>{r.extend(a.map(EitherOrBoth::Left));break},(None,Some(_))=>{r.extend(b.map(EitherOrBoth::Right));break},(None,None)=>break
  }}r.into_iter()
 }
}
impl<I:Iterator> Itertools for I{}
// Equivalent lazy value adapter used by exact original cache-hit optimization.
struct Lazy<T,F:FnOnce()->T>{value:OnceCell<T>,init:RefCell<Option<F>>}
impl<T,F:FnOnce()->T> Lazy<T,F>{fn new(f:F)->Self{Self{value:OnceCell::new(),init:RefCell::new(Some(f))}}fn into_value(self)->Result<T,F>{match self.value.into_inner(){Some(v)=>Ok(v),None=>Err(self.init.into_inner().unwrap())}}}
impl<T,F:FnOnce()->T>Deref for Lazy<T,F>{type Target=T;fn deref(&self)->&T{self.value.get_or_init(||(self.init.borrow_mut().take().unwrap())())}}
impl<T,F:FnOnce()->T>DerefMut for Lazy<T,F>{fn deref_mut(&mut self)->&mut T{if self.value.get().is_none(){let v=(self.init.get_mut().take().unwrap())();self.value.set(v).ok().unwrap()};self.value.get_mut().unwrap()}}

#[derive(Debug,Clone,Copy)]pub struct StoreError;
pub mod errors{#[derive(Debug,Eq,PartialEq)]pub enum RuleError{InsufficientDaaWindowSize(usize)}}
use errors::RuleError;
pub mod config{pub mod genesis{use super::super::*;pub struct GenesisBlock{pub hash:Hash,pub bits:u32,pub timestamp:u64}}}
use config::genesis::GenesisBlock;
pub mod model{
 pub mod stores{
  use super::super::*;
  pub mod ghostdag{
   use super::*;use crate::processes::ghostdag::ordering::SortableBlock;use crate::EitherOrBoth::{Both,Left,Right};
   include!("ghostdag_selected.rs");
   pub trait GhostdagStoreReader{
    fn get_blue_score(&self,h:Hash)->Result<u64,StoreError>;fn get_blue_work(&self,h:Hash)->Result<BlueWorkType,StoreError>;
    fn get_selected_parent(&self,h:Hash)->Result<Hash,StoreError>;fn get_data(&self,h:Hash)->Result<Arc<GhostdagData>,StoreError>;
    fn get_compact_data(&self,h:Hash)->Result<CompactGhostdagData,StoreError>;
   }
  }
  pub mod headers{
   use super::*;#[derive(Clone)]pub struct Header{pub hash:Hash,pub timestamp:u64,pub bits:u32,pub score:u64,pub work:BlueWorkType,pub daa:u64,pub pruning_point:Hash,pub parents:Vec<Hash>}
   #[derive(Clone,Copy)]pub struct CompactHeaderData{pub timestamp:u64,pub bits:u32}
   pub trait HeaderStoreReader{
    fn get_header(&self,h:Hash)->Result<Arc<Header>,StoreError>;
    fn get_compact_header_data(&self,h:Hash)->Result<CompactHeaderData,StoreError>;
    fn get_bits(&self,h:Hash)->Result<u32,StoreError>;fn get_daa_score(&self,h:Hash)->Result<u64,StoreError>;
    fn get_timestamp(&self,h:Hash)->Result<u64,StoreError>;fn get_blue_score(&self,h:Hash)->Result<u64,StoreError>;
   }
  }
  pub mod block_window_cache{use super::*;use crate::processes::ghostdag::ordering::SortableBlock;include!("heap_selected.rs");}
  pub mod daa{pub trait DaaStoreReader{}}
  pub mod depth{use super::*;pub trait DepthStoreReader{fn merge_depth_root(&self,h:Hash)->Result<Hash,StoreError>;fn finality_point(&self,h:Hash)->Result<Hash,StoreError>;}}
  pub mod reachability{use crate::model::services::reachability::ReachabilityService;pub trait ReachabilityStoreReader:ReachabilityService+Clone+crate::ChainWalk{}}
 }
 pub mod services{pub mod reachability{
  use crate::{Hash,blockhash};
  use crate::model::stores::reachability::ReachabilityStoreReader;
  pub trait ReachabilityService{fn is_chain_ancestor_of(&self,a:Hash,b:Hash)->bool;}
  #[derive(Clone)]pub struct MTReachabilityService<T:ReachabilityStoreReader>{store:T}
  impl<T:ReachabilityStoreReader+crate::ChainWalk> MTReachabilityService<T>{
   pub fn new(store:T)->Self{Self{store}}
   pub fn forward_chain_iterator(&self,from:Hash,to:Hash,inclusive:bool)->impl Iterator<Item=Hash>{
    let mut v=self.store.walk(from,to);if !inclusive{v.pop();}v.into_iter()
   }
  }
  impl<T:ReachabilityStoreReader> ReachabilityService for MTReachabilityService<T>{fn is_chain_ancestor_of(&self,a:Hash,b:Hash)->bool{self.store.is_chain_ancestor_of(a,b)}}
 }}
}
pub mod processes{
 pub mod ghostdag{pub mod ordering{use super::super::super::*;include!("ordering_selected.rs");}}
 pub mod difficulty{use super::super::*;use model::stores::{ghostdag::{GhostdagData,GhostdagStoreReader},headers::HeaderStoreReader,block_window_cache::BlockWindowHeap};use processes::ghostdag::ordering::SortableBlock;include!("difficulty_selected.rs");}
 pub mod past_median_time{include!("past_median_time.rs");}
 // Whole original exact depth file expects generic reachability store
 // supporting selected-chain walks; adapter trait has that capability.
 pub mod block_depth{include!("block_depth.rs");}
 pub mod window{
  use super::super::*;use model::stores::{ghostdag::{GhostdagData,GhostdagStoreReader},headers::HeaderStoreReader,block_window_cache::{BlockWindowHeap,BlockWindowCacheReader,BlockWindowCacheWriter},daa::DaaStoreReader};
  use processes::{difficulty::SampledDifficultyManager,past_median_time::SampledPastMedianTimeManager,ghostdag::ordering::SortableBlock};
  include!("window_selected.rs");
  impl<T:GhostdagStoreReader,U:BlockWindowCacheReader+BlockWindowCacheWriter,V:HeaderStoreReader,W:DaaStoreReader> SampledWindowManager<T,U,V,W>{
   pub fn run_row(&self,g:&GhostdagData)->Result<(DaaWindow,u32,u64,Arc<BlockWindowHeap>),RuleError>{
    let d=self.block_daa_window(g)?;let b=self.difficulty_manager.calculate_difficulty_bits(&d.window,g);let(p,pw)=self.calc_past_median_time(g)?;
    // Independent original alternate DAA method applies to ordinary
    // non-genesis contexts, not the genesis exclusion special case.
    if g.selected_parent!=self.genesis_hash{let(a,nd)=self.difficulty_manager.calc_daa_score_and_mergeset_non_daa_blocks(g,self.ghostdag_store.deref());assert_eq!(a,d.daa_score);assert_eq!(nd,d.mergeset_non_daa)}
    Ok((d,b,p,pw))
   }
  }
 }
}
use processes::{ghostdag::ordering::SortableBlock,difficulty::{SampledDifficultyManager,calc_work},past_median_time::SampledPastMedianTimeManager,block_depth::BlockDepthManager,window::SampledWindowManager};
use model::stores::{ghostdag::{GhostdagData,CompactGhostdagData,GhostdagStoreReader},headers::{Header,CompactHeaderData,HeaderStoreReader},depth::DepthStoreReader,block_window_cache::{BlockWindowHeap,BlockWindowCacheReader,BlockWindowCacheWriter},reachability::ReachabilityStoreReader,daa::DaaStoreReader};
use model::services::reachability::{ReachabilityService,MTReachabilityService};
pub trait ChainWalk{fn walk(&self,from:Hash,to:Hash)->Vec<Hash>;}
#[derive(Clone)]struct Store(Arc<RwLock<Data>>);
struct Data{headers:HashMap<Hash,Arc<Header>>,gd:HashMap<Hash,Arc<GhostdagData>>,depth:HashMap<Hash,(Hash,Hash)>,samples:HashMap<Hash,Hash>,history:Vec<Hash>}
impl Store{
 fn get_blue_score(&self,h:Hash)->Result<u64,StoreError>{let a=GhostdagStoreReader::get_blue_score(self,h)?;let b=HeaderStoreReader::get_blue_score(self,h)?;assert_eq!(a,b);Ok(a)}
 fn new()->Self{Self(Arc::new(RwLock::new(Data{headers:HashMap::new(),gd:HashMap::new(),depth:HashMap::new(),samples:HashMap::new(),history:vec![]})))}
 fn add(&self,h:Header,g:GhostdagData){let mut s=self.0.write().unwrap();let id=h.hash;assert!(s.headers.insert(id,Arc::new(h)).is_none());assert!(s.gd.insert(id,Arc::new(g)).is_none());}
 fn put_depth(&self,h:Hash,m:Hash,f:Hash){self.0.write().unwrap().depth.insert(h,(m,f));}
 fn put_sample(&self,h:Hash,sample:Hash)->Result<(),StoreError>{let mut s=self.0.write().unwrap();if let Some(x)=s.samples.get(&h){if *x!=sample{return Err(StoreError)};return Ok(())};s.samples.insert(h,sample);Ok(())}
 fn replace_history(&self,h:Vec<Hash>){self.0.write().unwrap().history=h}
}
impl GhostdagStoreReader for Store{
 fn get_blue_score(&self,h:Hash)->Result<u64,StoreError>{Ok(self.get_data(h)?.blue_score)}
 fn get_blue_work(&self,h:Hash)->Result<BlueWorkType,StoreError>{Ok(self.get_data(h)?.blue_work)}
 fn get_selected_parent(&self,h:Hash)->Result<Hash,StoreError>{Ok(self.get_data(h)?.selected_parent)}
 fn get_data(&self,h:Hash)->Result<Arc<GhostdagData>,StoreError>{self.0.read().unwrap().gd.get(&h).cloned().ok_or(StoreError)}
 fn get_compact_data(&self,h:Hash)->Result<CompactGhostdagData,StoreError>{let g=self.get_data(h)?;Ok(CompactGhostdagData{blue_score:g.blue_score,blue_work:g.blue_work,selected_parent:g.selected_parent})}
}
impl HeaderStoreReader for Store{
 fn get_header(&self,h:Hash)->Result<Arc<Header>,StoreError>{self.0.read().unwrap().headers.get(&h).cloned().ok_or(StoreError)}
 fn get_compact_header_data(&self,h:Hash)->Result<CompactHeaderData,StoreError>{let h=self.get_header(h)?;Ok(CompactHeaderData{timestamp:h.timestamp,bits:h.bits})}
 fn get_bits(&self,h:Hash)->Result<u32,StoreError>{Ok(self.get_header(h)?.bits)}
 fn get_daa_score(&self,h:Hash)->Result<u64,StoreError>{Ok(self.get_header(h)?.daa)}
 fn get_timestamp(&self,h:Hash)->Result<u64,StoreError>{Ok(self.get_header(h)?.timestamp)}
 fn get_blue_score(&self,h:Hash)->Result<u64,StoreError>{Ok(self.get_header(h)?.score)}
}
impl DepthStoreReader for Store{
 fn merge_depth_root(&self,h:Hash)->Result<Hash,StoreError>{Ok(self.0.read().unwrap().depth.get(&h).ok_or(StoreError)?.0)}
 fn finality_point(&self,h:Hash)->Result<Hash,StoreError>{Ok(self.0.read().unwrap().depth.get(&h).ok_or(StoreError)?.1)}
}
impl DaaStoreReader for Store{}
impl ReachabilityStoreReader for Store{}
impl ReachabilityService for Store{
 fn is_chain_ancestor_of(&self,a:Hash,b:Hash)->bool{let d=self.0.read().unwrap();let mut c=b;for _ in 0..d.gd.len()+1{if c==a{return true}if c==ORIGIN{return false}if let Some(g)=d.gd.get(&c){c=g.selected_parent}else{return false}}false}
}
impl ChainWalk for Store{
 fn walk(&self,from:Hash,to:Hash)->Vec<Hash>{let d=self.0.read().unwrap();let mut c=to;let mut rev=vec![];for _ in 0..d.gd.len()+1{rev.push(c);if c==from{rev.reverse();return rev}assert_ne!(c,ORIGIN);c=d.gd[&c].selected_parent}panic!("unknown selected chain")}
}
#[derive(Clone)]struct Cache(Arc<RwLock<HashMap<Hash,Arc<BlockWindowHeap>>>>);
impl Cache{fn new()->Self{Self(Arc::new(RwLock::new(HashMap::new())))}}
impl BlockWindowCacheReader for Cache{fn get(&self,h:&Hash)->Option<Arc<BlockWindowHeap>>{self.0.read().unwrap().get(h).cloned()}}
impl BlockWindowCacheWriter for Cache{fn insert(&self,h:Hash,w:Arc<BlockWindowHeap>){self.0.write().unwrap().insert(h,w);}}
type WM=SampledWindowManager<Store,Cache,Store,Store>;
type Depth=BlockDepthManager<Store,Store,Store,Store>;
struct PS(Store);impl PS{fn pruning_sample_from_pov(&self,h:Hash)->Result<Hash,StoreError>{self.0.0.read().unwrap().samples.get(&h).copied().ok_or(StoreError)}fn insert(&self,h:Hash,sample:Hash)->Result<(),StoreError>{self.0.put_sample(h,sample)}}
struct PPS(Store);impl PPS{fn get(&self,i:u64)->Result<Hash,StoreError>{self.0.0.read().unwrap().history.get(i as usize).copied().ok_or(StoreError)}}
trait Idempotent{fn idempotent(self)->Self;}impl Idempotent for Result<(),StoreError>{fn idempotent(self)->Self{self}}
#[derive(Debug,Eq,PartialEq)]enum PruningImportError{WrongHeaderPruningPoint(Hash,Hash),MissingPointedPruningPoint,WrongPointedPruningPoint,UnpointedPruningPoint}
type PruningImportResult<T>=Result<T,PruningImportError>;
struct PruningReference{
 pruning_depth:u64,finality_depth:u64,genesis_hash:Hash,reachability_service:MTReachabilityService<Store>,
 ghostdag_store:Store,headers_store:Store,pruning_samples_store:PS,past_pruning_points_store:PPS,pruning_samples_steps:u64
}
include!("pruning_selected.rs");
include!("pow_level.rs");
fn behex<const N:usize>(s:&str)->[u8;N]{assert_eq!(s.len(),N*2);let mut a=[0u8;N];for i in 0..N{a[i]=u8::from_str_radix(&s[2*i..2*i+2],16).unwrap()}a}
fn num(it:&mut std::str::SplitWhitespace<'_>)->u64{it.next().unwrap().parse().unwrap()}
fn vecn(it:&mut std::str::SplitWhitespace<'_>,max:u64)->Vec<u64>{let c=num(it);assert!(c<=max);(0..c).map(|_|num(it)).collect()}
fn ids(v:&[u64],keys:&[Hash])->Vec<Hash>{v.iter().map(|x|keys[*x as usize]).collect()}
fn ord(h:Hash,ix:&HashMap<Hash,u64>,n:u64)->u64{if h==ORIGIN||h==blockhash::NONE{n}else{ix[&h]}}
fn le(w:&mut Vec<u8>,x:u64){w.extend(x.to_le_bytes())}
fn list(w:&mut Vec<u8>,x:&[u64]){le(w,x.len()as u64);for h in x{le(w,*h)}}
fn window_rows(heap:&BlockWindowHeap,ix:&HashMap<Hash,u64>)->Vec<u64>{
 let mut v:Vec<_>=heap.iter().map(|q|q.0.clone()).collect();v.sort();v.iter().map(|q|ix[&q.hash]).collect()
}
fn make_wm(s:&Store,g:&GenesisBlock,dc:Cache,pc:Cache,cur:bool)->WM{
 let a=Arc::new(s.clone());let max=Uint256::from_be_bytes({let mut v=[255;32];v[0]=127;v});
 if cur{WM::new(g,a.clone(),a.clone(),a,Arc::new(dc),Arc::new(pc),max,100,661,150,40,27,100)}
 else{WM::new(g,a.clone(),a.clone(),a,Arc::new(dc),Arc::new(pc),max,1000,32,16,2,27,10)}
}
fn virtual_raw_depth(depth:&Depth,reach:&MTReachabilityService<Store>,g:&GhostdagData,point:Hash)->Hash{
 // Same upstream virtual_finality_point expression extracted separately
 // in earlier actual compiled Rust virtual differential. This fixture uses
 // that prior body unchanged in the generated virtual_finality_ref.rs.
 VirtualFinality{depth_manager:depth,reachability_service:reach}.virtual_finality_point(g,point)
}
struct VirtualFinality<'a>{depth_manager:&'a Depth,reachability_service:&'a MTReachabilityService<Store>}
include!("virtual_finality_ref.rs");
fn main(){
 let args:Vec<_>=std::env::args().collect();assert_eq!(args.len(),3);let text=std::fs::read_to_string(&args[1]).unwrap();let out=Path::new(&args[2]);let mut it=text.split_whitespace();
 assert_eq!(it.next(),Some("KBCDIF01"));let n=num(&mut it);assert_eq!(n,5001);
 // Parse exact original canonical metadata and previously verified GHOSTDAG
 // color lists; no expected DAA/PMT windows are supplied to Rust.
 struct Input{h:Header,sp:u64,blue:Vec<u64>,red:Vec<u64>,pp:u64,direct:Vec<u64>}
 let mut keys=Vec::new();let mut inp=Vec::new();
 for row in 0..n{
  let hash=Hash(behex(it.next().unwrap()));keys.push(hash);let bits=num(&mut it)as u32;let ts=num(&mut it);let bs=num(&mut it);let work=Uint192::from_be_bytes(behex(it.next().unwrap()));let daa=num(&mut it);let pp=num(&mut it);let sp=num(&mut it);let direct=vecn(&mut it,n);let blue=vecn(&mut it,n);let red=vecn(&mut it,n);
  assert!(direct.iter().chain(blue.iter()).chain(red.iter()).all(|r|*r<row));
  let pruning_point=if pp==n{blockhash::NONE}else{keys[pp as usize]};
  let h=Header{hash,timestamp:ts,bits,score:bs,work,daa,pruning_point,parents:ids(&direct,&keys)};
  inp.push(Input{h,sp,blue,red,pp,direct});
 }
 let ix:HashMap<Hash,u64>=keys.iter().copied().enumerate().map(|(i,h)|(h,i as u64)).collect();assert_eq!(ix.len(),n as usize);
 let genesis=keys[0];let gen_cfg=GenesisBlock{hash:genesis,bits:inp[0].h.bits,timestamp:inp[0].h.timestamp};
 let s=Store::new();
 for x in &inp{let sp=if x.sp==n{ORIGIN}else{keys[x.sp as usize]};
  s.add(x.h.clone(),GhostdagData{blue_score:x.h.score,blue_work:x.h.work,selected_parent:sp,mergeset_blues:Arc::new(ids(&x.blue,&keys)),mergeset_reds:Arc::new(ids(&x.red,&keys)),blues_anticone_sizes:Arc::new(HashMap::new())});
 }
 let dc=Cache::new();let pc=Cache::new();let wm=make_wm(&s,&gen_cfg,dc.clone(),pc.clone(),false);
 dc.insert(genesis,Arc::new(BlockWindowHeap::new()));pc.insert(genesis,Arc::new(BlockWindowHeap::new()));
 let reach=MTReachabilityService::new(s.clone());let depth=Depth::new(128,200,genesis,Arc::new(s.clone()),reach.clone(),Arc::new(s.clone()),Arc::new(s.clone()));
 let prune=PruningReference{pruning_depth:450,finality_depth:200,genesis_hash:genesis,reachability_service:reach.clone(),ghostdag_store:s.clone(),headers_store:s.clone(),pruning_samples_store:PS(s.clone()),past_pruning_points_store:PPS(s.clone()),pruning_samples_steps:450u64.div_ceil(200)};
 s.put_depth(genesis,ORIGIN,ORIGIN);s.put_sample(genesis,genesis).unwrap();
 let mut wire=b"KBCOUT01".to_vec();le(&mut wire,n);
 for row in 1..n as usize{
  let x=&inp[row];let g=s.get_data(x.h.hash).unwrap();
  let(d,b,p,pw)=wm.run_row(&g).unwrap();
  let a=window_rows(&d.window,&ix);let z=window_rows(&pw,&ix);
  let mut nd:Vec<u64>=d.mergeset_non_daa.iter().map(|h|ix[h]).collect();nd.sort();
  assert_eq!(b,x.h.bits);assert_eq!(d.daa_score,x.h.daa);assert!(p<x.h.timestamp);
  dc.insert(x.h.hash,d.window);pc.insert(x.h.hash,pw);
  let q=prune.expected_header_pruning_point(s.get_compact_data(x.h.hash).unwrap());
  assert_eq!(q.pruning_point,x.h.pruning_point);
  s.put_sample(x.h.hash,q.pruning_sample).unwrap();
  let point=if x.sp==0{genesis}else{inp[x.sp as usize].h.pruning_point};
  let mr=depth.calc_merge_depth_root(&g,point);let fp=depth.calc_finality_point(&g,point);s.put_depth(x.h.hash,mr,fp);
  for t in [row as u64,b as u64,d.daa_score,p,ord(q.pruning_sample,&ix,n),ord(q.pruning_point,&ix,n),ord(point,&ix,n),ord(mr,&ix,n),ord(fp,&ix,n)]{le(&mut wire,t)}
  list(&mut wire,&a);list(&mut wire,&z);list(&mut wire,&nd);
 }
 std::fs::write(out.join("archive.bin"),wire).unwrap();
 // Actual archive cache misses from complete retained source, no body replay.
 let miss_rows=vecn(&mut it,n);let mut w=b"KBCMISS1".to_vec();le(&mut w,miss_rows.len()as u64);
 for row in miss_rows{
  let no_cache=make_wm(&s,&gen_cfg,Cache::new(),Cache::new(),false);let g=s.get_data(keys[row as usize]).unwrap();
  let(d,bit,p,pw)=no_cache.run_row(&g).unwrap();let a=window_rows(&d.window,&ix);let z=window_rows(&pw,&ix);
  for t in [row,bit as u64,d.daa_score,p]{le(&mut w,t)}list(&mut w,&a);list(&mut w,&z)
 }
 std::fs::write(out.join("miss.bin"),w).unwrap();
 let changes=num(&mut it);let mut w=b"KBCPRUN1".to_vec();le(&mut w,changes);let mut history=vec![genesis];
 for _ in 0..changes{
  let row=num(&mut it);let old=num(&mut it);let point=num(&mut it);let current=s.get_compact_data(keys[row as usize]).unwrap();
  let adv=prune.next_pruning_points(current,keys[old as usize]);assert_eq!(adv,vec![keys[point as usize]]);assert_eq!(history.last().copied(),Some(keys[old as usize]));
  history.push(keys[point as usize]);s.replace_history(history.clone());
  let valid=prune.are_pruning_points_in_valid_chain(keys[point as usize],history.len()as u64-1,keys[row as usize]).is_ok();
  assert!(valid);let depthvalid=prune.is_valid_pruning_point(keys[point as usize],keys[row as usize]);assert!(depthvalid);
  le(&mut w,row);le(&mut w,old);le(&mut w,point);list(&mut w,&adv.iter().map(|h|ix[h]).collect::<Vec<_>>());w.push(valid as u8);w.push(depthvalid as u8);
 }
 // Real source identities but intentionally reordered past-point history.
 let badrow=num(&mut it);let badpoint=num(&mut it);let mut bad=history.clone();bad.swap(1,2);s.replace_history(bad);let refused=prune.are_pruning_points_in_valid_chain(keys[badpoint as usize],history.len()as u64-1,keys[badrow as usize]).is_err();assert!(refused);w.push(refused as u8);s.replace_history(history);
 std::fs::write(out.join("prune.bin"),w).unwrap();
 // Known complete archive model with singleton virtual descendant.
 let fc=num(&mut it);let mut w=b"KBCFIN01".to_vec();le(&mut w,fc);
 for _ in 0..fc{let tip=num(&mut it);let point=num(&mut it);let old=s.get_data(keys[tip as usize]).unwrap();let v=GhostdagData{blue_score:old.blue_score+1,blue_work:old.blue_work,selected_parent:keys[tip as usize],mergeset_blues:Arc::new(vec![keys[tip as usize]]),mergeset_reds:Arc::new(vec![]),blues_anticone_sizes:Arc::new(HashMap::new())};
  let vf=virtual_raw_depth(&depth,&reach,&v,keys[point as usize]);let vff=depth.calc_finality_point(&s.get_data(vf).unwrap(),keys[point as usize]);for q in [tip,point,ord(vf,&ix,n),ord(vff,&ix,n)]{le(&mut w,q)}
 }
 std::fs::write(out.join("finality.bin"),w).unwrap();
 // Actual previous measured fixed target PoW digest only: no nonce or mining.
 let cur=num(&mut it);let mut w=b"KBCCUR01".to_vec();le(&mut w,cur);
 for _ in 0..cur{let bits=num(&mut it)as u32;let pow=Uint256::from_le_bytes(behex(it.next().unwrap()));let target=Uint256::from_compact_target_bits(bits);let lv=calc_level_from_pow(pow,250);le(&mut w,bits as u64);w.extend(calc_work(bits).to_be_bytes());w.extend(target.to_be_bytes());w.push((pow<=target)as u8);w.push(lv);}
 std::fs::write(out.join("current.bin"),w).unwrap();
 // Synthetic current-rule sampled numeric windows, separate from actual.
 let tests=num(&mut it);let mut w=b"KBCSYN01".to_vec();le(&mut w,tests);let mut refused=0u64;
 for i in 0..tests{
  let size=num(&mut it);let pmtn=num(&mut it);let selected=num(&mut it);assert!(size<=661&&pmtn<=27&&selected<=1);
  let gg=Hash([0xdc;32]);let sp=if selected==0{gg}else{Hash([0xdd;32])};let ss=Store::new();
  let genesis_bits=0x1e7fffff;let parent_bits=num(&mut it)as u32;let parent_ts=num(&mut it);
  for h in [gg,sp]{if ss.has_header(h){continue}let b=if h==gg{genesis_bits}else{parent_bits};let hdr=Header{hash:h,timestamp:parent_ts,bits:b,score:0,work:0u64.into(),daa:0,pruning_point:gg,parents:vec![]};
   ss.add(hdr,GhostdagData{blue_score:0,blue_work:0u64.into(),selected_parent:ORIGIN,mergeset_blues:Arc::new(vec![]),mergeset_reds:Arc::new(vec![]),blues_anticone_sizes:Arc::new(HashMap::new())});}
  let arc=Arc::new(ss.clone());let max=Uint256::from_be_bytes({let mut v=[255;32];v[0]=127;v});
  let dm=SampledDifficultyManager::new(arc.clone(),arc.clone(),gg,genesis_bits,max,661,150,40,100);
  let pm=SampledPastMedianTimeManager::new(arc,parent_ts);
  let mut window=BlockWindowHeap::new();let mut pmt=BlockWindowHeap::new();
  for j in 0..size+pmtn{
   let hash=Hash(behex(it.next().unwrap()));let b=num(&mut it)as u32;let ts=num(&mut it);let bw=Uint192::from_be_bytes(behex(it.next().unwrap()));
   ss.add(Header{hash,timestamp:ts,bits:b,score:0,work:bw,daa:0,pruning_point:gg,parents:vec![]},GhostdagData{blue_score:0,blue_work:bw,selected_parent:ORIGIN,mergeset_blues:Arc::new(vec![]),mergeset_reds:Arc::new(vec![]),blues_anticone_sizes:Arc::new(HashMap::new())});
   let s=Reverse(SortableBlock::new(hash,bw));if j<size{window.push(s)}else{pmt.push(s)}
  }
  let g=GhostdagData{blue_score:0,blue_work:0u64.into(),selected_parent:sp,mergeset_blues:Arc::new(vec![]),mergeset_reds:Arc::new(vec![]),blues_anticone_sizes:Arc::new(HashMap::new())};
  // Actual original incomplete IBD-origin paths must refuse, not use a
  // numeric fallback. These are synthetic missing-history controls.
  if i==6{
   let gcfg=GenesisBlock{hash:gg,bits:genesis_bits,timestamp:parent_ts};
   let wm=make_wm(&ss,&gcfg,Cache::new(),Cache::new(),true);
   let og=GhostdagData{selected_parent:ORIGIN,..g.clone()};
   assert!(matches!(wm.run_row(&og),Err(RuleError::InsufficientDaaWindowSize(0))));refused+=1;
   assert!(matches!(wm.run_row(&g),Err(RuleError::InsufficientDaaWindowSize(0))));refused+=1;
  }
  let b=dm.calculate_difficulty_bits(&window,&g);let p=pm.calc_past_median_time(&pmt,sp).unwrap();for x in [i,b as u64,p]{le(&mut w,x)}
 }
 le(&mut w,refused);assert_eq!(refused,2);std::fs::write(out.join("synthetic.bin"),w).unwrap();
 assert!(it.next().is_none());println!("original Rust contextual methods completed archive={n}, current={cur}, synthetic={tests}");
}
impl Store{fn has_header(&self,h:Hash)->bool{self.0.read().unwrap().headers.contains_key(&h)}}
