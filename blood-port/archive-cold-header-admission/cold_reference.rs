// Exact selected original processor methods, semantic no-DB adapters.
// Fixed proof bytes independently computed/pinned; no original mining.
mod cold {
 use super::*;
 use std::cell::{Cell,RefCell};
 use std::sync::atomic::{AtomicU64,Ordering};
 use model::stores::block_window_cache::BlockWindowHeap;
 use processes::window::DaaWindow;
 include!("blockstatus_selected.rs");
 use BlockStatus::{StatusHeaderOnly,StatusInvalid};
 #[derive(Debug)]pub enum RuleError{KnownInvalid,WrongBlockVersion(u16,u16),TimeTooFarIntoTheFuture(u64,u64),NoParents,TooManyParents(usize,usize),OriginParent,InvalidPoW,MissingParents(Vec<Hash>),InvalidParent(Hash),InvalidParentsRelation(Hash,Hash),PruningViolation(Hash),UnexpectedHeaderDaaScore(u64,u64),UnexpectedDifficulty(Hash,u32,u32),Post(u64)}
 type BlockProcessResult<T>=Result<T,RuleError>;
 trait Optional<T>{fn optional(self)->Result<Option<T>,StoreError>;}impl<T> Optional<T>for Result<T,StoreError>{fn optional(self)->Result<Option<T>,StoreError>{Ok(self.ok())}}
 #[derive(Clone)]pub struct Header{pub hash:Hash,pub timestamp:u64,pub version:u16,pub bits:u32,pub nonce:u64,pub daa_score:u64,pub blue_score:u64,pub blue_work:Uint192,pub parents_by_level:post_elected::Header}
 impl Header{fn direct_parents(&self)->&[Hash]{self.parents_by_level.direct_parents()}}
 struct Block{header:Arc<Header>,body:bool}impl Block{fn is_header_only(&self)->bool{!self.body}}
 enum BlockTask{Ordinary{block:Block},Trusted{block:Block}}impl BlockTask{fn block(&self)->&Block{match self{Self::Ordinary{block}|Self::Trusted{block}=>block}}}
 // Exact original try_begin, adapted in-memory queue/group types (no actual workers).
 type TaskId=Hash;
 struct TaskInternal{task:Option<BlockTask>}
 struct TaskGroup{tasks:VecDeque<TaskInternal>,dependent_tasks:Vec<Hash>}
 struct Lock<T>(std::sync::Mutex<T>);impl<T> Lock<T>{fn lock(&self)->std::sync::MutexGuard<'_,T>{self.0.lock().unwrap()}}
 struct Dependencies{pending:Lock<HashMap<Hash,TaskGroup>>}
 include!("dependency_selected.rs");
 fn first_wait(h:&Header,pending:usize)->Option<Hash>{let p=if pending==0{None}else{Some(h.direct_parents()[pending-1])};let mut m=HashMap::new();if let Some(p)=p{m.insert(p,TaskGroup{tasks:VecDeque::new(),dependent_tasks:vec![]});}m.insert(h.hash,TaskGroup{tasks:VecDeque::from([TaskInternal{task:Some(BlockTask::Ordinary{block:Block{header:Arc::new(h.clone()),body:false}})}]),dependent_tasks:vec![]});let d=Dependencies{pending:Lock(std::sync::Mutex::new(m))};let x=d.try_begin(h.hash);if let Some(p)=p{assert!(x.is_none());assert_eq!(d.pending.lock()[&p].dependent_tasks,[h.hash]);}else{assert!(x.is_some());}p}
 struct StatusStore{known:RefCell<HashMap<Hash,BlockStatus>>,invalid:Cell<bool>}impl StatusStore{fn read(&self)->&Self{self}fn write(&self)->&Self{self}fn get(&self,h:Hash)->Result<BlockStatus,StoreError>{self.known.borrow().get(&h).copied().ok_or(StoreError)}fn set(&self,_h:Hash,s:BlockStatus)->Result<(),StoreError>{assert_eq!(s,StatusInvalid);self.invalid.set(true);Ok(())}}
 struct PruningLock;impl PruningLock{fn blocking_read(&self){}}
 struct PruningPointStore(Hash);impl PruningPointStore{fn read(&self)->&Self{self}fn pruning_point(&self)->Result<Hash,StoreError>{Ok(self.0)}}
 struct RelationsStore(HashSet<Hash>);impl RelationsStore{fn read(&self)->&Self{self}fn has(&self,h:Hash)->Result<bool,StoreError>{Ok(self.0.contains(&h))}}
 trait CV:Iterator+Sized{fn collect_vec(self)->Vec<Self::Item>{self.collect()}}impl<I:Iterator>CV for I{}
 trait Empty<T>{fn push_if_empty(self,x:T)->Self;}impl<T> Empty<T>for Vec<T>{fn push_if_empty(mut self,x:T)->Self{if self.is_empty(){self.push(x)}self}}
 struct Counter{header_counts:AtomicU64,dep_counts:AtomicU64,mergeset_counts:AtomicU64}impl Counter{fn new()->Self{Self{header_counts:AtomicU64::new(0),dep_counts:AtomicU64::new(0),mergeset_counts:AtomicU64::new(0)}}}
 struct GhostdagStore;impl GhostdagStore{fn get_data(&self,_h:Hash)->Result<Arc<GhostdagData>,StoreError>{Err(StoreError)}}
 struct GhostdagManager{g:Option<GhostdagData>,parents:Vec<Hash>,checked:Cell<bool>}impl GhostdagManager{fn ghostdag(&self,p:&[Hash])->GhostdagData{assert_eq!(p,self.parents);self.checked.set(true);self.g.clone().expect("no current ancestry authority")}}
 struct Reach<'a>{past:&'a HashMap<Hash,HashSet<Hash>>,checked:Cell<bool>}impl Reach<'_>{fn is_dag_ancestor_of(&self,a:Hash,b:Hash)->bool{self.checked.set(true);a==ORIGIN||self.past.get(&b).expect("complete-source only").contains(&a)}fn is_dag_ancestor_of_any(&self,a:Hash,b:&mut impl Iterator<Item=Hash>)->bool{b.any(|x|self.is_dag_ancestor_of(a,x))}}
 struct HeaderProcessingContext{hash:Hash,header:Arc<Header>,block_level:u8,pruning_point:Hash,known_direct_parents:BlockHashes,ghostdag_data:Option<Arc<GhostdagData>>,mergeset_non_daa:Option<BlockHashSet>,block_window_for_difficulty:Option<Arc<BlockWindowHeap>>}
 impl HeaderProcessingContext{fn new(hash:Hash,header:Arc<Header>,block_level:u8,pruning_point:Hash,known_direct_parents:BlockHashes)->Self{Self{hash,header,block_level,pruning_point,known_direct_parents,ghostdag_data:None,mergeset_non_daa:None,block_window_for_difficulty:None}}fn ghostdag_data(&self)->&Arc<GhostdagData>{self.ghostdag_data.as_ref().unwrap()}}
 struct Window<'a>{wm:Option<&'a WM>,actual_daa:Cell<Option<u64>>,bits:Cell<Option<u32>>,samples:RefCell<Vec<Hash>>}impl Window<'_>{fn block_daa_window(&self,g:&GhostdagData)->BlockProcessResult<DaaWindow>{let d=self.wm.unwrap().cold_candidate_daa(g).unwrap();self.actual_daa.set(Some(d.daa_score));Ok(d)}fn calculate_difficulty_bits(&self,g:&GhostdagData,d:&DaaWindow)->u32{let b=self.wm.unwrap().cold_candidate_bits(g,d);self.bits.set(Some(b));*self.samples.borrow_mut()=d.window.iter().map(|x|x.0.hash).collect();b}}
 // Original check_pow_and_calc_block_level's State::check_pow adapter
 // supplies only an independently evaluated immutable fixed nonce value.
 // The actual target compare and original calc_level_from_pow are executed.
 thread_local!{static CLOCK:Cell<u64>=const{Cell::new(0)};static PROOF:Cell<Uint256>=Cell::new(Uint256::ZERO);static EVAL:Cell<bool>=const{Cell::new(false)};}
 fn unix_now()->u64{CLOCK.get()}
 mod kaspa_pow {use super::*;pub struct State{proof:Uint256,bits:u32,nonce:u64}impl State{pub fn new(h:&Header)->Self{Self{proof:PROOF.get(),bits:h.bits,nonce:h.nonce}}pub fn check_pow(&self,n:u64)->(bool,Uint256){assert_eq!(n,self.nonce);EVAL.set(true);(self.proof<=Uint256::from_compact_target_bits(self.bits),self.proof)}}}
 struct HeaderProcessor<'a>{block_version:u16,timestamp_deviation_tolerance:u64,max_block_parents:u8,skip_proof_of_work:bool,max_block_level:u8,statuses_store:StatusStore,pruning_lock:PruningLock,pruning_point_store:PruningPointStore,relations_store:RelationsStore,ghostdag_store:GhostdagStore,ghostdag_manager:GhostdagManager,reachability_service:Reach<'a>,window_manager:Window<'a>,counters:Counter,post_runner:Option<post_elected::HeaderProcessor<'a>>,post_reached:Cell<bool>,committed:Cell<bool>,level:Cell<Option<u8>>}
 impl HeaderProcessor<'_>{
  fn commit_header(&self,ctx:HeaderProcessingContext,_h:&Header){self.committed.set(true);self.level.set(Some(ctx.block_level));assert!(ctx.block_window_for_difficulty.is_some());}
  fn commit_trusted_header(&self,_ctx:HeaderProcessingContext,_h:&Header){panic!("no trusted role authority")}
  fn post_pow_validation(&self,ctx:&mut HeaderProcessingContext,h:&Header)->BlockProcessResult<()>{self.post_reached.set(true);assert!(ctx.block_window_for_difficulty.is_some());self.level.set(Some(ctx.block_level));let mut c=post_elected::HeaderProcessingContext{g:(**ctx.ghostdag_data()).clone(),block_window_for_past_median_time:None,merge_depth_root:None,finality_point:None,pruning_point:ctx.pruning_point};let mut hh=h.parents_by_level.clone();hh.hash=h.hash;hh.timestamp=h.timestamp;hh.blue_score=h.blue_score;hh.blue_work=h.blue_work;let x=post_elected::code(self.post_runner.as_ref().unwrap().post_pow_validation(&mut c,&hh));if x==0{Ok(())}else{Err(RuleError::Post(x))}}
 }
 include!("processor_selected.rs");include!("pre_selected.rs");include!("pre_pow_selected.rs");
 // Gate numbers are paired with Blood generated fixtures, not status.
 fn code(r:BlockProcessResult<BlockStatus>)->u64{match r{Ok(StatusHeaderOnly)=>2,Ok(_)=>3,Err(RuleError::KnownInvalid)=>1,Err(RuleError::WrongBlockVersion(..))=>4,Err(RuleError::TimeTooFarIntoTheFuture(..))=>5,Err(RuleError::NoParents)=>6,Err(RuleError::TooManyParents(..))=>7,Err(RuleError::OriginParent)=>8,Err(RuleError::InvalidPoW)=>9,Err(RuleError::MissingParents(..))=>10,Err(RuleError::InvalidParent(..))=>11,Err(RuleError::InvalidParentsRelation(..))=>12,Err(RuleError::PruningViolation(..))=>16,Err(RuleError::UnexpectedHeaderDaaScore(..))=>17,Err(RuleError::UnexpectedDifficulty(..))=>18,Err(RuleError::Post(v))=>18+v}}
 fn status(n:u64)->Option<BlockStatus>{match n{0=>None,1=>Some(StatusInvalid),2=>Some(StatusHeaderOnly),3=>Some(BlockStatus::StatusUTXOValid),4=>Some(BlockStatus::StatusUTXOPendingVerification),5=>Some(BlockStatus::StatusDisqualifiedFromChain),_=>panic!("status")}}
 pub fn run(h:Header,proof:Uint256,clock:u64,strict:bool,own:u64,statuses:&[u64],pending:usize,body:bool,point:Hash,past:&HashMap<Hash,HashSet<Hash>>,g:Option<GhostdagData>,wm:Option<&WM>,post:Option<post_elected::HeaderProcessor>,current:bool)->(Vec<u64>,Vec<Hash>){
  CLOCK.set(clock);PROOF.set(proof);EVAL.set(false);let mut map=HashMap::new();if let Some(s)=status(own){map.insert(h.hash,s);}for(p,s)in h.direct_parents().iter().zip(statuses){if let Some(s)=status(*s){map.insert(*p,s);}}
  if let Some(_p)=first_wait(&h,pending){return (vec![0,0,0,65535,0,0,0,0,0,0,0,0,0],vec![])}
  let runner=HeaderProcessor{block_version:2,timestamp_deviation_tolerance:if current{132}else{16},max_block_parents:if current{16}else{81},skip_proof_of_work:!strict,max_block_level:if current{250}else{254},statuses_store:StatusStore{known:RefCell::new(map.clone()),invalid:Cell::new(false)},pruning_lock:PruningLock,pruning_point_store:PruningPointStore(point),relations_store:RelationsStore(map.keys().copied().collect()),ghostdag_store:GhostdagStore,ghostdag_manager:GhostdagManager{g,parents:h.direct_parents().to_vec(),checked:Cell::new(false)},reachability_service:Reach{past,checked:Cell::new(false)},window_manager:Window{wm,actual_daa:Cell::new(None),bits:Cell::new(None),samples:RefCell::new(vec![])},counters:Counter::new(),post_runner:post,post_reached:Cell::new(false),committed:Cell::new(false),level:Cell::new(None)};
  let task=BlockTask::Ordinary{block:Block{header:Arc::new(h.clone()),body}};let v=runner.process_header(&task);let missing=match &v{Err(RuleError::MissingParents(v))=>{assert_eq!(*v,h.direct_parents().iter().zip(statuses).filter(|(_,s)|**s==0).map(|(p,_)|*p).collect::<Vec<_>>());v.len()as u64},Err(RuleError::InvalidParent(v))=>{assert_eq!(Some(*v),h.direct_parents().iter().zip(statuses).find(|(_,s)|**s==1).map(|(p,_)|*p));0},_=>0};let ok=v.is_ok();let mut gate=code(v);if runner.committed.get(){assert_eq!(gate,2);gate=25};
  let measured=EVAL.get();let target=measured&&proof<=Uint256::from_compact_target_bits(h.bits);let level=if measured&&(target||!strict){calc_level_from_pow(proof,runner.max_block_level)as u64}else{65535};
  let result=vec![gate,measured as u64,target as u64,level,missing,runner.ghostdag_manager.checked.get()as u64,runner.window_manager.actual_daa.get().unwrap_or(0),runner.window_manager.bits.get().unwrap_or(0)as u64,runner.post_reached.get()as u64,runner.statuses_store.invalid.get()as u64,(ok&&body)as u64,runner.committed.get()as u64,runner.window_manager.samples.borrow().len()as u64];let samples=runner.window_manager.samples.borrow().clone();(result,samples)
 }
}
