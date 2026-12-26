// Std-only original selective control-flow differential. All statuses,
// validation outcomes and retention visitation are explicit model inputs.
// No actual consensus DB, state writer, transaction validator or peer.
#![allow(dead_code,unused_variables)]
use std::{collections::{HashSet,HashMap,hash_map::Entry::Vacant},sync::{Arc,atomic::{AtomicU64,Ordering}},cell::{Cell,RefCell},path::Path};
#[derive(Clone,Copy,Hash,Eq,PartialEq,Debug,Ord,PartialOrd)]struct Hash([u8;32]);
type BlockHashSet=HashSet<Hash>;type BlockHashMap<T>=HashMap<Hash,T>;type BlockLevel=u8;
#[derive(Clone)]struct ParentLevels(Vec<Vec<Hash>>);impl ParentLevels{fn get(&self,i:usize)->Option<&[Hash]>{self.0.get(i).map(|v|v.as_slice())}fn is_empty(&self)->bool{self.0.is_empty()}}
#[derive(Clone)]struct Header{hash:Hash,parents_by_level:ParentLevels}impl Header{fn direct_parents(&self)->&[Hash]{self.parents_by_level.get(0).unwrap_or(&[])}}
#[derive(Clone)]struct HeaderWithLevel{header:Arc<Header>,block_level:u8}
struct HeaderStore(HashMap<Hash,HeaderWithLevel>);impl HeaderStore{fn get_header_with_block_level(&self,h:Hash)->Option<HeaderWithLevel>{self.0.get(&h).cloned()}}
struct ParentsManager{genesis_hash:Hash}
struct TrustedHeader{header:Arc<Header>}
struct Legacy{hash:Hash}
struct Data{anticone:Vec<Hash>,daa_window_blocks:Vec<TrustedHeader>,ghostdag_blocks:Vec<Legacy>,header_only_chain_segment:Vec<Hash>}
type Proof=Vec<Vec<Arc<Header>>>;
trait CollectVec:Iterator+Sized{fn collect_vec(self)->Vec<Self::Item>{self.collect()}}impl<I:Iterator>CollectVec for I{}
struct PruningRolesRef<'a>{headers_store:&'a HeaderStore,parents_manager:ParentsManager,history:BlockHashSet}impl PruningRolesRef<'_>{fn past_pruning_points(&self)->BlockHashSet{self.history.clone()}}
#[derive(Clone,Copy,Debug)]struct StoreError;
trait Optional<T>{fn optional(self)->Result<Option<T>,StoreError>;}impl<T>Optional<T> for Result<T,StoreError>{fn optional(self)->Result<Option<T>,StoreError>{Ok(self.ok())}}
#[derive(Default)]struct StatusStore(RefCell<HashMap<Hash,BlockStatus>>);impl StatusStore{
 fn get(&self,h:Hash)->Result<BlockStatus,StoreError>{self.0.borrow().get(&h).copied().ok_or(StoreError)}
 fn set(&self,h:Hash,s:BlockStatus)->Result<(),StoreError>{self.0.borrow_mut().insert(h,s);Ok(())}
 fn set_batch(&self,_:&mut (),h:Hash,s:BlockStatus)->Result<(),StoreError>{self.set(h,s)}
 fn delete_batch(&self,_:&mut (),h:Hash)->Result<(),StoreError>{self.0.borrow_mut().remove(&h);Ok(())}
}
struct Lock<T>(T);impl<T>Lock<T>{fn read(&self)->&T{&self.0}fn write(&self)->&T{&self.0}}struct PruningLock;impl PruningLock{fn blocking_read(&self){}}
#[derive(Debug)]enum ConsensusError{HeaderNotFound(Hash),MissingData(Hash)}
struct GdStore(bool);impl GdStore{fn has(&self,_:Hash)->Result<bool,StoreError>{Ok(self.0)}}
struct ExistenceRef<'a>{statuses_store:Lock<&'a StatusStore>,ghostdag_store:GdStore}
#[derive(Debug,Clone)]enum RuleError{KnownInvalid,WrongBlockVersion(u16,u16),MissingParents(Vec<Hash>),InvalidParent(Hash),PreFault,InsufficientDaaWindowSize(usize),BadMerkleRoot(Hash,Hash),PrunedBlock,OtherBody}
type BlockProcessResult<T>=Result<T,RuleError>;
#[derive(Clone)]struct Block{header:Arc<Header>,transactions:Arc<Vec<u64>>,header_only:bool}impl Block{fn hash(&self)->Hash{self.header.hash}fn is_header_only(&self)->bool{self.header_only}}
#[derive(Default)]struct Counters{header_counts:AtomicU64,dep_counts:AtomicU64,body_counts:AtomicU64,txs_counts:AtomicU64,storage_mass_counts:AtomicU64,compute_mass_counts:AtomicU64,transient_mass_counts:AtomicU64}
struct HeaderProcessingContext{hash:Hash}
struct HeaderProcessor<'a>{statuses_store:Lock<&'a StatusStore>,pruning_lock:PruningLock,counters:Counters,trace:&'a Cell<u64>,fault:u64}
impl HeaderProcessor<'_>{
 fn mark(&self,n:u64){self.trace.set(self.trace.get()|n)}
 fn validate_header_in_isolation(&self,_:&Header)->BlockProcessResult<u8>{self.mark(1);if self.fault==1{Err(RuleError::WrongBlockVersion(0,2))}else{Ok(0)}}
 fn validate_parent_relations(&self,h:&Header)->BlockProcessResult<()>{self.mark(2);self.check_parents_exist(h)}
 fn build_processing_context(&self,h:&Arc<Header>,_:u8)->HeaderProcessingContext{self.mark(4);HeaderProcessingContext{hash:h.hash}}
 fn ghostdag(&self,_:&mut HeaderProcessingContext){self.mark(8)}
 fn pre_pow_validation(&self,_:&mut HeaderProcessingContext,_:&Header)->BlockProcessResult<()>{self.mark(16);if self.fault==2{Err(RuleError::PreFault)}else{Ok(())}}
 fn post_pow_validation(&self,_:&mut HeaderProcessingContext,_:&Header)->BlockProcessResult<()>{self.mark(32);if self.fault==3{Err(RuleError::InsufficientDaaWindowSize(7))}else{Ok(())}}
 // Only a model status & trace; original data-writing commit methods are
 // deliberately NOT invoked or represented as physical writes.
 fn commit_header(&self,c:HeaderProcessingContext,_:&Header){self.mark(64);self.statuses_store.0.set(c.hash,StatusHeaderOnly).unwrap()}
 fn commit_trusted_header(&self,c:HeaderProcessingContext,_:&Header){self.mark(128);self.statuses_store.0.set(c.hash,StatusHeaderOnly).unwrap()}
}
struct ContextualMass{storage_mass:u64}struct NonContextualMass{compute_mass:u64,transient_mass:u64}struct Mass{contextual:ContextualMass,non_contextual:NonContextualMass}
struct BlockAddedNotification;impl BlockAddedNotification{fn new(_:Block)->Self{Self}}enum Notification{BlockAdded(BlockAddedNotification)}
struct NotificationRoot<'a>(&'a Cell<u64>);impl NotificationRoot<'_>{fn notify(&self,_:Notification)->Result<(),StoreError>{self.0.set(self.0.get()|8192);Ok(())}}
// Original methods refer to Arc<BlockBodyProcessor> without a lifetime;
// use owned Rc-style modeled stores with explicit clone, no network.
struct BlockBodyProcessor{statuses_store:Lock<Arc<StatusStore>>,pruning_lock:PruningLock,counters:Counters,trace:Arc<Cell<u64>>,fault:u64,notification_root:BodyNotify}
struct BodyNotify(Arc<Cell<u64>>);impl BodyNotify{fn notify(&self,_:Notification)->Result<(),StoreError>{self.0.set(self.0.get()|8192);Ok(())}}
impl BlockBodyProcessor{
 fn mark(&self,n:u64){self.trace.set(self.trace.get()|n)}
 fn validate_body_in_isolation(&self,_:&Block)->BlockProcessResult<Mass>{self.mark(256);match self.fault{1=>Err(RuleError::BadMerkleRoot(Hash([1;32]),Hash([2;32]))),2=>Err(RuleError::PrunedBlock),3=>Err(RuleError::OtherBody),_=>Ok(Mass{contextual:ContextualMass{storage_mass:0},non_contextual:NonContextualMass{compute_mass:0,transient_mass:0}})}}
 fn check_coinbase_blue_score_and_subsidy(&self,_:&Block)->BlockProcessResult<()>{self.mark(1024);if self.fault==4{Err(RuleError::OtherBody)}else{Ok(())}}
 fn check_block_transactions_in_context(&self,_:&Block)->BlockProcessResult<()>{self.mark(2048);if self.fault==5{Err(RuleError::OtherBody)}else{Ok(())}}
 fn commit_body(&self,h:Hash,_:&[Hash],_:Arc<Vec<u64>>){self.mark(4096);self.statuses_store.0.set(h,BlockStatus::StatusUTXOPendingVerification).unwrap()}
}
include!("original_selected.rs");
use BlockStatus::{StatusInvalid,StatusHeaderOnly};
fn code(s:Option<BlockStatus>)->u64{match s{None=>0,Some(BlockStatus::StatusInvalid)=>1,Some(BlockStatus::StatusHeaderOnly)=>2,Some(BlockStatus::StatusUTXOPendingVerification)=>3,Some(BlockStatus::StatusDisqualifiedFromChain)=>4,Some(BlockStatus::StatusUTXOValid)=>5}}
fn st(s:u64)->Option<BlockStatus>{match s{0=>None,1=>Some(BlockStatus::StatusInvalid),2=>Some(BlockStatus::StatusHeaderOnly),3=>Some(BlockStatus::StatusUTXOPendingVerification),4=>Some(BlockStatus::StatusDisqualifiedFromChain),5=>Some(BlockStatus::StatusUTXOValid),_=>panic!()}}
fn errcode(e:&RuleError,header:bool)->u64{match e{RuleError::KnownInvalid=>1,RuleError::WrongBlockVersion(..)=>2,RuleError::MissingParents(_)=>if header{3}else{10},RuleError::InvalidParent(_)=>4,RuleError::PreFault=>5,RuleError::InsufficientDaaWindowSize(_)=>6,RuleError::BadMerkleRoot(..)=>7,RuleError::PrunedBlock=>8,RuleError::OtherBody=>9}}
fn exists_code(s:&StatusStore,h:Hash,gd:bool,check:bool)->u64{match (ExistenceRef{statuses_store:Lock(s),ghostdag_store:GdStore(gd)}).validate_block_exists(h,check){Err(ConsensusError::HeaderNotFound(_))=>0,Err(ConsensusError::MissingData(_))=>1,Ok(())=>2}}
fn le(w:&mut Vec<u8>,n:u64){w.extend(n.to_le_bytes())}
fn num(it:&mut std::str::SplitWhitespace<'_>)->u64{it.next().unwrap().parse().unwrap()}
fn hex(s:&str)->Hash{assert_eq!(s.len(),64);let mut v=[0;32];for i in 0..32{v[i]=u8::from_str_radix(&s[2*i..2*i+2],16).unwrap()}Hash(v)}
fn rows(it:&mut std::str::SplitWhitespace<'_>,n:u64)->Vec<u64>{let count=num(it);assert!(count<=n);(0..count).map(|_|{let x=num(it);assert!(x<n);x}).collect()}
fn main(){
 let args:Vec<_>=std::env::args().collect();assert_eq!(args.len(),3);let raw=std::fs::read_to_string(&args[1]).unwrap();let out=Path::new(&args[2]);let mut it=raw.split_whitespace();assert_eq!(it.next(),Some("KBRET001"));let n=num(&mut it);assert_eq!(n,1053);let mut ids=Vec::new();let mut headers=HashMap::new();
 for _ in 0..n{let id=hex(it.next().unwrap());ids.push(id);let lv=num(&mut it)as u8;let m=num(&mut it);assert!(m<=255);let parents=(0..m).map(|_|rows(&mut it,n).into_iter().map(|j|ids[j as usize]).collect()).collect();let h=Arc::new(Header{hash:id,parents_by_level:ParentLevels(parents)});headers.insert(id,HeaderWithLevel{header:h,block_level:lv});}
 let hs=HeaderStore(headers);let at=|j:u64|ids[j as usize];let to_hashes=|r:Vec<u64>|r.into_iter().map(at).collect::<Vec<_>>();let cases=num(&mut it);assert_eq!(cases,2);
 for _ in 0..cases{
  let point=num(&mut it);let relay=num(&mut it);let full=to_hashes(rows(&mut it,n));let meta=to_hashes(rows(&mut it,n));let legacy=to_hashes(rows(&mut it,n));let tail=to_hashes(rows(&mut it,n));let hist=to_hashes(rows(&mut it,n));
  let data=Data{anticone:full,daa_window_blocks:meta.iter().map(|h|TrustedHeader{header:hs.get_header_with_block_level(*h).unwrap().header}).collect(),ghostdag_blocks:legacy.iter().map(|h|Legacy{hash:*h}).collect(),header_only_chain_segment:tail};
  let proof:Proof=(0..255).map(|_|to_hashes(rows(&mut it,n)).iter().map(|h|hs.get_header_with_block_level(*h).unwrap().header).collect()).collect();
  let r=PruningRolesRef{headers_store:&hs,parents_manager:ParentsManager{genesis_hash:ids[0]},history:hist.into_iter().collect()};
  let (keep_blocks,keep_relations,keep_headers)=r.roles(&proof,&data);let mut wire=b"KBROLE01".to_vec();let mut p=b"KBRETM01".to_vec();let mut v=b"KBSTAT01".to_vec();for x in [point,relay,relay+1]{le(&mut wire,x);le(&mut p,x);le(&mut v,x)}
  for j in 0..=relay{let current=at(j);let full=keep_blocks.contains(&current);let affiliate=keep_relations.get(&current).copied();let history=keep_headers.contains(&current);le(&mut wire,j);wire.extend(current.0);for x in [full as u64,affiliate.map(u64::from).unwrap_or(65535),history as u64]{le(&mut wire,x)}
   for status in 0..6{for visited in [false,true]{let store=StatusStore::default();if let Some(s)=st(status){store.set(current,s).unwrap()};let (model_status,mask)=retention_project(current,visited,&keep_blocks,&keep_relations,&keep_headers,&store);for x in [j,status,visited as u64,code(model_status),mask]{le(&mut p,x)}
    let ex0=exists_code(&store,current,mask&2!=0,false);let ex1=exists_code(&store,current,mask&2!=0,true);for x in [j,status,visited as u64,ex0,ex1]{le(&mut v,x)}
   }}
  }
  std::fs::write(out.join(format!("roles-{point}.bin")),wire).unwrap();std::fs::write(out.join(format!("project-{point}.bin")),p).unwrap();std::fs::write(out.join(format!("exists-{point}.bin")),v).unwrap();
 }
 let sc=num(&mut it);let mut w=b"KBDISP01".to_vec();le(&mut w,sc);for _ in 0..sc{
  let row=num(&mut it);let init=num(&mut it);let parent=num(&mut it);let trusted=num(&mut it)!=0;let header_only=num(&mut it)!=0;let hf=num(&mut it);let bf=num(&mut it);let id=at(row);let header=hs.get_header_with_block_level(id).unwrap().header;let store=Arc::new(StatusStore::default());if let Some(x)=st(init){store.set(id,x).unwrap()};for p in header.direct_parents(){if let Some(x)=st(parent){store.set(*p,x).unwrap()}}
  let b=Block{header,transactions:Arc::new(if header_only{vec![]}else{vec![0]}),header_only};let task=if trusted{BlockTask::Trusted{block:b}}else{BlockTask::Ordinary{block:b}};
  let tr=Arc::new(Cell::new(0));let hp=HeaderProcessor{statuses_store:Lock(&store),pruning_lock:PruningLock,counters:Counters::default(),trace:&tr,fault:hf};let res=hp.process_header(&task);let hcode=match &res{Ok(_)=>0,Err(x)=>errcode(x,true)};let mut bcode=11;let mut ba=false;let mut vf=false;
  if !header_short_circuit(&res,&task){ba=true;let bp=Arc::new(BlockBodyProcessor{statuses_store:Lock(store.clone()),pruning_lock:PruningLock,counters:Counters::default(),trace:tr.clone(),fault:bf,notification_root:BodyNotify(tr.clone())});let res=bp.process_body(task.block(),task.is_trusted());bcode=match &res{Ok(_)=>0,Err(x)=>errcode(x,false)};if !body_short_circuit(&res,&task){vf=true;tr.set(tr.get()|16384)}}
  let trace=tr.get();for x in [row,init,parent,trusted as u64,header_only as u64,hf,bf,hcode,bcode,code(store.get(id).ok()),trace,(trace&1!=0)as u64,(trace&64!=0)as u64,ba as u64,vf as u64]{le(&mut w,x)}
 }
 assert!(it.next().is_none());std::fs::write(out.join("dispatch.bin"),w).unwrap();println!("original selected retention/status methods: {cases} original role sets, {sc} modeled status dispatches");
}
