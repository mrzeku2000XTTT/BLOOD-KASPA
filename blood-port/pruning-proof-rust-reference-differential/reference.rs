// Offline selected original Rust pruning-proof execution.
// In-memory adapters only, no source of ordinary/current authority.
#![feature(let_chains)]
#![allow(dead_code,unused_imports,unused_variables)]
extern crate alloc;
extern crate self as kaspa_consensus_core;
extern crate self as kaspa_hashes;
extern crate self as kaspa_utils;
extern crate self as kaspa_database;
use std::{collections::{HashMap,HashSet,VecDeque,BinaryHeap},sync::{Arc,RwLock as StdLock,atomic::{AtomicBool,Ordering as AtomicOrdering}},cmp::{Ordering,Reverse,max},ops::{Deref,DerefMut,ControlFlow},fmt,path::Path};
#[derive(Clone,Copy,Default,Hash,Eq,PartialEq,Ord,PartialOrd,Debug)]
pub struct Hash(pub [u8;32]);
impl fmt::Display for Hash{fn fmt(&self,f:&mut fmt::Formatter<'_>)->fmt::Result{for x in self.0{write!(f,"{:02x}",x)?};Ok(())}}
impl From<u64> for Hash{fn from(x:u64)->Self{let mut h=[0;32];h[24..].copy_from_slice(&x.to_le_bytes());Self(h)}}
pub mod uint{#[derive(Debug,Copy,Clone,Eq,PartialEq)]pub struct TryFromIntError;}
include!("uint_selected.rs");
pub type BlueWorkType=Uint192;pub type BlockLevel=u8;pub const MAX_WORK_LEVEL:BlockLevel=128;pub type KType=u16;
pub type BlockHashMap<T>=HashMap<Hash,T>;pub type BlockHashSet=HashSet<Hash>;pub type HashKTypeMap=Arc<BlockHashMap<KType>>;
pub trait HashMapCustomHasher{}
pub mod blockhash{
 use super::*;pub const ORIGIN:Hash=Hash([0xfe;32]);pub const NONE:Hash=Hash([0;32]);
 pub type BlockHashes=Arc<Vec<Hash>>;
 pub trait BlockHashExtensions{fn is_none(&self)->bool;fn is_origin(&self)->bool;}
 impl BlockHashExtensions for Hash{fn is_none(&self)->bool{*self==NONE}fn is_origin(&self)->bool{*self==ORIGIN}}
}
use blockhash::{BlockHashes,BlockHashExtensions,ORIGIN};
pub mod refs{include!("refs.rs");}
pub mod vec{include!("vec.rs");}
use vec::VecExtensions;
pub mod binary_heap{include!("topk.rs");}use binary_heap::TopK;
pub trait Itertools:Iterator+Sized{
 fn collect_vec(self)->Vec<Self::Item>{self.collect()}
 fn multiunzip<A,B,C>(self)->(Vec<A>,Vec<B>,Vec<C>)where Self:Iterator<Item=(A,B,C)>{
  let mut a=Vec::new();let mut b=Vec::new();let mut c=Vec::new();for(x,y,z)in self{a.push(x);b.push(y);c.push(z)}(a,b,c)
 }
}
impl<I:Iterator> Itertools for I{}
// Original database interfaces used by selected methods, modeled with
// single-threaded test semantics. No write batches or physical pruning.
#[derive(Debug,Copy,Clone,Eq,PartialEq)]pub enum StoreError{Missing,Conflict}
impl fmt::Display for StoreError{fn fmt(&self,f:&mut fmt::Formatter<'_>)->fmt::Result{write!(f,"{:?}",self)}}
type StoreResult<T>=Result<T,StoreError>;
trait StoreOpt<T>{fn optional(self)->Result<Option<T>,StoreError>;fn idempotent(self)->Result<T,StoreError>;}
impl<T> StoreOpt<T> for Result<T,StoreError>{
 fn optional(self)->Result<Option<T>,StoreError>{match self{Ok(x)=>Ok(Some(x)),Err(StoreError::Missing)=>Ok(None),Err(e)=>Err(e)}}
 fn idempotent(self)->Result<T,StoreError>{self}
}
pub struct RwLock<T>(StdLock<T>);impl<T> RwLock<T>{
 fn new(x:T)->Self{Self(StdLock::new(x))}
 fn read(&self)->std::sync::RwLockReadGuard<'_,T>{self.0.read().unwrap()}
 fn write(&self)->std::sync::RwLockWriteGuard<'_,T>{self.0.write().unwrap()}
}
type ReadLock<T>=Arc<RwLock<T>>;
#[derive(Clone,Copy)]enum CachePolicy{Count(usize)}
struct DB;impl DB{fn write(&self,_:WriteBatch)->StoreResult<()>{Ok(())}}
type DbLifetime=();
#[derive(Default)]struct WriteBatch;
#[macro_export]macro_rules! create_temp_db{($ignored:expr)=>{((),Arc::new(DB))}}
macro_rules! trace{($($t:tt)*)=>{{}}}
macro_rules! info{($($t:tt)*)=>{{}}}
// Observe only original attempt-count diagnostics, not alter control flow.
thread_local!{static ATTEMPTS:std::cell::RefCell<Vec<(Hash,u8,u8)>>=const{std::cell::RefCell::new(Vec::new())};}
macro_rules! debug{
 ("Populating GD for root {} at level {} (retry {})",$r:expr,$l:expr,$retry:expr)=>{{ATTEMPTS.with(|v|v.borrow_mut().push(($r,$l,$retry)));}};
 ($($t:tt)*)=>{{}}
}

#[derive(Clone,Eq,PartialEq,Debug)]pub struct ParentLevels(Vec<Vec<Hash>>);
impl ParentLevels{fn get(&self,i:usize)->Option<&[Hash]>{self.0.get(i).map(Vec::as_slice)}
 fn is_empty(&self)->bool{self.0.is_empty()}
 fn raw(&self)->Vec<(usize,&[Hash])>{self.0.iter().enumerate().map(|(i,p)|(i,p.as_slice())).collect()}
}
#[derive(Clone,Eq,PartialEq,Debug)]pub struct Header{pub hash:Hash,pub blue_score:u64,pub blue_work:BlueWorkType,pub daa_score:u64,pub bits:u32,pub parents_by_level:ParentLevels,measured_level:u8,pruning_point:Hash}
include!("header_selected.rs");
#[derive(Clone)]struct HeaderWithBlockLevel{header:Arc<Header>,block_level:u8}
type PruningPointProof=Vec<Vec<Arc<Header>>>;
struct ParentsManager{genesis_hash:Hash}
include!("parents_selected.rs");
pub mod processes{
 pub mod difficulty{use super::super::*;include!("difficulty_selected.rs");}
 pub mod reachability{
  use super::super::*;pub type ReachabilityError=StoreError;pub type Result<T>=std::result::Result<T,StoreError>;
  pub(crate) fn init(s:&mut DbReachabilityStore)->Result<()>{s.add(ORIGIN,blockhash::NONE,&[])}
  pub(crate) fn add_block(s:&mut DbReachabilityStore,h:Hash,sp:Hash,merges:&mut impl Iterator<Item=Hash>)->Result<()>{s.add(h,sp,&merges.collect::<Vec<_>>())}
  pub(crate) fn hint_virtual_selected_parent(_:&mut DbReachabilityStore,_:Hash)->Result<()>{Ok(())}
 }
 pub mod ghostdag{pub mod protocol{include!("protocol.rs");}pub mod mergeset{include!("mergeset.rs");}pub mod ordering{include!("ordering.rs");}}
}
pub mod model{
 pub mod stores{
  use super::super::*;
  pub mod ghostdag{use super::*;pub use crate::{KType,HashKTypeMap};include!("ghostdag_data.rs");}
  pub mod headers{use super::*;pub trait HeaderStoreReader{fn get_bits(&self,h:Hash)->Result<u32,StoreError>;}}
  pub mod relations{
   use super::*;pub trait RelationsStoreReader{
    fn get_parents(&self,h:Hash)->Result<BlockHashes,StoreError>;
    fn get_children(&self,h:Hash)->StoreResult<ReadLock<BlockHashSet>>;
    fn has(&self,h:Hash)->Result<bool,StoreError>;
    fn counts(&self)->Result<(usize,usize),StoreError>;
   }
   impl<T:RelationsStoreReader+?Sized> RelationsStoreReader for &T{
    fn get_parents(&self,h:Hash)->Result<BlockHashes,StoreError>{(*self).get_parents(h)}
    fn get_children(&self,h:Hash)->StoreResult<ReadLock<BlockHashSet>>{(*self).get_children(h)}
    fn has(&self,h:Hash)->Result<bool,StoreError>{(*self).has(h)}
    fn counts(&self)->Result<(usize,usize),StoreError>{(*self).counts()}
   }
  }
 }
 pub mod services{pub mod reachability{
  use crate::{Hash,blockhash,Arc,RwLock,DbReachabilityStore};
  use crate::processes::reachability::Result;
  include!("reachability_trait.rs");
  #[derive(Clone)]pub struct MTReachabilityService<T>{store:Arc<RwLock<T>>}
  impl MTReachabilityService<DbReachabilityStore>{pub fn new(store:Arc<RwLock<DbReachabilityStore>>)->Self{Self{store}}}
  impl ReachabilityService for MTReachabilityService<DbReachabilityStore>{
   fn try_is_chain_ancestor_of(&self,a:Hash,b:Hash)->Result<bool>{self.store.read().chain(a,b)}
   fn try_is_dag_ancestor_of(&self,a:Hash,b:Hash)->Result<bool>{self.store.read().ancestor(a,b)}
   fn is_dag_ancestor_of_any(&self,a:Hash,it:&mut impl Iterator<Item=Hash>)->bool{it.any(|b|self.is_dag_ancestor_of(a,b))}
   fn try_is_any_dag_ancestor(&self,it:&mut impl Iterator<Item=Hash>,b:Hash)->Result<bool>{for a in it{if self.try_is_dag_ancestor_of(a,b)?{return Ok(true)}}Ok(false)}
   fn get_next_chain_ancestor(&self,d:Hash,a:Hash)->Hash{assert_ne!(d,a);assert!(self.is_chain_ancestor_of(a,d));let mut c=d;loop{let p=self.get_chain_parent(c);if p==a{return c};c=p}}
   fn get_chain_parent(&self,h:Hash)->Hash{self.store.read().parent(h).unwrap()}
   fn has_reachability_data(&self,h:Hash)->bool{self.store.read().has(h).unwrap()}
  }
 }}
}
use model::{stores::{ghostdag::{GhostdagData,CompactGhostdagData,GhostdagStoreReader},headers::HeaderStoreReader,relations::RelationsStoreReader},services::reachability::{ReachabilityService,MTReachabilityService}};
use processes::{ghostdag::{protocol::GhostdagManager,ordering::SortableBlock,mergeset::CheckedMergesetError},reachability};
#[derive(Clone)]struct DbHeadersStore(Arc<RwLock<BlockHashMap<Arc<Header>>>>);
impl DbHeadersStore{
 fn new(_:Arc<DB>,_:CachePolicy,_:CachePolicy)->Self{Self(Arc::new(RwLock::new(HashMap::new())))}
 fn get_header(&self,h:Hash)->StoreResult<Arc<Header>>{self.0.read().get(&h).cloned().ok_or(StoreError::Missing)}
 fn get_header_with_block_level(&self,h:Hash)->StoreResult<HeaderWithBlockLevel>{let x=self.get_header(h)?;Ok(HeaderWithBlockLevel{header:x.clone(),block_level:x.measured_level})}
 fn get_blue_score(&self,h:Hash)->StoreResult<u64>{Ok(self.get_header(h)?.blue_score)}
 fn insert(&self,h:Hash,x:Arc<Header>,l:u8)->StoreResult<()>{if x.hash!=h||x.measured_level!=l{return Err(StoreError::Conflict)}
  let mut s=self.0.write();if let Some(old)=s.get(&h){return if old==&x{Ok(())}else{Err(StoreError::Conflict)}}s.insert(h,x);Ok(())}
}
impl HeaderStoreReader for DbHeadersStore{fn get_bits(&self,h:Hash)->Result<u32,StoreError>{Ok(self.get_header(h)?.bits)}}
#[derive(Clone)]struct DbGhostdagStore(Arc<RwLock<BlockHashMap<Arc<GhostdagData>>>>);
impl DbGhostdagStore{
 fn new(_:Arc<DB>,_:BlockLevel,_:CachePolicy,_:CachePolicy)->Self{Self(Arc::new(RwLock::new(HashMap::new())))}
 fn new_temp(db:Arc<DB>,l:BlockLevel,a:CachePolicy,b:CachePolicy,_:u8)->Self{Self::new(db,l,a,b)}
 fn insert(&self,h:Hash,x:Arc<GhostdagData>)->StoreResult<()>{let mut s=self.0.write();if s.contains_key(&h){return Err(StoreError::Conflict)}s.insert(h,x);Ok(())}
}
impl GhostdagStoreReader for DbGhostdagStore{
 fn get_blue_score(&self,h:Hash)->Result<u64,StoreError>{Ok(self.get_data(h)?.blue_score)}
 fn get_blue_work(&self,h:Hash)->Result<BlueWorkType,StoreError>{Ok(self.get_data(h)?.blue_work)}
 fn get_selected_parent(&self,h:Hash)->Result<Hash,StoreError>{Ok(self.get_data(h)?.selected_parent)}
 fn get_mergeset_blues(&self,h:Hash)->Result<BlockHashes,StoreError>{Ok(self.get_data(h)?.mergeset_blues.clone())}
 fn get_mergeset_reds(&self,h:Hash)->Result<BlockHashes,StoreError>{Ok(self.get_data(h)?.mergeset_reds.clone())}
 fn get_blues_anticone_sizes(&self,h:Hash)->Result<HashKTypeMap,StoreError>{Ok(self.get_data(h)?.blues_anticone_sizes.clone())}
 fn get_data(&self,h:Hash)->Result<Arc<GhostdagData>,StoreError>{self.0.read().get(&h).cloned().ok_or(StoreError::Missing)}
 fn get_compact_data(&self,h:Hash)->Result<CompactGhostdagData,StoreError>{let g=self.get_data(h)?;Ok(CompactGhostdagData{blue_score:g.blue_score,blue_work:g.blue_work,selected_parent:g.selected_parent})}
 fn has(&self,h:Hash)->Result<bool,StoreError>{Ok(self.0.read().contains_key(&h))}
}
#[derive(Clone)]struct DbRelationsStore(Arc<RwLock<RelationData>>);
struct RelationData{parents:BlockHashMap<BlockHashes>,children:BlockHashMap<ReadLock<BlockHashSet>>}
impl DbRelationsStore{
 fn new(_:Arc<DB>,_:BlockLevel,_:CachePolicy,_:CachePolicy)->Self{Self(Arc::new(RwLock::new(RelationData{parents:HashMap::new(),children:HashMap::new()})))}
 fn new_temp(db:Arc<DB>,l:BlockLevel,_:u8,a:CachePolicy,b:CachePolicy)->Self{Self::new(db,l,a,b)}
 fn insert(&mut self,h:Hash,parents:BlockHashes)->StoreResult<()>{
  let mut s=self.0.write();if s.parents.contains_key(&h){return Err(StoreError::Conflict)}
  for p in parents.iter().copied(){s.children.entry(p).or_insert_with(||Arc::new(RwLock::new(HashSet::new()))).write().insert(h);}
  s.children.entry(h).or_insert_with(||Arc::new(RwLock::new(HashSet::new())));s.parents.insert(h,parents);Ok(())
 }
 fn insert_batch(&mut self,_:&mut WriteBatch,h:Hash,parents:BlockHashes)->StoreResult<()>{self.insert(h,parents)}
}
impl RelationsStoreReader for DbRelationsStore{
 fn get_parents(&self,h:Hash)->StoreResult<BlockHashes>{self.0.read().parents.get(&h).cloned().ok_or(StoreError::Missing)}
 fn get_children(&self,h:Hash)->StoreResult<ReadLock<BlockHashSet>>{self.0.read().children.get(&h).cloned().ok_or(StoreError::Missing)}
 fn has(&self,h:Hash)->StoreResult<bool>{Ok(self.0.read().parents.contains_key(&h))}
 fn counts(&self)->StoreResult<(usize,usize)>{let s=self.0.read();Ok((s.parents.len(),s.children.len()))}
}
// Bounded exact inclusive ancestor closure over known parent/mergeset
// relationships. No reachability interval allocation or migration.
const REACH_MAX:usize=4096;const WORDS:usize=REACH_MAX/64;
#[derive(Clone)]struct DbReachabilityStore{ids:BlockHashMap<usize>,keys:Vec<Hash>,past:Vec<[u64;WORDS]>,chain:Vec<Hash>}
impl DbReachabilityStore{
 fn empty()->Self{Self{ids:HashMap::new(),keys:Vec::new(),past:Vec::new(),chain:Vec::new()}}
 fn with_block_level(_:Arc<DB>,_:CachePolicy,_:CachePolicy,_:BlockLevel)->Self{Self::empty()}
 fn with_block_level_retry(db:Arc<DB>,a:CachePolicy,b:CachePolicy,l:BlockLevel,_:u8)->Self{Self::with_block_level(db,a,b,l)}
 fn has(&self,h:Hash)->StoreResult<bool>{Ok(self.ids.contains_key(&h))}
 fn add(&mut self,h:Hash,sp:Hash,merges:&[Hash])->StoreResult<()>{
  if self.ids.contains_key(&h)||self.keys.len()==REACH_MAX{return Err(StoreError::Conflict)}
  let mut p=[0u64;WORDS];let i=self.keys.len();
  if h!=ORIGIN{for z in std::iter::once(&sp).chain(merges.iter()){let j=*self.ids.get(z).ok_or(StoreError::Missing)?;for w in 0..WORDS{p[w]|=self.past[j][w]}}}
  p[i/64]|=1u64<<(i%64);self.ids.insert(h,i);self.keys.push(h);self.past.push(p);self.chain.push(sp);Ok(())
 }
 fn parent(&self,h:Hash)->StoreResult<Hash>{Ok(self.chain[*self.ids.get(&h).ok_or(StoreError::Missing)?])}
 fn ancestor(&self,a:Hash,b:Hash)->StoreResult<bool>{let i=*self.ids.get(&a).ok_or(StoreError::Missing)?;let j=*self.ids.get(&b).ok_or(StoreError::Missing)?;Ok(self.past[j][i/64]&(1u64<<(i%64))!=0)}
 fn chain(&self,a:Hash,b:Hash)->StoreResult<bool>{if !self.has(a)?||!self.has(b)?{return Err(StoreError::Missing)}let mut c=b;for _ in 0..self.keys.len(){if c==a{return Ok(true)}if c==ORIGIN{return Ok(false)}c=self.parent(c)?}Err(StoreError::Conflict)}
}
// Actual archive pins earlier independently measured level for every
// header; no proof hash recomputation in this fixture. Non-genesis fixed
// PoW always returns false here (fail closed). Original skip-PoW archived
// profile ignores that flag; a non-skip fixture cannot be accepted.
fn calc_block_level(h:&Header,max:u8)->u8{assert!(h.measured_level<=max);h.measured_level}
fn calc_block_level_check_pow(h:&Header,max:u8)->(u8,bool){(calc_block_level(h,max),h.parents_by_level.is_empty())}
#[derive(Debug)]enum ProofInternalError{BlockAtDepth(String),NotEnoughHeadersToBuildProof(String)}
impl fmt::Display for ProofInternalError{fn fmt(&self,f:&mut fmt::Formatter<'_>)->fmt::Result{write!(f,"{:?}",self)}}
type ProofInternalResult<T>=Result<T,ProofInternalError>;
#[derive(Debug,Copy,Clone,Eq,PartialEq)]enum ProofWeakness{InsufficientBlueWork,NotEnoughHeaders}
#[derive(Debug)]enum RuleError{OriginParent,TooManyParents(usize,usize)}
#[derive(Debug)]enum PruningImportError{
 ProofNotEnoughLevels(usize),PruningProofNotEnoughHeaders,PruningProofWrongBlockLevel(Hash,BlockLevel,BlockLevel),ProofOfWorkFailed(Hash,BlockLevel),
 PruningProofHeaderWithNoKnownParents(Hash,BlockLevel),PruningProofInconsistentBlueWork(Hash,BlockLevel),PruningProofDuplicateHeaderAtLevel(Hash,BlockLevel),
 PruningProofInvalidParentsRelation(Hash,Hash,Hash,BlockLevel),PruningProofReachabilityError(Hash,BlockLevel,String),PruningProofMissingBlockAtDepthMFromNextLevel(BlockLevel,BlockLevel),
 PruningProofSelectedTipIsNotThePruningPoint(Hash,BlockLevel),PruningProofSelectedTipNotParentOfPruningPoint(Hash,BlockLevel),PruningProofSelectedTipNotLast(Hash,Hash,BlockLevel),
 PruningProofSelectedTipNotEnoughBlueScore(Hash,BlockLevel,u64),BlueScoreTooLarge(Hash,u64,u64),DaaScoreTooLarge(Hash,u64,u64),NonGenesisParentlessHeader(Hash),PruningImportRuleError(RuleError),
}
impl From<RuleError> for PruningImportError{fn from(e:RuleError)->Self{Self::PruningImportRuleError(e)}}
type PruningImportResult<T>=Result<T,PruningImportError>;
include!("descriptor.rs");
struct PruningStore(Option<Arc<PruningProofDescriptor>>);
impl PruningStore{fn pruning_proof_descriptor(&self)->StoreResult<Arc<PruningProofDescriptor>>{self.0.clone().ok_or(StoreError::Missing)}
 fn set_pruning_proof_descriptor(&mut self,x:PruningProofDescriptor)->StoreResult<()>{self.0=Some(Arc::new(x));Ok(())}}
struct PruningProofManager{
 genesis_hash:Hash,max_block_level:u8,pruning_proof_m:u64,ghostdag_k:KType,max_block_parents:u8,skip_proof_of_work:bool,
 pruning_point_store:RwLock<PruningStore>,headers_store:Arc<DbHeadersStore>,reachability_service:MTReachabilityService<DbReachabilityStore>,parents_manager:ParentsManager,is_consensus_exiting:Arc<AtomicBool>
}
include!("manager_selected.rs");
include!("build_selected.rs");
// Extracted validator uses atomic Ordering; the numeric Hash/work ordering
// in the outer adapter is independent.
mod validate_reference{
 use super::*;use std::sync::atomic::Ordering;
 include!("validate_selected.rs");
 pub(super) fn open(m:&PruningProofManager,p:&PruningPointProof)->Result<ProofContext,PruningImportError>{
  for h in p.iter().flatten(){validate_header_scores(h)?}
  match ProofContext::from_proof(m,p,false)?{ControlFlow::Continue(c)=>Ok(c),ControlFlow::Break(_)=>panic!("test interrupted")}
 }
 pub(super) fn compare(m:&PruningProofManager,d:ProofContext,c:ProofContext,dw:BlueWorkType,cw:BlueWorkType)->Result<(),ProofWeakness>{m.compare_proofs_inner(d,c,dw,cw)}
 pub(super) fn report(c:&ProofContext,l:u8)->(Hash,BlueWorkType,u64,Hash){let x=c.level(l);let w=x.ghostdag_store.get_blue_work(x.selected_tip).unwrap();(x.selected_tip,w,x.blue_score(),x.ghostdag_store.block_at_depth(x.selected_tip,16).unwrap())}
 pub(super) fn data(c:&ProofContext,l:u8,h:Hash)->Arc<GhostdagData>{c.level(l).ghostdag_store.get_data(h).unwrap()}
 pub(super) fn detail(d:&ProofContext,c:&ProofContext,dw:BlueWorkType,cw:BlueWorkType,m:u64,max:u8)->Option<(u8,Hash,BlueWorkType,BlueWorkType,BlueWorkType,BlueWorkType)>{
  for l in 0..=max{let cc=c.level(l);let dd=d.level(l);if cc.blue_score()<2*m{continue};if let Some(a)=ProofLevelContext::find_common_ancestor(&cc,&dd){
   let dp=dw.saturating_sub(d.pp_header.blue_work);let cp=cw.saturating_sub(c.pp_header.blue_work);
   return Some((l,a,dd.blue_work_diff(a),cc.blue_work_diff(a),dp,cp))
  }}None
 }
 pub(super) fn result_with_detail(m:&PruningProofManager,d:&PruningPointProof,c:&PruningPointProof,dw:BlueWorkType,cw:BlueWorkType)->(Result<(),ProofWeakness>,Option<(u8,Hash,BlueWorkType,BlueWorkType,BlueWorkType,BlueWorkType)>){
  let d=open(m,d).unwrap();let c=open(m,c).unwrap();let detail=detail(&d,&c,dw,cw,m.pruning_proof_m,m.max_block_level);(compare(m,d,c,dw,cw),detail)
 }
}
fn behex<const N:usize>(s:&str)->[u8;N]{assert_eq!(s.len(),N*2);let mut a=[0u8;N];for i in 0..N{a[i]=u8::from_str_radix(&s[2*i..2*i+2],16).unwrap()}a}
fn num(it:&mut std::str::SplitWhitespace<'_>)->u64{it.next().unwrap().parse().unwrap()}
fn vecn(it:&mut std::str::SplitWhitespace<'_>,max:u64)->Vec<u64>{let c=num(it);assert!(c<=max);(0..c).map(|_|num(it)).collect()}
fn ids(v:&[u64],keys:&[Hash])->Vec<Hash>{v.iter().map(|x|keys[*x as usize]).collect()}
fn ord(h:Hash,ix:&BlockHashMap<u64>)->u64{if h==ORIGIN||h==blockhash::NONE{u64::MAX}else{ix[&h]}}
fn le(w:&mut Vec<u8>,n:u64){w.extend(n.to_le_bytes())}
fn list(w:&mut Vec<u8>,v:impl IntoIterator<Item=u64>){let v:Vec<_>=v.into_iter().collect();le(w,v.len()as u64);for x in v{le(w,x)}}
fn main(){
 let args:Vec<_>=std::env::args().collect();assert_eq!(args.len(),3);let text=std::fs::read_to_string(&args[1]).unwrap();let out=Path::new(&args[2]);let mut it=text.split_whitespace();
 assert_eq!(it.next(),Some("KBPRST01"));let n=num(&mut it);assert_eq!(n,3056);let mut keys=Vec::new();let mut hs=Vec::new();
 let db=Arc::new(DB);let cp=CachePolicy::Count(32);let hdr=Arc::new(DbHeadersStore::new(db.clone(),cp,cp));let mut reach=DbReachabilityStore::empty();reachability::init(&mut reach).unwrap();
 for i in 0..n{
  let id=Hash(behex(it.next().unwrap()));keys.push(id);let score=num(&mut it);let work=Uint192::from_be_bytes(behex(it.next().unwrap()));let bits=num(&mut it)as u32;let daa=num(&mut it);let level=num(&mut it)as u8;let point=num(&mut it);let count=num(&mut it);assert!(count<=255);
  let mut parents=Vec::new();for _ in 0..count{let p=vecn(&mut it,n);assert!(p.iter().all(|x|*x<i));parents.push(ids(&p,&keys))}
  let p=if point==n{blockhash::NONE}else{keys[point as usize]};
  let h=Arc::new(Header{hash:id,blue_score:score,blue_work:work,bits,daa_score:daa,parents_by_level:ParentLevels(parents),measured_level:level,pruning_point:p});
  if i==0{assert!(h.direct_parents().is_empty());reach.add(id,ORIGIN,&[]).unwrap()}else{let directs=h.direct_parents();reach.add(id,directs[0],&directs[1..]).unwrap()}
  hdr.insert(id,h.clone(),level).unwrap();hs.push(h);
 }
 let ix:BlockHashMap<u64>=keys.iter().copied().enumerate().map(|(i,h)|(h,i as u64)).collect();assert_eq!(ix.len(),n as usize);
 let genesis=keys[0];
 let mut ppm=PruningProofManager{genesis_hash:genesis,max_block_level:254,pruning_proof_m:16,ghostdag_k:20,max_block_parents:81,skip_proof_of_work:true,pruning_point_store:RwLock::new(PruningStore(None)),headers_store:hdr.clone(),reachability_service:MTReachabilityService::new(Arc::new(RwLock::new(reach))),parents_manager:ParentsManager{genesis_hash:genesis},is_consensus_exiting:Arc::new(AtomicBool::new(false))};
 let points=num(&mut it);let mut proofs=Vec::new();let mut relays=Vec::new();
 let mut result=b"KBPRDO01".to_vec();le(&mut result,points);
 for _ in 0..points{
  let point=num(&mut it);let relay=num(&mut it);assert_eq!(hs[relay as usize].pruning_point,keys[point as usize]);
  assert!(ppm.reachability_service.is_chain_ancestor_of(keys[point as usize],keys[relay as usize]));
  ATTEMPTS.with(|v|v.borrow_mut().clear());
  let prev=ppm.pruning_point_store.read().pruning_proof_descriptor().ok();let proof=ppm.build_pruning_point_proof(keys[point as usize]);let desc=ppm.pruning_point_store.read().pruning_proof_descriptor().unwrap();
  assert_eq!(desc.pruning_point,keys[point as usize]);assert_eq!(proof.len(),255);
  // Exact original cached descriptor fast path must reconstruct identical
  // ordered hash roster, with no new candidate attempts.
  let first_attempts=ATTEMPTS.with(|v|v.borrow().clone());let again=ppm.build_pruning_point_proof(keys[point as usize]);
  assert_eq!(proof,again);assert_eq!(ATTEMPTS.with(|v|v.borrow().len()),first_attempts.len());
  let ctx=validate_reference::open(&ppm,&proof).unwrap();
  le(&mut result,point);le(&mut result,relay);le(&mut result,proof.len()as u64);
  let mut next=None;
  // Each original validator's level color data, high-to-low, with
  // original builder descriptor and observed debug attempt records.
  for l in (0..=254u8).rev(){
   let j=l as usize;let (tip,work,score,anchor)=validate_reference::report(&ctx,l);
   assert_eq!(tip,desc.tips[j]);assert_eq!(proof[j][0].hash,desc.roots[j]);assert_eq!(proof[j].len()as u64,desc.counts[j]);
   let required=next.unwrap_or(tip);
   // Original builder realization has no ORIGIN Ghostdag row. Original
   // incoming validation roots through synthetic ORIGIN (blue [ORIGIN]).
   // Re-run the identical original level method to compare actual builder
   // per-row coloring and independently crosscheck validator normalization.
   let built=ppm.calc_level_proof_context(&hdr.get_header_with_block_level(keys[point as usize]).unwrap(),l,next,prev.as_ref().map(|d|d.tips[j]),prev.as_ref().map(|d|d.roots[j]),db.clone()).unwrap();
   assert_eq!((built.tip,built.root,built.count),(tip,desc.roots[j],desc.counts[j]));
   assert_eq!(built.ghostdag_store.block_at_depth(tip,16).unwrap(),anchor);next=Some(anchor);
   let attempts=first_attempts.iter().filter(|(_,lev,_)|*lev==l).count()as u64;
   for z in [l as u64,ord(tip,&ix),ord(desc.roots[j],&ix),desc.counts[j],ord(required,&ix),ord(anchor,&ix),score,attempts]{le(&mut result,z)}
   result.extend(work.to_be_bytes());
   for h in &proof[j]{
    let v=validate_reference::data(&ctx,l,h.hash);let g=built.ghostdag_store.get_data(h.hash).unwrap();
    assert_eq!((v.blue_score,v.blue_work,v.selected_parent),(g.blue_score,g.blue_work,g.selected_parent));
    assert_eq!(v.mergeset_reds,g.mergeset_reds);
    if h.hash==built.root{assert_eq!(v.mergeset_blues.as_slice(),[ORIGIN]);assert!(g.mergeset_blues.is_empty())}else{assert_eq!(v.mergeset_blues,g.mergeset_blues)}

    le(&mut result,ord(h.hash,&ix));le(&mut result,ord(g.selected_parent,&ix));le(&mut result,g.blue_score);result.extend(g.blue_work.to_be_bytes());
    list(&mut result,g.mergeset_blues.iter().map(|p|ord(*p,&ix)));list(&mut result,g.mergeset_reds.iter().map(|p|ord(*p,&ix)));
   }
  }
  println!("original builder/validator point={point} relay={relay} references={} attempts={}",desc.counts.iter().sum::<u64>(),first_attempts.len());
  proofs.push(proof);relays.push(relay);
 }
 std::fs::write(out.join("descriptors.bin"),result).unwrap();
 let pairs=num(&mut it);let mut result=b"KBPRCMP1".to_vec();le(&mut result,pairs);
 for _ in 0..pairs{
  let di=num(&mut it);let ci=num(&mut it);let dr=relays[di as usize];let cr=relays[ci as usize];let (verdict,detail)=validate_reference::result_with_detail(&ppm,&proofs[di as usize],&proofs[ci as usize],hs[dr as usize].blue_work,hs[cr as usize].blue_work);
  le(&mut result,di);le(&mut result,ci);result.push(match verdict{Ok(())=>0,Err(ProofWeakness::InsufficientBlueWork)=>1,Err(ProofWeakness::NotEnoughHeaders)=>2});
  match detail{None=>result.push(0),Some((l,a,dd,cd,dp,cp))=>{result.push(1);result.push(l);le(&mut result,ord(a,&ix));for w in [dd,cd,dp,cp,dd.saturating_add(dp),cd.saturating_add(cp)]{result.extend(w.to_be_bytes())}}}
 }
 std::fs::write(out.join("comparison.bin"),result).unwrap();
 // Actual original incoming proof shape, canonical level and score guards.
 // These are mutations of exact archived proof fixture; not alternate
 // valid headers or current authority.
 let mut controls=b"KBPRNEG1".to_vec();let proof=&proofs[2];let mut bad=proof.clone();
 bad.pop();assert!(matches!(validate_reference::open(&ppm,&bad),Err(PruningImportError::ProofNotEnoughLevels(255))));controls.push(1);
 bad=proof.clone();bad[0].clear();assert!(matches!(validate_reference::open(&ppm,&bad),Err(PruningImportError::PruningProofNotEnoughHeaders)));controls.push(1);
 bad=proof.clone();let repeated=bad[0][1].clone();bad[0].insert(2,repeated);assert!(matches!(validate_reference::open(&ppm,&bad),Err(PruningImportError::PruningProofDuplicateHeaderAtLevel(_,0))));controls.push(1);
 bad=proof.clone();bad[254][0]=hs[602].clone();assert!(matches!(validate_reference::open(&ppm,&bad),Err(PruningImportError::PruningProofWrongBlockLevel(_,_,254))));controls.push(1);
 bad=proof.clone();let mut h=(*bad[0][0]).clone();h.blue_score=IMPORT_SCORE_LIMIT;bad[0][0]=Arc::new(h);assert!(matches!(validate_reference::open(&ppm,&bad),Err(PruningImportError::BlueScoreTooLarge(_,_,_))));controls.push(1);
 bad=proof.clone();let mut h=(*bad[0][0]).clone();h.daa_score=IMPORT_SCORE_LIMIT;bad[0][0]=Arc::new(h);assert!(matches!(validate_reference::open(&ppm,&bad),Err(PruningImportError::DaaScoreTooLarge(_,_,_))));controls.push(1);
 ppm.skip_proof_of_work=false;assert!(matches!(validate_reference::open(&ppm,proof),Err(PruningImportError::ProofOfWorkFailed(_,_))));controls.push(1);ppm.skip_proof_of_work=true;
 // Genesis descriptor special case and original no-common fallback.
 let gp=ppm.build_pruning_point_proof(genesis);assert_eq!(gp.len(),255);assert!(gp.iter().all(|x|x.len()==1&&x[0].hash==genesis));controls.push(1);
 let (v,a)=validate_reference::result_with_detail(&ppm,&gp,&proofs[0],hs[1].blue_work,hs[relays[0]as usize].blue_work);assert!(v.is_ok()&&a.is_none());controls.push(1);
 let (v,a)=validate_reference::result_with_detail(&ppm,&proofs[0],&gp,hs[relays[0]as usize].blue_work,hs[1].blue_work);assert!(v==Err(ProofWeakness::NotEnoughHeaders)&&a.is_none());controls.push(1);
 let (v,a)=validate_reference::result_with_detail(&ppm,&gp,&gp,hs[1].blue_work,hs[1].blue_work);assert!(v.is_ok()&&a.is_none());controls.push(1);
 std::fs::write(out.join("controls.bin"),controls).unwrap();
 assert!(it.next().is_none());println!("original compact proof methods complete points={points} pairs={pairs}");
}
