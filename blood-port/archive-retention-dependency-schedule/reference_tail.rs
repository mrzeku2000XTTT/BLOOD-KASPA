// Complete actual source ancestry + modeled status, task and diff adapters.
// No actual consensus DB, current peer, cryptographic state validation or status.
use std::{cmp::min,collections::hash_map::Entry::{Occupied,Vacant},sync::atomic::AtomicU64};
trait TupleWindows:Iterator<Item=Hash>+Sized{fn tuple_windows(self)->std::vec::IntoIter<(Hash,Hash)>{let v:Vec<_>=self.collect();v.windows(2).map(|x|(x[0],x[1])).collect::<Vec<_>>().into_iter()}}impl<I:Iterator<Item=Hash>> TupleWindows for I{}
#[derive(Clone,Copy)]struct Reach<'a>{s:&'a Store,past:&'a HashMap<Hash,HashSet<Hash>>}
impl Reach<'_>{fn is_chain_ancestor_of(&self,a:Hash,b:Hash)->bool{self.s.is_chain_ancestor_of(a,b)}fn is_dag_ancestor_of(&self,a:Hash,b:Hash)->bool{self.past.get(&b).is_some_and(|v|v.contains(&a))}
 fn walk_back(&self,to:Hash)->Vec<Hash>{let mut j=to;let mut out=vec![];loop{out.push(j);let p=self.s.get_selected_parent(j).unwrap();if p==ORIGIN{break};j=p};out}
 fn forward_chain_iterator(&self,from:Hash,to:Hash,inclusive:bool)->std::vec::IntoIter<Hash>{let mut v=self.s.walk(from,to);if !inclusive{v.pop();}v.into_iter()}
 fn backward_chain_iterator(&self,to:Hash,from:Hash,inclusive:bool)->std::vec::IntoIter<Hash>{let mut v=self.s.walk(from,to);v.reverse();if !inclusive{v.pop();}v.into_iter()}
 fn default_backward_chain_iterator(&self,to:Hash)->std::vec::IntoIter<Hash>{self.walk_back(to).into_iter()}
}
impl Store{fn get_parents(&self,h:Hash)->Result<Arc<Vec<Hash>>,StoreError>{Ok(Arc::new(self.get_header(h)?.parents.clone()))}}
impl Header{fn direct_parents(&self)->&[Hash]{&self.parents}}
trait Optional<T>{fn optional(self)->Result<Option<T>,StoreError>;}impl<T>Optional<T> for Result<T,StoreError>{fn optional(self)->Result<Option<T>,StoreError>{Ok(self.ok())}}
#[derive(Debug)]enum TraversalError{ReachedMaxTraversalAllowed(u64,u64)}type TraversalResult<T>=Result<T,TraversalError>;
macro_rules! trace{($($x:tt)*)=>{}}macro_rules! debug{($($x:tt)*)=>{}}macro_rules! info{($($x:tt)*)=>{}}
struct Traversal<'a>{reachability_service:Reach<'a>,relations_store:&'a Store}
#[derive(Debug)]enum SyncManagerError{PruningPointNotInChain(Hash,Hash),MissingData(Hash)}type SyncManagerResult<T>=Result<T,SyncManagerError>;
struct ReadStore<T>(T);impl<T>ReadStore<T>{fn read(&self)->&T{&self.0}}
struct Point(Hash);impl Point{fn pruning_point(&self)->Result<Hash,StoreError>{Ok(self.0)}}
struct StatusMap(HashMap<Hash,BlockStatus>);impl StatusMap{fn get(&self,h:Hash)->Result<BlockStatus,StoreError>{self.0.get(&h).copied().ok_or(StoreError)}}
struct SyncReference<'a>{mergeset_size_limit:u64,reachability_service:Reach<'a>,ghostdag_store:Arc<Store>,pruning_point_store:ReadStore<Point>,statuses_store:ReadStore<StatusMap>}
#[derive(Clone)]struct Block{header:Arc<Header>}impl Block{fn hash(&self)->Hash{self.header.hash}}
type BlockResultSender=u64;type TaskId=Hash;
struct Mutex<T>(std::sync::Mutex<T>);impl<T> Mutex<T>{fn new(t:T)->Self{Self(std::sync::Mutex::new(t))}fn lock(&self)->std::sync::MutexGuard<'_,T>{self.0.lock().unwrap()}}
struct Condvar;impl Condvar{fn new()->Self{Self}fn notify_one(&self){}}
include!("schedule_selected.rs");
fn hashv(w:&mut Vec<u8>,v:&[Hash],ix:&HashMap<Hash,u64>){le(w,v.len() as u64);for j in v{le(w,ix[j])}}
// Exact original dependency manager methods; single-thread deterministic
// registered-work simulation, numeric channel tokens instead of real IO.
fn queue_model(s:&Store,missing:&[Hash],ix:&HashMap<Hash,u64>,out:&Path,case:u64)->(u64,u64,u64,u64){
 let manager=BlockTaskDependencyManager::new();let mut work=VecDeque::new();let mut tr=b"KBDTASK1".to_vec();let n=missing.len();assert!(n>0);
 for (i,(h,trusted)) in missing.iter().rev().map(|h|(*h,false)).chain(once((missing[0],true))).enumerate(){let block=Block{header:s.get_header(h).unwrap()};let t=if trusted{BlockTask::Trusted{block}}else{BlockTask::Ordinary{block}};let x=manager.register(t,i as u64,i as u64);if let Some(j)=x{assert_eq!(j,h);work.push_back(j);for v in [0,ix[&h],i as u64]{le(&mut tr,v)}}else{for v in [1,ix[&h],i as u64]{le(&mut tr,v)}}}
 let mut waits=0;let mut same=0;let mut done=0;
 while let Some(h)=work.pop_front(){let (parent,serial)={let p=manager.pending.lock();let t=p[&h].tasks.front().unwrap();let task=t.task.as_ref().unwrap();(task.block().header.direct_parents().iter().find(|q|p.contains_key(q)).copied(),t.block_result_transmitter)};
  let t=manager.try_begin(h);
  if let Some(parent)=parent{assert!(t.is_none());waits+=1;for x in [2,ix[&h],ix[&parent],serial]{le(&mut tr,x)};continue}
  let t=t.unwrap();for x in [3,ix[&h],serial]{le(&mut tr,x)};let callback=|_:BlockTask,a:u64,b:u64|{assert_eq!(a,serial);assert_eq!(b,serial)};let trusted=t.is_trusted();let next=manager.end(t,callback);if next==[h]{same+=1};for x in [4,ix[&h],serial,trusted as u64]{le(&mut tr,x)};hashv(&mut tr,&next,ix);work.extend(next);done+=1;
 }
 assert_eq!(done,n as u64+1);assert!(manager.pending.lock().is_empty());std::fs::write(out.join(format!("queue-{case}.bin")),tr).unwrap();(n as u64+1,waits,same,done)
}
// Original full relative virtual-state method compiles below against an
// explicitly modeled diff store / validation callbacks. No UTXO amounts,
// root, signatures, or current validity are derived from these adapters.
mod virtual_control{
 use super::*;use std::sync::atomic::Ordering;
 #[derive(Clone,Debug)]enum StoreError{KeyNotFound(Hash)}impl std::fmt::Display for StoreError{fn fmt(&self,f:&mut std::fmt::Formatter<'_>)->std::fmt::Result{write!(f,"modeled missing diff")}}
 use BlockStatus::{StatusDisqualifiedFromChain,StatusUTXOValid};
 struct VStatus{m:RefCell<HashMap<Hash,BlockStatus>>,disqualified:RefCell<Vec<Hash>>}impl VStatus{fn read(&self)->&Self{self}fn write(&self)->&Self{self}fn upgradable_read(&self)->&Self{self}fn get(&self,h:Hash)->Result<BlockStatus,StoreError>{self.m.borrow().get(&h).copied().ok_or(StoreError::KeyNotFound(h))}fn set(&self,h:Hash,s:BlockStatus)->Result<(),StoreError>{self.m.borrow_mut().insert(h,s);if s==StatusDisqualifiedFromChain{self.disqualified.borrow_mut().push(h)};Ok(())}}
 struct RwLockUpgradableReadGuard;impl RwLockUpgradableReadGuard{fn upgrade(x:&VStatus)->&VStatus{x}}
 #[derive(Clone)]struct UtxoDiff{tag:Option<(Hash,bool)>,applied:Vec<(Hash,bool)>}impl UtxoDiff{fn with_diff_in_place(&mut self,d:&Self)->Result<(),StoreError>{if let Some(t)=d.tag{self.applied.push(t)};Ok(())}fn as_reversed(&self)->Self{Self{tag:self.tag.map(|(h,r)|(h,!r)),applied:vec![]}}}
 struct DiffStore(HashSet<Hash>);impl DiffStore{fn get(&self,h:Hash)->Result<Arc<UtxoDiff>,StoreError>{if self.0.contains(&h){Ok(Arc::new(UtxoDiff{tag:Some((h,false)),applied:vec![]}))}else{Err(StoreError::KeyNotFound(h))}}}
 struct UtxoSet;impl UtxoSet{fn compose(&self,_:&UtxoDiff)->View{View}}struct View;struct VirtualStores{utxo_set:UtxoSet}
 // Model selected-parent anchor identity, deliberately not a real MuHash.
 struct AnchorStore;impl AnchorStore{fn get(&self,h:Hash)->Result<Hash,StoreError>{Ok(h)}}
 struct VHeader{hash:Hash,daa_score:u64,blue_score:u64}struct VHeaderStore<'a>(&'a Store);impl VHeaderStore<'_>{fn get_header(&self,h:Hash)->Result<Arc<VHeader>,StoreError>{let x=self.0.get_header(h).map_err(|_|StoreError::KeyNotFound(h))?;Ok(Arc::new(VHeader{hash:h,daa_score:x.daa,blue_score:x.score}))}}
 struct VGhostStore<'a>(&'a Store);impl VGhostStore<'_>{fn get_data(&self,h:Hash)->Result<Arc<GhostdagData>,StoreError>{self.0.get_data(h).map_err(|_|StoreError::KeyNotFound(h))}}
 struct SmtBuild;impl SmtBuild{fn lane_update_count(&self)->usize{0}}
 struct UtxoProcessingContext{mergeset_diff:UtxoDiff,multiset_hash:Hash,mergeset_acceptance_data:(),pruning_sample_from_pov:Option<Hash>}
 impl UtxoProcessingContext{fn new(_:Arc<GhostdagData>,h:Hash)->Self{Self{mergeset_diff:UtxoDiff{tag:None,applied:vec![]},multiset_hash:h,mergeset_acceptance_data:(),pruning_sample_from_pov:None}}}
 #[derive(Default)]struct Counters{chain_block_counts:AtomicU64,lane_update_counts:AtomicU64,chain_disqualified_counts:AtomicU64}
 struct VirtualReference<'a>{reachability_service:Reach<'a>,statuses_store:VStatus,utxo_diffs_store:DiffStore,headers_store:VHeaderStore<'a>,ghostdag_store:VGhostStore<'a>,utxo_multisets_store:AnchorStore,counters:Counters,reject:Option<Hash>,verify_calls:RefCell<Vec<Hash>>}
 impl VirtualReference<'_>{fn calculate_utxo_state(&self,_:&mut UtxoProcessingContext,_:&View,_:u64){}fn verify_expected_utxo_state(&self,c:&mut UtxoProcessingContext,_:&View,h:&VHeader)->Result<Option<SmtBuild>,&'static str>{self.verify_calls.borrow_mut().push(h.hash);if self.reject==Some(h.hash){return Err("modeled rule failure")};c.mergeset_diff.tag=Some((h.hash,false));c.pruning_sample_from_pov=Some(self.headers_store.0.0.read().unwrap().samples[&h.hash]);Ok(None)}fn commit_utxo_state(&self,h:Hash,_:UtxoDiff,_:Hash,_:(),_:Hash,_:Option<SmtBuild>,_:u64){self.statuses_store.set(h,StatusUTXOValid).unwrap()}}
 include!("virtual_selected.rs");
 pub(super) fn model(reach:Reach<'_>,keys:&[Hash],ix:&HashMap<Hash,u64>,from:Hash,to:Hash,mode:u64)->Vec<Vec<u64>>{
  let split=reach.walk_back(from).into_iter().find(|x|reach.is_chain_ancestor_of(*x,to)).unwrap();let forward=reach.s.walk(split,to);let reverse:Vec<_>=reach.walk_back(from).into_iter().take_while(|x|*x!=split).collect();
  let mut ds:HashSet<Hash>=if mode==4{HashSet::new()}else{reverse.iter().copied().collect()};if mode==3&&forward.len()>1{ds.insert(forward[1]);}
  let mut status:HashMap<_,_>=keys.iter().map(|x|(*x,BlockStatus::StatusUTXOPendingVerification)).collect();status.insert(from,StatusUTXOValid);if mode==1{status.insert(to,StatusDisqualifiedFromChain);}
  let v=VirtualReference{reachability_service:reach,statuses_store:VStatus{m:RefCell::new(status),disqualified:RefCell::new(vec![])},utxo_diffs_store:DiffStore(ds),headers_store:VHeaderStore(reach.s),ghostdag_store:VGhostStore(reach.s),utxo_multisets_store:AnchorStore,counters:Counters::default(),reject:if mode==2{forward.get(1).copied()}else{None},verify_calls:RefCell::new(vec![])};
  let mut diff=UtxoDiff{tag:None,applied:vec![]};let stores=VirtualStores{utxo_set:UtxoSet};let h=std::panic::catch_unwind(std::panic::AssertUnwindSafe(||v.calculate_utxo_state_relatively(&stores,&mut diff,from,to)));
  if mode==4&&!reverse.is_empty(){assert!(h.is_err());return vec![vec![ix[&split],ix[&from],ix[&reverse[0]]],vec![],vec![],vec![],vec![]]}
  let h=h.unwrap();let rs:Vec<_>=diff.applied.iter().filter(|(_,r)|*r).map(|(h,_)|ix[h]).collect();let called=v.verify_calls.borrow().clone();let reuse:Vec<_>=diff.applied.iter().filter(|(h,r)|!*r&&!called.contains(h)).map(|(h,_)|ix[h]).collect();let called:Vec<_>=called.iter().map(|h|ix[h]).collect();let dq:Vec<_>=v.statuses_store.disqualified.borrow().iter().map(|h|ix[h]).collect();
  vec![vec![if mode==1{65535}else{ix[&split]},ix[&h],65535],rs,reuse,called,dq]
 }
}
fn main(){
 let args:Vec<_>=std::env::args().collect();assert_eq!(args.len(),3);let raw=std::fs::read_to_string(&args[1]).unwrap();let out=Path::new(&args[2]);let mut it=raw.split_whitespace();assert_eq!(it.next(),Some("KBRDS001"));let n=num(&mut it);assert_eq!(n,1053);let mut keys=vec![];let mut past:HashMap<Hash,HashSet<Hash>>=HashMap::new();let s=Store::new();
 for _j in 0..n{let id=Hash(behex(it.next().unwrap()));keys.push(id);let bits=num(&mut it)as u32;let ts=num(&mut it);let score=num(&mut it);let work=Uint192::from_be_bytes(behex(it.next().unwrap()));let daa=num(&mut it);let pp=num(&mut it);let sp=num(&mut it);let direct=vecn(&mut it,n);let blue=vecn(&mut it,n);let ps=ids(&direct,&keys);let mut aa=HashSet::from([id]);for p in &ps{aa.extend(past[p].iter().copied())};past.insert(id,aa);s.add(Header{hash:id,timestamp:ts,bits,score,work,daa,pruning_point:if pp==n{blockhash::NONE}else{keys[pp as usize]},parents:ps},GhostdagData{blue_score:score,blue_work:work,selected_parent:if sp==n{ORIGIN}else{keys[sp as usize]},mergeset_blues:Arc::new(ids(&blue,&keys)),mergeset_reds:Arc::new(vec![]),blues_anticone_sizes:Arc::new(HashMap::new())});}
 let ix:HashMap<_,_>=keys.iter().copied().enumerate().map(|(i,h)|(h,i as u64)).collect();let reach=Reach{s:&s,past:&past};let tp=vec![ids(&vecn(&mut it,n),&keys),ids(&vecn(&mut it,n),&keys)];let original=Traversal{reachability_service:reach,relations_store:&s};
 // Source original sample reconstruction used only for model callback
 // metadata; no real UTXO validation is claimed.
 let prune=PruningReference{pruning_depth:450,finality_depth:200,genesis_hash:keys[0],reachability_service:MTReachabilityService::new(s.clone()),ghostdag_store:s.clone(),headers_store:s.clone(),pruning_samples_store:PS(s.clone()),past_pruning_points_store:PPS(s.clone()),pruning_samples_steps:3};s.put_sample(keys[0],keys[0]).unwrap();for &k in keys.iter().skip(1){let r=prune.expected_header_pruning_point(s.get_compact_data(k).unwrap());assert_eq!(r.pruning_point,s.get_header(k).unwrap().pruning_point);s.put_sample(k,r.pruning_sample).unwrap()}
 let cases=num(&mut it);let mut w=b"KBRSOUT1".to_vec();le(&mut w,cases);
 for i in 0..cases{let point=num(&mut it);let high=num(&mut it);let cut=num(&mut it);let mode=num(&mut it);let p=keys[point as usize];let h=keys[high as usize];let c=keys[cut as usize];let trusted=&tp[if point==206{0}else{1}];assert!(reach.is_chain_ancestor_of(p,c)&&reach.is_chain_ancestor_of(c,h));let mut restore=original.anticone(p,once(h),None).unwrap();restore.push(p);assert_eq!(restore.iter().copied().collect::<HashSet<_>>(),trusted.iter().copied().collect());let mut status:HashMap<_,_>=past[&h].iter().map(|x|(*x,BlockStatus::StatusHeaderOnly)).collect();
  if mode!=5{for j in past[&c].difference(&past[&p]){status.insert(*j,if mode==3{BlockStatus::StatusDisqualifiedFromChain}else{BlockStatus::StatusUTXOPendingVerification});}for j in trusted{status.insert(*j,BlockStatus::StatusUTXOPendingVerification);}status.insert(p,BlockStatus::StatusUTXOValid);}
  if mode==4{status.insert(h,BlockStatus::StatusUTXOPendingVerification);}if mode==6{status.remove(&s.walk(p,h)[1]);}
  let sync=SyncReference{mergeset_size_limit:64,reachability_service:reach,ghostdag_store:Arc::new(s.clone()),pruning_point_store:ReadStore(Point(p)),statuses_store:ReadStore(StatusMap(status))};let mut ordinary=vec![];let gate=if mode==5{1}else if mode==6{2}else{ordinary=sync.get_missing_block_body_hashes(h).unwrap();if mode==4{3}else{0}};
  for x in [i,point,high,cut,mode,gate]{le(&mut w,x)};hashv(&mut w,&ordinary,&ix);hashv(&mut w,if mode==5{&restore}else{&[]},&ix);
  if gate==0&&!ordinary.is_empty(){let(t,a,b,d)=queue_model(&s,&ordinary,&ix,out,i);for x in [t,a,b,d]{le(&mut w,x)}}else{for _ in 0..4{le(&mut w,0)}}
 }
 let nv=num(&mut it);le(&mut w,nv);std::panic::set_hook(Box::new(|_|{}));for i in 0..nv{let p=num(&mut it);let from=num(&mut it);let to=num(&mut it);let mode=num(&mut it);for x in [i,p,from,to,mode]{le(&mut w,x)};let r=virtual_control::model(reach,&keys,&ix,keys[from as usize],keys[to as usize],mode);for rr in r{le(&mut w,rr.len()as u64);for j in rr{le(&mut w,j)}}}
 assert!(it.next().is_none());std::fs::write(out.join("results.bin"),w).unwrap();println!("original missing body selection, dependency queue and relative virtual method: {cases} schedule cases, {nv} gated modeled virtual cases");
}
