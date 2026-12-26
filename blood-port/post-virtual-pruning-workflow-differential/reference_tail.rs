// Exact original worker/advance/recover/retention methods are included below.
// Deliberate single-threaded modeled in-memory stores; no actual consensus DB.
use std::cell::Cell;
use std::sync::atomic::Ordering as AtomicOrdering;
macro_rules! debug { ($($tt:tt)*)=>{} }
macro_rules! trace { ($($tt:tt)*)=>{} }
macro_rules! info { ($($tt:tt)*)=>{} }
#[derive(Clone)]struct Event { tag:u64, a:u64, b:u64 }
struct State{
 point:Hash,index:u64,root:Hash,checkpoint:Hash,position:Hash,history:Vec<Hash>,
 sink:Hash,virtual_score:u64,transition:bool,stop:u64,diffs:u64,
 events:Vec<Event>,messages:VecDeque<Message>,keys:Vec<Hash>,ix:HashMap<Hash,u64>,selected:HashMap<Hash,Hash>,archival:bool
}
#[derive(Clone)]struct Shared(std::rc::Rc<RefCell<State>>);
impl Shared{
 fn event(&self,tag:u64,a:u64,b:u64){self.0.borrow_mut().events.push(Event{tag,a,b});}
 fn row(&self,h:Hash)->u64{self.0.borrow().ix[&h]}
}
#[derive(Clone,Copy)]struct Message{sink:Hash,vscore:u64,transition:bool,stop:u64}
#[derive(Default)]struct WriteBatch{ops:Vec<Op>}
enum Op{History(u64,Hash),Point(Hash,u64),Root(Hash),Delta(Hash),Position(Hash)}
#[derive(Clone)]struct Meta(Shared);
struct RwLockUpgradableReadGuard;
impl RwLockUpgradableReadGuard{fn upgrade<T>(v:T)->T{v}}
impl Meta{
 fn read(&self)->Self{self.clone()} fn upgradable_read(&self)->Self{self.clone()}
 fn pruning_point(&self)->Result<Hash,StoreError>{Ok(self.0.0.borrow().point)}
 fn pruning_point_and_index(&self)->Result<(Hash,u64),StoreError>{let s=self.0.0.borrow();Ok((s.point,s.index))}
 fn retention_checkpoint(&self)->Result<Hash,StoreError>{Ok(self.0.0.borrow().checkpoint)}
 fn retention_period_root(&self)->Result<Hash,StoreError>{Ok(self.0.0.borrow().root)}
 fn utxoset_position(&self)->Result<Hash,StoreError>{Ok(self.0.0.borrow().position)}
 fn is_in_transitional_ibd_state(&self)->bool{self.0.0.borrow().transition}
 fn insert_batch(&self,b:&mut WriteBatch,i:u64,h:Hash)->Result<(),StoreError>{b.ops.push(Op::History(i,h));Ok(())}
 fn set_batch(&self,b:&mut WriteBatch,h:Hash,i:u64)->Result<(),StoreError>{b.ops.push(Op::Point(h,i));Ok(())}
 fn set_retention_period_root(&self,b:&mut WriteBatch,h:Hash)->Result<(),StoreError>{b.ops.push(Op::Root(h));Ok(())}
 fn set_utxoset_position(&self,b:&mut WriteBatch,h:Hash)->Result<(),StoreError>{b.ops.push(Op::Position(h));Ok(())}
}
struct PruningMeta{a:Meta,utxo_set:DiffWriter}
impl PruningMeta{
 fn read(&self)->&Self{self}fn upgradable_read(&self)->&Self{self}
}
impl Deref for PruningMeta{type Target=Meta;fn deref(&self)->&Meta{&self.a}}
struct DiffWriter;
impl DiffWriter{fn write_diff_batch(&self,b:&mut WriteBatch,h:&Hash)->Result<(),StoreError>{b.ops.push(Op::Delta(*h));Ok(())}}
struct Diffs(Shared);
impl Diffs{fn get(&self,h:Hash)->Result<Arc<Hash>,StoreError>{let a=self.0.row(h);self.0.event(4,a,0);Ok(Arc::new(h))}}
struct DB(Shared);
impl DB{fn write(&self,b:WriteBatch)->Result<(),StoreError>{
 // Enforce the exact original batch boundary: all new history entries
 // plus point/index (+ optional root), OR one diff with its position.
 match b.ops.as_slice(){
  [Op::Delta(a),Op::Position(c)]=>assert_eq!(a,c),
  ops=>{let n=ops.len();assert!(n>=2);let point_idx=if matches!(ops.last(),Some(Op::Root(_))){n-2}else{n-1};assert!(point_idx>=1);assert!(matches!(ops[point_idx],Op::Point(_, _)));assert!(ops[..point_idx].iter().all(|x|matches!(x,Op::History(_, _))));}
 }
 let mut s=self.0.0.borrow_mut();
 let mut diff=None;
 for op in b.ops{match op{
  Op::History(i,h)=>{assert_eq!(s.history.len()as u64,i);s.history.push(h);let a=s.ix[&h];s.events.push(Event{tag:1,a,b:i});},
  Op::Point(h,i)=>{assert_eq!(s.history[i as usize],h);s.point=h;s.index=i;let a=s.ix[&h];s.events.push(Event{tag:2,a,b:i});},
  Op::Root(h)=>{s.root=h;let a=s.ix[&h];s.events.push(Event{tag:3,a,b:0});},
  Op::Delta(h)=>{assert!(diff.replace(h).is_none());},
  Op::Position(h)=>{assert_eq!(diff.take(),Some(h));assert_eq!(s.selected[&h],s.position);s.position=h;s.diffs+=1;let a=s.ix[&h];let b=s.diffs;s.events.push(Event{tag:5,a,b});}
 }}
 assert!(diff.is_none());Ok(())
}}
struct Exiting(Shared);
impl Exiting{fn load(&self,_:Ordering)->bool{let s=self.0.0.borrow();s.diffs>=s.stop}}
struct Params;
impl Params{fn pruning_depth(&self)->u64{450}}
struct Config{is_archival:bool,retention_period_days:Option<f64>,enable_sanity_checks:bool,params:Params}
struct Virtual{ghostdag_data:CompactGhostdagData}
struct VirtualStateStore(Shared);
impl VirtualStateStore{fn get(&self)->Result<Virtual,StoreError>{let s=self.0.0.borrow();Ok(Virtual{ghostdag_data:CompactGhostdagData{selected_parent:s.sink,blue_score:s.virtual_score,blue_work:Uint192::default()}})}}
struct VirtualStores{state:VirtualStateStore}
impl VirtualStores{fn read(&self)->&Self{self}}
struct Lkg(Shared);
impl Lkg{fn load(&self)->Virtual{VirtualStateStore(self.0.clone()).get().unwrap()}}
enum PruningProcessingMessage{Exit,Process{sink_ghostdag_data:CompactGhostdagData}}
struct Receiver{a:Shared,gd:Store}
impl Receiver{fn recv(&self)->Result<PruningProcessingMessage,StoreError>{
 let m={let mut s=self.a.0.borrow_mut();s.messages.pop_front()};
 let Some(m)=m else{return Ok(PruningProcessingMessage::Exit)};
 {let mut s=self.a.0.borrow_mut();s.sink=m.sink;s.virtual_score=m.vscore;s.transition=m.transition;s.stop=m.stop;s.diffs=0;}
 self.a.event(0,self.a.row(m.sink),m.vscore);
 Ok(PruningProcessingMessage::Process{sink_ghostdag_data:self.gd.get_compact_data(m.sink).unwrap()})
}}
struct PruningProcessor{
 a:Shared,receiver:Receiver,db:DB,pruning_point_store:Meta,pruning_meta_stores:PruningMeta,past_pruning_points_store:Meta,
 pruning_point_manager:PruningReference,reachability_service:MTReachabilityService<Store>,headers_store:Store,pruning_samples_store:PS,
 config:Config,is_consensus_exiting:Exiting,utxo_diffs_store:Diffs,virtual_stores:VirtualStores,lkg_virtual_state:Lkg
}
impl PruningProcessor{
 // We intentionally do not execute physical pruning or recalculate UTXO
 // state. Each diff is an actual selected-chain row identity only. Callbacks
 // below record the boundary; checkpoint completion is an explicit model.
 fn prune(&self,p:Hash,r:Hash){
  let a=self.a.row(p);let b=self.a.row(r);self.a.event(7,a,b);
  if !self.config.is_archival{self.a.0.borrow_mut().checkpoint=r;}
 }
 fn assert_utxo_commitment(&self,p:Hash){
  assert_eq!(p,self.a.0.borrow().position);self.a.event(6,self.a.row(p),0);
 }
}
include!("workflow_selected.rs");
fn setup(s:&Store,keys:&[Hash],ix:&HashMap<Hash,u64>,history:Vec<Hash>,position:Hash,root:Hash,checkpoint:Hash,archival:bool,days:Option<f64>,messages:Vec<Message>)->Arc<PruningProcessor>{
 let point=*history.last().unwrap();let a=Shared(std::rc::Rc::new(RefCell::new(State{point,index:history.len()as u64-1,root,checkpoint,position,history,
  sink:keys[0],virtual_score:0,transition:false,stop:u64::MAX,diffs:0,events:vec![],messages:messages.into(),keys:keys.to_vec(),ix:ix.clone(),selected:keys.iter().copied().map(|h|(h,s.get_selected_parent(h).unwrap())).collect(),archival})));
 let reach=MTReachabilityService::new(s.clone());
 let prune=PruningReference{pruning_depth:450,finality_depth:200,genesis_hash:keys[0],reachability_service:reach.clone(),ghostdag_store:s.clone(),headers_store:s.clone(),pruning_samples_store:PS(s.clone()),past_pruning_points_store:PPS(s.clone()),pruning_samples_steps:3};
 Arc::new(PruningProcessor{a:a.clone(),receiver:Receiver{a:a.clone(),gd:s.clone()},db:DB(a.clone()),pruning_point_store:Meta(a.clone()),pruning_meta_stores:PruningMeta{a:Meta(a.clone()),utxo_set:DiffWriter},past_pruning_points_store:Meta(a.clone()),pruning_point_manager:prune,reachability_service:reach,headers_store:s.clone(),pruning_samples_store:PS(s.clone()),config:Config{is_archival:archival,retention_period_days:days,enable_sanity_checks:true,params:Params},is_consensus_exiting:Exiting(a.clone()),utxo_diffs_store:Diffs(a.clone()),virtual_stores:VirtualStores{state:VirtualStateStore(a.clone())},lkg_virtual_state:Lkg(a)})
}
// Deterministic queue adapter only; no crossbeam/runtime concurrency claim.
struct Queue(std::rc::Rc<RefCell<VecDeque<PruningProcessingMessage>>>);
impl Queue{
 fn try_iter(&self)->std::vec::IntoIter<PruningProcessingMessage>{self.0.borrow_mut().drain(..).collect::<Vec<_>>().into_iter()}
 fn send(&self,q:PruningProcessingMessage)->Result<(),StoreError>{self.0.borrow_mut().push_back(q);Ok(())}
}
struct NotifyReference{pruning_receiver:Queue,pruning_sender:Queue}
include!("notify_selected.rs");
fn main(){
 let args:Vec<_>=std::env::args().collect();assert_eq!(args.len(),3);let raw=std::fs::read_to_string(&args[1]).unwrap();let mut it=raw.split_whitespace();assert_eq!(it.next(),Some("KBPPWK01"));
 let n=num(&mut it);let mut keys=vec![];let s=Store::new();
 for row in 0..n{
  let hash=Hash(behex(it.next().unwrap()));let bits=num(&mut it)as u32;let ts=num(&mut it);let score=num(&mut it);let work=Uint192::from_be_bytes(behex(it.next().unwrap()));let daa=num(&mut it);let pp=num(&mut it);let sp=num(&mut it);let direct=vecn(&mut it,n);let blue=vecn(&mut it,n);let red=vecn(&mut it,n);
  assert!(sp<row||(row==0&&sp==n));let p=if pp==n{blockhash::NONE}else{keys[pp as usize]};let par=if sp==n{ORIGIN}else{keys[sp as usize]};
  s.add(Header{hash,timestamp:ts,bits,score,work,daa,pruning_point:p,parents:ids(&direct,&keys)},GhostdagData{blue_score:score,blue_work:work,selected_parent:par,mergeset_blues:Arc::new(ids(&blue,&keys)),mergeset_reds:Arc::new(ids(&red,&keys)),blues_anticone_sizes:Arc::new(HashMap::new())});keys.push(hash);
 }
 let ix:HashMap<_,_>=keys.iter().copied().enumerate().map(|(i,h)|(h,i as u64)).collect();let prune=PruningReference{pruning_depth:450,finality_depth:200,genesis_hash:keys[0],reachability_service:MTReachabilityService::new(s.clone()),ghostdag_store:s.clone(),headers_store:s.clone(),pruning_samples_store:PS(s.clone()),past_pruning_points_store:PPS(s.clone()),pruning_samples_steps:3};
 s.put_sample(keys[0],keys[0]).unwrap();
 for h in keys.iter().copied().skip(1){let q=prune.expected_header_pruning_point(s.get_compact_data(h).unwrap());assert_eq!(q.pruning_point,s.get_header(h).unwrap().pruning_point);s.put_sample(h,q.pruning_sample).unwrap()}
 let count=num(&mut it);let mut out=b"KBPPWO01".to_vec();le(&mut out,count);
 for _ in 0..count{
  let hist=vecn(&mut it,n);let pos=num(&mut it);let root=num(&mut it);let check=num(&mut it);let archival=num(&mut it)!=0;let day:u64=num(&mut it);let days=if day==u64::MAX{None}else{Some(f64::from_bits(day))};
  let m=num(&mut it);let mut msgs=vec![];
  for _ in 0..m{let sink=num(&mut it);let vscore=num(&mut it);let transition=num(&mut it)!=0;let stop=num(&mut it);msgs.push(Message{sink:keys[sink as usize],vscore,transition,stop});}
  let p=setup(&s,&keys,&ix,ids(&hist,&keys),keys[pos as usize],keys[root as usize],keys[check as usize],archival,days,msgs);
  p.worker();let a=p.a.0.borrow();for h in [a.point,a.position,a.root,a.checkpoint]{le(&mut out,ix[&h])};le(&mut out,a.index);list(&mut out,&a.history.iter().map(|h|ix[h]).collect::<Vec<_>>());le(&mut out,a.events.len()as u64);
  for e in &a.events{le(&mut out,e.tag);le(&mut out,e.a);le(&mut out,e.b)}
 }
 assert!(it.next().is_none());
 // Source-derived compact sink identities; original drain replaces queued
 // intermediate notifications. No in-flight work cancellation is modeled.
 let q=std::rc::Rc::new(RefCell::new(VecDeque::new()));let r=NotifyReference{pruning_receiver:Queue(q.clone()),pruning_sender:Queue(q.clone())};
 let mut queued=vec![];
 for row in [656usize,657,855,1052]{let gd=s.get_compact_data(keys[row]).unwrap();r.emit(gd);let q=q.borrow();assert_eq!(q.len(),1);let PruningProcessingMessage::Process{sink_ghostdag_data}=q.front().unwrap()else{panic!("wrong message")};assert_eq!(sink_ghostdag_data.selected_parent,gd.selected_parent);assert_eq!(sink_ghostdag_data.blue_score,gd.blue_score);queued.push(row as u64)}
 list(&mut out,&queued);std::fs::write(&args[2],out).unwrap();
}
