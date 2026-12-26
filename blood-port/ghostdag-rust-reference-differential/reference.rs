// Test-only std adapters around exact independently compiled pinned upstream
// Rust algorithms. These are NOT the node's RocksDB/interval/PoW runtime.
#![allow(dead_code,unused_imports)]
#![feature(let_chains)]
extern crate alloc;
extern crate self as kaspa_consensus_core;
extern crate self as kaspa_hashes;
extern crate self as kaspa_utils;
use std::{collections::{HashMap,HashSet,VecDeque}, sync::{Arc,RwLock},cmp::Ordering,fmt,ops::Add,iter::Sum,path::Path};

#[derive(Clone,Copy,Default,Hash,Eq,PartialEq,Ord,PartialOrd,Debug)]
pub struct Hash(pub [u8;32]);
impl fmt::Display for Hash{fn fmt(&self,f:&mut fmt::Formatter<'_>)->fmt::Result{for x in self.0{write!(f,"{:02x}",x)?};Ok(())}}
impl From<u64> for Hash{fn from(x:u64)->Self{let mut h=[0;32];h[24..].copy_from_slice(&x.to_le_bytes());Self(h)}}
pub type KType=u16;
pub type BlockLevel=u8;
pub type BlockHashMap<V>=HashMap<Hash,V>;
pub type BlockHashSet=HashSet<Hash>;
pub type HashKTypeMap=Arc<BlockHashMap<KType>>;
pub trait HashMapCustomHasher{} // std hasher constructors have same basic behavior here; original always sorts.
pub mod blockhash{
 use super::*;
 pub const ORIGIN:Hash=Hash([0xfe;32]);
 pub const NONE:Hash=Hash([0;32]);
 pub type BlockHashes=Arc<Vec<Hash>>;
 pub trait BlockHashExtensions{fn is_none(&self)->bool;fn is_origin(&self)->bool;}
 impl BlockHashExtensions for Hash{fn is_none(&self)->bool{self==&NONE}fn is_origin(&self)->bool{self==&ORIGIN}}
}
pub use blockhash::BlockHashes;
pub mod refs{include!("refs.rs");}
// Bounded semantic Uint192 adapter, checked addition and numeric high-limb
// ordering. No downcast. Tested work values come from two pinned profiles.
#[derive(Clone,Copy,Eq,PartialEq,Default,Debug)]
pub struct BlueWorkType([u64;3]);
impl BlueWorkType{fn bytes(self)->[u8;24]{let mut b=[0;24];for i in 0..3{b[i*8..i*8+8].copy_from_slice(&self.0[i].to_le_bytes())};b}}
impl From<u64> for BlueWorkType{fn from(x:u64)->Self{Self([x,0,0])}}
impl Ord for BlueWorkType{fn cmp(&self,b:&Self)->Ordering{for i in (0..3).rev(){let r=self.0[i].cmp(&b.0[i]);if r!=Ordering::Equal{return r}}Ordering::Equal}}
impl PartialOrd for BlueWorkType{fn partial_cmp(&self,b:&Self)->Option<Ordering>{Some(self.cmp(b))}}
impl Add for BlueWorkType{type Output=Self;fn add(self,b:Self)->Self{
 let mut c=[0;3];let mut carry=0u128;
 for i in 0..3{let q=self.0[i] as u128+b.0[i] as u128+carry;c[i]=q as u64;carry=q>>64}assert_eq!(carry,0);Self(c)
}}
impl Sum for BlueWorkType{fn sum<I:Iterator<Item=Self>>(i:I)->Self{i.fold(Self::default(),Add::add)}}
#[derive(Clone,Debug)]pub struct StoreError;
pub mod processes{
 pub mod difficulty{
  use super::super::*;
  // Test model fixed bits. Exact arithmetic independently checked in
  // runner: floor(2^256/(target+1)). No general difficulty implementation.
  pub fn calc_work(bits:u32)->BlueWorkType{match bits{0x1d02ca33=>1539502703u64.into(),0x2100ffff=>1u64.into(),_=>panic!("unsupported test bits")}}
  pub fn level_work(level:u8,_max:u8)->BlueWorkType{assert_eq!(level,0);0u64.into()}
 }
 pub mod reachability{#[derive(Clone,Debug)]pub struct ReachabilityError;pub type Result<T>=std::result::Result<T,ReachabilityError>;}
 pub mod ghostdag{pub mod protocol{include!("protocol.rs");}pub mod mergeset{include!("mergeset.rs");}pub mod ordering{include!("ordering.rs");}}
 pub mod block_depth{include!("block_depth.rs");}
}
pub mod model{
 pub mod stores{
  use super::super::*;
  pub mod ghostdag{use super::*;pub use crate::{KType,HashKTypeMap};include!("ghostdag_data.rs");}
  pub mod headers{use super::*;pub trait HeaderStoreReader{fn get_bits(&self,h:Hash)->Result<u32,StoreError>;}}
  pub mod relations{use super::*;pub trait RelationsStoreReader{fn get_parents(&self,h:Hash)->Result<BlockHashes,StoreError>;}}
  pub mod depth{use super::*;pub trait DepthStoreReader{fn merge_depth_root(&self,h:Hash)->Result<Hash,StoreError>;fn finality_point(&self,h:Hash)->Result<Hash,StoreError>;}}
  pub mod reachability{use crate::model::services::reachability::ReachabilityService;pub trait ReachabilityStoreReader:ReachabilityService+Clone{}}
 }
 pub mod services{pub mod reachability{
  use crate::{Hash,blockhash};
  use crate::processes::reachability::Result;
  use crate::model::stores::reachability::ReachabilityStoreReader;
  include!("reachability_trait.rs");
  // Same chain iterator contract over complete semantic reachability.
  // No claim to compile the original RocksDB interval store implementation.
  #[derive(Clone)]pub struct MTReachabilityService<T:ReachabilityStoreReader>{store:T}
  impl<T:ReachabilityStoreReader> MTReachabilityService<T>{
   pub fn new(store:T)->Self{Self{store}}
   pub fn forward_chain_iterator(&self,from:Hash,to:Hash,inclusive:bool)->impl Iterator<Item=Hash>{
    assert!(self.is_chain_ancestor_of(from,to));
    let mut v=Vec::new();let mut cur=from;
    loop{if cur==to{if inclusive{v.push(cur)};break}v.push(cur);cur=self.get_next_chain_ancestor(to,cur);}
    v.into_iter()
   }
  }
  impl<T:ReachabilityStoreReader> ReachabilityService for MTReachabilityService<T>{
   fn try_is_chain_ancestor_of(&self,a:Hash,b:Hash)->Result<bool>{self.store.try_is_chain_ancestor_of(a,b)}
   fn try_is_dag_ancestor_of(&self,a:Hash,b:Hash)->Result<bool>{self.store.try_is_dag_ancestor_of(a,b)}
   fn is_dag_ancestor_of_any(&self,a:Hash,it:&mut impl Iterator<Item=Hash>)->bool{self.store.is_dag_ancestor_of_any(a,it)}
   fn try_is_any_dag_ancestor(&self,it:&mut impl Iterator<Item=Hash>,b:Hash)->Result<bool>{self.store.try_is_any_dag_ancestor(it,b)}
   fn get_next_chain_ancestor(&self,d:Hash,a:Hash)->Hash{self.store.get_next_chain_ancestor(d,a)}
   fn get_chain_parent(&self,h:Hash)->Hash{self.store.get_chain_parent(h)}
   fn has_reachability_data(&self,h:Hash)->bool{self.store.has_reachability_data(h)}
  }
 }}
}
use model::stores::{ghostdag::{GhostdagData,GhostdagStoreReader,CompactGhostdagData},headers::HeaderStoreReader,relations::RelationsStoreReader,depth::DepthStoreReader,reachability::ReachabilityStoreReader};
use model::services::reachability::{ReachabilityService,MTReachabilityService};
use processes::{ghostdag::protocol::GhostdagManager,block_depth::BlockDepthManager,reachability::ReachabilityError};

#[derive(Clone)]struct Store(Arc<RwLock<Data>>);
struct Data{
 gd:HashMap<Hash,Arc<GhostdagData>>,parents:HashMap<Hash,BlockHashes>,past:HashMap<Hash,HashSet<Hash>>,
 depths:HashMap<Hash,(Hash,Hash)>,bits:HashMap<Hash,u32>,
}
impl Store{
 fn new()->Self{Self(Arc::new(RwLock::new(Data{gd:HashMap::new(),parents:HashMap::new(),past:HashMap::new(),depths:HashMap::new(),bits:HashMap::new()})))}
 fn add(&self,h:Hash,ps:Vec<Hash>,g:GhostdagData,bits:u32,m:Hash,f:Hash){
  let mut d=self.0.write().unwrap();
  assert!(d.gd.get(&h).is_none());
  let mut q:HashSet<Hash>=[h].into_iter().collect();
  for p in &ps{q.extend(d.past.get(p).unwrap().iter().copied())}
  d.gd.insert(h,Arc::new(g));d.parents.insert(h,Arc::new(ps));d.past.insert(h,q);d.depths.insert(h,(m,f));d.bits.insert(h,bits);
 }
}
impl GhostdagStoreReader for Store{
 fn get_blue_score(&self,h:Hash)->Result<u64,StoreError>{Ok(self.get_data(h)?.blue_score)}
 fn get_blue_work(&self,h:Hash)->Result<BlueWorkType,StoreError>{Ok(self.get_data(h)?.blue_work)}
 fn get_selected_parent(&self,h:Hash)->Result<Hash,StoreError>{Ok(self.get_data(h)?.selected_parent)}
 fn get_mergeset_blues(&self,h:Hash)->Result<BlockHashes,StoreError>{Ok(self.get_data(h)?.mergeset_blues.clone())}
 fn get_mergeset_reds(&self,h:Hash)->Result<BlockHashes,StoreError>{Ok(self.get_data(h)?.mergeset_reds.clone())}
 fn get_blues_anticone_sizes(&self,h:Hash)->Result<HashKTypeMap,StoreError>{Ok(self.get_data(h)?.blues_anticone_sizes.clone())}
 fn get_data(&self,h:Hash)->Result<Arc<GhostdagData>,StoreError>{self.0.read().unwrap().gd.get(&h).cloned().ok_or(StoreError)}
 fn get_compact_data(&self,h:Hash)->Result<CompactGhostdagData,StoreError>{let g=self.get_data(h)?;Ok(CompactGhostdagData{blue_score:g.blue_score,blue_work:g.blue_work,selected_parent:g.selected_parent})}
 fn has(&self,h:Hash)->Result<bool,StoreError>{Ok(self.0.read().unwrap().gd.contains_key(&h))}
}
impl HeaderStoreReader for Store{fn get_bits(&self,h:Hash)->Result<u32,StoreError>{self.0.read().unwrap().bits.get(&h).copied().ok_or(StoreError)}}
impl RelationsStoreReader for Store{fn get_parents(&self,h:Hash)->Result<BlockHashes,StoreError>{self.0.read().unwrap().parents.get(&h).cloned().ok_or(StoreError)}}
impl DepthStoreReader for Store{
 fn merge_depth_root(&self,h:Hash)->Result<Hash,StoreError>{Ok(self.0.read().unwrap().depths.get(&h).ok_or(StoreError)?.0)}
 fn finality_point(&self,h:Hash)->Result<Hash,StoreError>{Ok(self.0.read().unwrap().depths.get(&h).ok_or(StoreError)?.1)}
}
impl ReachabilityStoreReader for Store{}
impl ReachabilityService for Store{
 fn try_is_chain_ancestor_of(&self,a:Hash,b:Hash)->Result<bool,ReachabilityError>{
  let d=self.0.read().unwrap();if !d.gd.contains_key(&a)||!d.gd.contains_key(&b){return Err(ReachabilityError)}
  let mut cur=b;for _ in 0..d.gd.len(){if cur==a{return Ok(true)};if cur==blockhash::ORIGIN{return Ok(false)};cur=d.gd[&cur].selected_parent;}Err(ReachabilityError)
 }
 fn try_is_dag_ancestor_of(&self,a:Hash,b:Hash)->Result<bool,ReachabilityError>{
  let d=self.0.read().unwrap();if !d.gd.contains_key(&a){return Err(ReachabilityError)};Ok(d.past.get(&b).ok_or(ReachabilityError)?.contains(&a))
 }
 fn is_dag_ancestor_of_any(&self,a:Hash,it:&mut impl Iterator<Item=Hash>)->bool{it.any(|b|self.is_dag_ancestor_of(a,b))}
 fn try_is_any_dag_ancestor(&self,it:&mut impl Iterator<Item=Hash>,b:Hash)->Result<bool,ReachabilityError>{for a in it{if self.try_is_dag_ancestor_of(a,b)?{return Ok(true)}}Ok(false)}
 fn get_next_chain_ancestor(&self,d:Hash,a:Hash)->Hash{assert_ne!(d,a);assert!(self.is_chain_ancestor_of(a,d));let mut c=d;loop{let p=self.get_chain_parent(c);if p==a{return c};c=p}}
 fn get_chain_parent(&self,h:Hash)->Hash{self.get_selected_parent(h).unwrap()}
 fn has_reachability_data(&self,h:Hash)->bool{self.has(h).unwrap()}
}
type GD=GhostdagManager<Store,Store,MTReachabilityService<Store>,Store>;
type Depth=BlockDepthManager<Store,Store,Store,Store>;
mod rand{
 use std::ops::Range;
 pub struct Controlled;
 pub fn thread_rng()->Controlled{Controlled}
 pub trait Rng{fn gen_range(&mut self,r:Range<usize>)->usize;}
 impl Rng for Controlled{fn gen_range(&mut self,r:Range<usize>)->usize{assert!(r.start<r.end);r.start}}
 pub mod seq{pub trait SliceRandom{fn shuffle(&mut self,_:&mut super::Controlled);}
 impl<T> SliceRandom for [T]{fn shuffle(&mut self,_:&mut super::Controlled){/* deterministic identity permutation in this offline model */}}}
}
mod virtual_reference{
 use super::*;use std::cmp::min;use crate::rand::{Rng,seq::SliceRandom};
 struct LabLock;impl LabLock{fn blocking_read(&self)->std::sync::MutexGuard<'static,()>{static LOCK:std::sync::Mutex<()>=std::sync::Mutex::new(());LOCK.lock().unwrap()}}
 pub struct VirtualReference{
  ghostdag_manager:GD,depth_manager:Depth,reachability_service:MTReachabilityService<Store>,relations_service:Store,
  max_block_parents:u8,mergeset_size_limit:u64,pruning_lock:LabLock,
 }
 include!("virtual_methods.rs");
 impl VirtualReference{
  pub fn new(s:&Store,genesis:Hash,k:u16,md:u64,fd:u64,parents:u8,budget:u64)->Self{
   let arc=Arc::new(s.clone());let reach=MTReachabilityService::new(s.clone());
   Self{ghostdag_manager:GD::new(genesis,k,arc.clone(),s.clone(),arc.clone(),reach.clone()),depth_manager:Depth::new(md,fd,genesis,arc.clone(),reach.clone(),arc.clone(),arc),
    reachability_service:reach,relations_service:s.clone(),max_block_parents:parents,mergeset_size_limit:budget,pruning_lock:LabLock}
  }
  pub fn gd(&self,p:&[Hash])->GhostdagData{self.ghostdag_manager.ghostdag_with_checked_parents(p).unwrap()}
  pub fn roots(&self,g:&GhostdagData,pp:Hash)->(Hash,Hash){(self.depth_manager.calc_merge_depth_root(g,pp),self.depth_manager.calc_finality_point(g,pp))}
  pub fn classes(&self,g:&GhostdagData,m:Hash)->[Vec<Hash>;4]{
   let mut out:[Vec<Hash>;4]=Default::default();
   for &r in g.mergeset_reds.iter(){if self.reachability_service.is_dag_ancestor_of(m,r){out[0].push(r)}
    else if let Some(b)=self.depth_manager.kosherizing_blues(g,m).find(|&b|self.reachability_service.is_dag_ancestor_of(r,b)){out[1].push(r);out[2].push(b)}else{out[3].push(r)}}
   out
  }
  pub fn filter(&self,p:Vec<Hash>,pp:Hash)->(Vec<Hash>,GhostdagData){self.remove_bounded_merge_breaking_parents(p,pp)}
  pub fn cap(&self,sp:Hash,c:Vec<Hash>,pp:Hash)->(Vec<Hash>,GhostdagData){self.pick_virtual_parents(sp,c.into(),pp)}
  pub fn raw_finality(&self,g:&GhostdagData,pp:Hash)->Hash{self.depth_manager.calc_finality_point(g,pp)}
  pub fn vf(&self,g:&GhostdagData,pp:Hash)->Hash{self.virtual_finality_point(g,pp)}
 }
}
use virtual_reference::VirtualReference;
fn le(w:&mut Vec<u8>,x:u64){w.extend(x.to_le_bytes())}
fn idx(h:Hash,ids:&HashMap<Hash,u64>,n:u64)->u64{if h==blockhash::ORIGIN{n}else{ids[&h]}}
fn rv(w:&mut Vec<u8>,x:&[Hash],ids:&HashMap<Hash,u64>,n:u64){le(w,x.len()as u64);for h in x{le(w,idx(*h,ids,n))}}
fn emit_cls(w:&mut Vec<u8>,x:&[Vec<Hash>;4],ids:&HashMap<Hash,u64>,n:u64){for a in x{rv(w,a,ids,n)}}
fn bits_for_own(o:u64)->u32{match o{1=>0x2100ffff,1539502703=>0x1d02ca33,_=>panic!("unexpected own")}}
fn hash_hex(s:&str)->Hash{assert_eq!(s.len(),64);let mut a=[0u8;32];for i in 0..32{a[i]=u8::from_str_radix(&s[2*i..2*i+2],16).unwrap()}Hash(a)}
fn num(it:&mut std::str::SplitWhitespace<'_>)->u64{it.next().unwrap().parse().unwrap()}
fn vecn(it:&mut std::str::SplitWhitespace<'_>,max:u64)->Vec<u64>{let c=num(it);assert!(c<=max);(0..c).map(|_|num(it)).collect()}
fn get_ids(x:&[u64],keys:&[Hash])->Vec<Hash>{x.iter().map(|q|keys[*q as usize]).collect()}
fn main(){
 let args:Vec<_>=std::env::args().collect();assert_eq!(args.len(),3);
 let text=std::fs::read_to_string(&args[1]).unwrap();let out=Path::new(&args[2]);let mut it=text.split_whitespace();
 assert_eq!(it.next().unwrap(),"KBRUST01");let models=num(&mut it);assert_eq!(models,14);
 for _ in 0..models {
  let no=num(&mut it);let n=num(&mut it);let k=num(&mut it) as u16;let md=num(&mut it);let fd=num(&mut it);let own=num(&mut it);assert!((1..=1024).contains(&n));
  let mut keys=Vec::new();let mut direct=Vec::new();
  for row in 0..n{keys.push(hash_hex(it.next().unwrap()));let p=vecn(&mut it,n);assert!(p.iter().all(|x|*x<row));direct.push(get_ids(&p,&keys))}
  let ids:HashMap<_,_>=keys.iter().copied().enumerate().map(|(i,h)|(h,i as u64)).collect();assert_eq!(ids.len(),n as usize);
  let cases=vecn(&mut it,n);let caps=num(&mut it);let mut capx=Vec::new();
  for _ in 0..caps{let selected=num(&mut it);let cap=num(&mut it);let budget=num(&mut it);let pp=num(&mut it);let c=vecn(&mut it,n);capx.push((selected,cap,budget,pp,c));}
  let fc=num(&mut it);let mut finalx=Vec::new();for _ in 0..fc{let pp=num(&mut it);let p=vecn(&mut it,n);finalx.push((pp,p));}
  let s=Store::new();let bits=bits_for_own(own);let g=keys[0];let reach=MTReachabilityService::new(s.clone());let arc=Arc::new(s.clone());
  let mgr=GD::new(g,k,arc.clone(),s.clone(),arc.clone(),reach.clone());
  s.add(blockhash::ORIGIN,vec![],(*mgr.origin_ghostdag_data()).clone(),bits,blockhash::ORIGIN,blockhash::ORIGIN);
  let v=VirtualReference::new(&s,g,k,md,fd,255,1000);
  let mut wire=b"KBRED001".to_vec();for a in [n,k as u64,md,fd]{le(&mut wire,a)}
  for i in 0..n as usize{
   let data=if i==0{mgr.genesis_ghostdag_data()}else{v.gd(&direct[i])};
   let (mr,fp)=v.roots(&data,g);let cl=v.classes(&data,mr);
   le(&mut wire,i as u64);le(&mut wire,idx(data.selected_parent,&ids,n));le(&mut wire,data.blue_score);wire.extend(data.blue_work.bytes());
   rv(&mut wire,&data.mergeset_blues,&ids,n);rv(&mut wire,&data.mergeset_reds,&ids,n);le(&mut wire,idx(mr,&ids,n));le(&mut wire,idx(fp,&ids,n));emit_cls(&mut wire,&cl,&ids,n);
   let ps=if i==0{vec![blockhash::ORIGIN]}else{direct[i].clone()};s.add(keys[i],ps,data,bits,mr,fp);
  }
  std::fs::write(out.join(format!("model{no}.bin")),wire).unwrap();
  for row in cases{let p=direct[row as usize].clone();let b=s.get_data(keys[row as usize]).unwrap();let(mr,fp)=v.roots(&b,g);let cl=v.classes(&b,mr);
   let (a,after)=v.filter(p.clone(),g);let(am,af)=v.roots(&after,g);let ac=v.classes(&after,am);
   assert_eq!(b.selected_parent,after.selected_parent);
   let mut w=b"KBREDV01".to_vec();le(&mut w,row);le(&mut w,idx(b.selected_parent,&ids,n));rv(&mut w,&p,&ids,n);rv(&mut w,&a,&ids,n);
   rv(&mut w,&b.mergeset_blues,&ids,n);rv(&mut w,&b.mergeset_reds,&ids,n);le(&mut w,b.blue_score);w.extend(b.blue_work.bytes());le(&mut w,idx(mr,&ids,n));le(&mut w,idx(fp,&ids,n));emit_cls(&mut w,&cl,&ids,n);
   rv(&mut w,&after.mergeset_blues,&ids,n);rv(&mut w,&after.mergeset_reds,&ids,n);le(&mut w,after.blue_score);w.extend(after.blue_work.bytes());le(&mut w,idx(am,&ids,n));le(&mut w,idx(af,&ids,n));emit_cls(&mut w,&ac,&ids,n);w.push((a!=p)as u8);
   std::fs::write(out.join(format!("filter{no}_{row}.bin")),w).unwrap();
  }
  for (i,(sp,cap,budget,pp,c)) in capx.into_iter().enumerate(){
   assert!(cap>0&&cap<=255&&budget>0);let p=keys[pp as usize];let selected=keys[sp as usize];let candidates=get_ids(&c,&keys);
   assert!(candidates.iter().all(|h|s.get_blue_work(*h).unwrap()<s.get_blue_work(selected).unwrap()));
   let r=VirtualReference::new(&s,g,k,md,fd,cap as u8,budget);let (ps,gd)=r.cap(selected,candidates,p);
   assert_eq!(gd.selected_parent,selected);assert!(ps.len()<=cap as usize);assert!(gd.mergeset_size()<=budget as usize);
   let mut w=b"KBRCAP01".to_vec();rv(&mut w,&ps,&ids,n);le(&mut w,idx(gd.selected_parent,&ids,n));rv(&mut w,&gd.mergeset_blues,&ids,n);rv(&mut w,&gd.mergeset_reds,&ids,n);le(&mut w,gd.blue_score);w.extend(gd.blue_work.bytes());let(m,f)=r.roots(&gd,p);le(&mut w,idx(m,&ids,n));le(&mut w,idx(f,&ids,n));le(&mut w,idx(r.vf(&gd,p),&ids,n));
   std::fs::write(out.join(format!("cap{no}_{i}.bin")),w).unwrap();
  }
  for(i,(pp,p))in finalx.into_iter().enumerate(){let p=get_ids(&p,&keys);let q=keys[pp as usize];let gd=v.gd(&p);let f=v.raw_finality(&gd,q);let vfinal=v.vf(&gd,q);let mut w=b"KBRFIN01".to_vec();le(&mut w,idx(f,&ids,n));le(&mut w,idx(vfinal,&ids,n));std::fs::write(out.join(format!("final{no}_{i}.bin")),w).unwrap();}
 }
 assert!(it.next().is_none());println!("compiled original Rust models={models}");
}
