// Original selected Rust method bodies through cold body processing.
// Standard in-memory adapters, original source facts only; no real DB,
// async worker, signatures, peer or notification side effects.
#![allow(dead_code,unused_imports)]
use std::{collections::{HashMap,HashSet,VecDeque,hash_map::Entry},sync::{Arc,Mutex,atomic::{AtomicU64,Ordering}},cell::{Cell,RefCell,LazyCell as Lazy}};
#[derive(Clone,Copy,Debug,Hash,PartialEq,Eq)]struct Hash([u8;32]);
type SubnetworkId=[u8;20];
#[derive(Clone,Copy,Debug,Hash,PartialEq,Eq)]struct TransactionOutpoint{transaction_id:Hash,index:u32}
#[derive(Clone)]struct Input{previous_outpoint:TransactionOutpoint,sequence:u64}
#[derive(Clone)]struct Transaction{id:Hash,inputs:Vec<Input>,outputs:Vec<()>,subnetwork_id:SubnetworkId,gas:u64,lock_time:u64,payload:Vec<u8>,compute:u64,transient:u64,storage:u64}
impl Transaction{fn id(&self)->Hash{self.id}fn storage_mass(&self)->u64{self.storage}fn is_coinbase(&self)->bool{let mut cb=[0;20];cb[0]=1;self.subnetwork_id==cb}}
#[derive(Clone)]struct Header{hash:Hash,parents:Vec<Hash>,hash_merkle_root:Hash,blue_score:u64,daa_score:u64}impl Header{fn direct_parents(&self)->&[Hash]{&self.parents}}
#[derive(Clone)]struct Block{header:Arc<Header>,transactions:Arc<Vec<Transaction>>}impl Block{fn hash(&self)->Hash{self.header.hash}}
include!("status_selected.rs");use BlockStatus::{StatusHeaderOnly,StatusInvalid};
#[derive(Clone,Copy,Debug)]struct TxRuleErrorMarker;
#[derive(Debug,Clone)]enum TxRuleError{NotFinalized(usize)}
type TxResult<T>=Result<T,TxRuleError>;
#[derive(Debug,Clone)]enum RuleError{KnownInvalid,NoTransactions,BadMerkleRoot(Hash,Hash),FirstTxNotCoinbase,MultipleCoinbases(usize),TxInIsolationValidationFailed(Hash,TxRuleError),ExceedsComputeMassLimit(u64,u64),ExceedsTransientMassLimit(u64,u64),ExceedsStorageMassLimit(u64,u64),ExceedsLanesPerBlockLimit(usize,usize),ExceedsGasPerLaneLimit(SubnetworkId,u64,u64),DoubleSpendInSameBlock(TransactionOutpoint),ChainedTransaction(TransactionOutpoint),DuplicateTransactions(Hash),MissingParents(Vec<Hash>),PrunedBlock,BadCoinbasePayloadBlueScore(u64,u64),WrongSubsidy(u64,u64),BadCoinbasePayload(CoinbaseError),TxInContextFailed(Hash,TxRuleError)}
type BlockProcessResult<T>=Result<T,RuleError>;
thread_local!{static EXPECTED_MERKLE:Cell<Hash>=const{Cell::new(Hash([0;32]))};static MERKLE_CALLED:Cell<bool>=const{Cell::new(false)};static TX_CONTEXT:Cell<u64>=const{Cell::new(0)};static COINBASE_CALLED:Cell<bool>=const{Cell::new(false)};}
fn calc_hash_merkle_root<'a>(_txs:impl Iterator<Item=&'a Transaction>)->Hash{MERKLE_CALLED.set(true);EXPECTED_MERKLE.get()}
#[derive(Clone,Copy)]struct BlockMassLimits{compute:u64,transient:u64,storage:u64}#[derive(Clone,Copy)]struct BlockLaneLimits{lanes_per_block:usize,gas_per_lane:u64}
struct NonContextualMasses{compute_mass:u64,transient_mass:u64}impl NonContextualMasses{fn new(a:u64,b:u64)->Self{Self{compute_mass:a,transient_mass:b}}}
struct ContextualMasses{storage_mass:u64}impl ContextualMasses{fn new(s:u64)->Self{Self{storage_mass:s}}}
struct Mass{non_contextual:NonContextualMasses,contextual:ContextualMasses}impl Mass{fn new(n:NonContextualMasses,c:ContextualMasses)->Self{Self{non_contextual:n,contextual:c}}}
struct MassCalculator;impl MassCalculator{fn calc_non_contextual_masses(&self,t:&Transaction)->NonContextualMasses{NonContextualMasses::new(t.compute,t.transient)}}
struct TransactionValidator;impl TransactionValidator{fn validate_tx_in_isolation(&self,_t:&Transaction)->TxResult<()>{Ok(())}}
include!("lock_selected.rs");
#[derive(Debug,Clone)]enum CoinbaseError{PayloadLenBelowMin(usize,usize),PayloadLenAboveMax(usize,usize),PayloadScriptPublicKeyLenAboveMax(usize,u8),PayloadCantContainScriptPublicKey(usize,usize)}
type CoinbaseResult<T>=Result<T,CoinbaseError>;
struct ScriptVec;impl ScriptVec{fn from_slice(s:&[u8])->Vec<u8>{s.to_vec()}}#[derive(Clone)]struct ScriptPublicKey{version:u16,script:Vec<u8>}impl ScriptPublicKey{fn new(v:u16,s:Vec<u8>)->Self{Self{version:v,script:s}}}
struct MinerData<T>{script_public_key:ScriptPublicKey,extra_data:T}struct CoinbaseData<T>{blue_score:u64,subsidy:u64,miner_data:MinerData<T>}
#[derive(Clone,Copy)]struct Activation(u64);impl Activation{fn is_active(self,daa:u64)->bool{daa>=self.0}fn daa_score(self)->u64{self.0}}
#[derive(Clone,Copy)]struct ForkedParam<T>{before:T,after:T,activation:Activation}impl ForkedParam<u64>{fn before(self)->u64{self.before}fn after(self)->u64{self.after}fn activation(self)->Activation{self.activation}}
include!("coinbase_selected.rs");
struct CoinbaseAdapter(CoinbaseManager);impl CoinbaseAdapter{fn deserialize_coinbase_payload<'a>(&self,p:&'a [u8])->CoinbaseResult<CoinbaseData<&'a [u8]>>{COINBASE_CALLED.set(true);self.0.deserialize_coinbase_payload(p)}fn calc_block_subsidy(&self,daa:u64)->u64{self.0.calc_block_subsidy(daa)}}
struct StatusStore{map:HashMap<Hash,BlockStatus>,invalid:Cell<bool>,calls:Cell<u64>}impl StatusStore{fn read(&self)->&Self{self}fn write(&self)->&Self{self}fn get(&self,h:Hash)->Result<BlockStatus,()>{self.calls.set(self.calls.get()+1);self.map.get(&h).copied().ok_or(())}fn set(&self,_h:Hash,s:BlockStatus)->Result<(),()>{assert_eq!(s,StatusInvalid);self.invalid.set(true);Ok(())}}
trait Optional<T>{fn optional(self)->Result<Option<T>,()>;}impl<T>Optional<T>for Result<T,()>{fn optional(self)->Result<Option<T>,()>{Ok(self.ok())}}
struct PruningLock;impl PruningLock{fn blocking_read(&self){}}
struct WindowManager{calls:Cell<u64>,pmt:u64}impl WindowManager{fn calc_past_median_time_for_known_hash(&self,_h:Hash)->BlockProcessResult<u64>{self.calls.set(self.calls.get()+1);Ok(self.pmt)}}
struct BlockAddedNotification(Block);impl BlockAddedNotification{fn new(b:Block)->Self{Self(b)}}enum Notification{BlockAdded(BlockAddedNotification)}
struct NotificationRoot{count:Cell<u64>}impl NotificationRoot{fn notify(&self,_n:Notification)->Result<(),()>{self.count.set(self.count.get()+1);Ok(())}}
struct Counters{body_counts:AtomicU64,txs_counts:AtomicU64,storage_mass_counts:AtomicU64,compute_mass_counts:AtomicU64,transient_mass_counts:AtomicU64}impl Counters{fn new()->Self{Self{body_counts:AtomicU64::new(0),txs_counts:AtomicU64::new(0),storage_mass_counts:AtomicU64::new(0),compute_mass_counts:AtomicU64::new(0),transient_mass_counts:AtomicU64::new(0)}}}
struct BlockBodyProcessor{pruning_lock:PruningLock,statuses_store:StatusStore,block_mass_limits:BlockMassLimits,block_lane_limits:BlockLaneLimits,mass_calculator:MassCalculator,transaction_validator:TransactionValidator,coinbase_manager:CoinbaseAdapter,window_manager:WindowManager,notification_root:NotificationRoot,counters:Counters,committed:Cell<bool>}
impl BlockBodyProcessor{fn commit_body(self:&Arc<Self>,_hash:Hash,_parents:&[Hash],_txs:Arc<Vec<Transaction>>){self.committed.set(true);}}
include!("processor_selected.rs");include!("isolation_selected.rs");include!("context_selected.rs");
type TaskId=Hash;
struct BlockTask{block:Block}impl BlockTask{fn block(&self)->&Block{&self.block}}
struct TaskInternal{task:Option<BlockTask>}struct TaskGroup{tasks:VecDeque<TaskInternal>,dependent_tasks:Vec<TaskId>}
struct Lock<T>(Mutex<T>);impl<T> Lock<T>{fn lock(&self)->std::sync::MutexGuard<'_,T>{self.0.lock().unwrap()}}struct Dependencies{pending:Lock<HashMap<Hash,TaskGroup>>}
include!("dep_selected.rs");
fn try_queue(b:&Block,pending:Option<Hash>)->bool{let mut m=HashMap::new();if let Some(h)=pending{m.insert(h,TaskGroup{tasks:VecDeque::new(),dependent_tasks:vec![]});}m.insert(b.hash(),TaskGroup{tasks:VecDeque::from([TaskInternal{task:Some(BlockTask{block:b.clone()})}]),dependent_tasks:vec![]});let d=Dependencies{pending:Lock(Mutex::new(m))};let q=d.try_begin(b.hash());if let Some(p)=pending{assert!(q.is_none());assert_eq!(d.pending.lock()[&p].dependent_tasks,[b.hash()]);false}else{assert!(q.is_some());true}}
fn number(i:&mut std::str::SplitWhitespace)->u64{i.next().unwrap().parse().unwrap()}
fn hex(s:&str)->Vec<u8>{if s=="-"{return vec![]};(0..s.len()).step_by(2).map(|i|u8::from_str_radix(&s[i..i+2],16).unwrap()).collect()}
fn hash(i:&mut std::str::SplitWhitespace)->Hash{Hash(hex(i.next().unwrap()).try_into().unwrap())}
fn st(s:u64)->BlockStatus{match s{1=>StatusInvalid,2=>StatusHeaderOnly,3=>BlockStatus::StatusUTXOValid,4=>BlockStatus::StatusUTXOPendingVerification,5=>BlockStatus::StatusDisqualifiedFromChain,_=>panic!("status")}}
fn gate(r:&BlockProcessResult<BlockStatus>,committed:bool)->u64{match r{Ok(_)=>if committed{0}else{5},Err(RuleError::MissingParents(_))=>1,Err(RuleError::BadMerkleRoot(..))=>2,Err(RuleError::NoTransactions)=>3,Err(RuleError::KnownInvalid)=>6,Err(e)=>panic!("unexpected original rule {e:?}")}}
fn main(){let args:Vec<_>=std::env::args().collect();let data=std::fs::read_to_string(&args[1]).unwrap();let mut i=data.split_whitespace();assert_eq!(i.next(),Some("KBCBRF01"));let n=number(&mut i);let mut raw=b"KBCBRF01".to_vec();raw.extend(n.to_le_bytes());
 for j in 0..n{
  assert_eq!(number(&mut i),j);let row=number(&mut i);let mode=number(&mut i);let status=number(&mut i);let pending=number(&mut i);let blue=number(&mut i);let daa=number(&mut i);let id=hash(&mut i);let root=hash(&mut i);let actual=hash(&mut i);
  let mut ps=vec![];let mut map=HashMap::from([(id,st(status))]);let mut pending_id=None;let mut missing=vec![];
  for _ in 0..number(&mut i){let row=number(&mut i);let h=hash(&mut i);let s=st(number(&mut i));ps.push(h);map.insert(h,s);if !s.has_block_body(){missing.push(h)}if row==pending{pending_id=Some(h)}}
  let mut txs=vec![];for _ in 0..number(&mut i){let id=hash(&mut i);let subnet=hex(i.next().unwrap()).try_into().unwrap();let gas=number(&mut i);let lock_time=number(&mut i);let payload=hex(i.next().unwrap());let ni=number(&mut i);let no=number(&mut i);let compute=number(&mut i);let transient=number(&mut i);let storage=number(&mut i);let mut inputs=vec![];for _ in 0..ni{let transaction_id=hash(&mut i);let index=number(&mut i)as u32;let sequence=number(&mut i);inputs.push(Input{previous_outpoint:TransactionOutpoint{transaction_id,index},sequence})}txs.push(Transaction{id,subnetwork_id:subnet,gas,lock_time,payload,inputs,outputs:vec![();no as usize],compute,transient,storage})}
  let b=Block{header:Arc::new(Header{hash:id,parents:ps,hash_merkle_root:root,blue_score:blue,daa_score:daa}),transactions:Arc::new(txs)};
  MERKLE_CALLED.set(false);COINBASE_CALLED.set(false);TX_CONTEXT.set(0);EXPECTED_MERKLE.set(actual);
  if !try_queue(&b,pending_id){assert_eq!(mode,4);for z in [j,row,mode,4,0,0,0,0,0,0,0,0,0,0]{raw.extend(z.to_le_bytes())}continue}
  let p=Arc::new(BlockBodyProcessor{pruning_lock:PruningLock,statuses_store:StatusStore{map,invalid:Cell::new(false),calls:Cell::new(0)},block_mass_limits:BlockMassLimits{compute:500000,transient:1000000,storage:500000},block_lane_limits:BlockLaneLimits{lanes_per_block:50,gas_per_lane:1000000000},mass_calculator:MassCalculator,transaction_validator:TransactionValidator,coinbase_manager:CoinbaseAdapter(CoinbaseManager::new(150,204,0,5000000000,ForkedParam{before:1,after:1,activation:Activation(0)})),window_manager:WindowManager{calls:Cell::new(0),pmt:0},notification_root:NotificationRoot{count:Cell::new(0)},counters:Counters::new(),committed:Cell::new(false)});
  let r=p.process_body(&b,false);let gate=gate(&r,p.committed.get());let count=match &r{Err(RuleError::MissingParents(ids))=>{assert_eq!(*ids,missing);ids.len()as u64},_=>0};assert_eq!(gate,mode);assert_eq!(p.window_manager.calls.get(),0);let vals=[j,row,mode,gate,MERKLE_CALLED.get()as u64,count,COINBASE_CALLED.get()as u64,TX_CONTEXT.get(),p.statuses_store.invalid.get()as u64,p.committed.get()as u64,r.is_ok()as u64,p.counters.compute_mass_counts.load(Ordering::Relaxed),p.counters.transient_mass_counts.load(Ordering::Relaxed),p.counters.storage_mass_counts.load(Ordering::Relaxed)];for z in vals{raw.extend(z.to_le_bytes())}
 }
 assert!(i.next().is_none());std::fs::write(&args[2],raw).unwrap();println!("Original exact cold body processor order, 14 actual-body and explicit queue/status model cases, no database or live writes")
}
