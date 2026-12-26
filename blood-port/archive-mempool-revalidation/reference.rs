// Std-only local test adapter. Extracted original methods are compiled in scratch,
// never use external peers or a transaction signer.
#![feature(let_chains)]
#![allow(dead_code,unused_variables,unused_macros)]
use std::{collections::{BTreeMap,HashMap,HashSet,VecDeque},cell::{Cell,RefCell},fmt,iter::{FusedIterator,Map},sync::{Arc,Mutex,MutexGuard}};
#[derive(Copy,Clone,Ord,PartialOrd,Eq,PartialEq,Hash,Debug)]
struct TransactionId([u8;32]);
impl fmt::Display for TransactionId{fn fmt(&self,f:&mut fmt::Formatter)->fmt::Result{for b in self.0{write!(f,"{b:02x}")?}Ok(())}}
fn id(s:&str)->TransactionId{TransactionId(std::array::from_fn(|i|u8::from_str_radix(&s[i*2..i*2+2],16).unwrap()))}
fn seq(v:impl IntoIterator<Item=TransactionId>)->String{v.into_iter().map(|k|k.to_string()).collect::<Vec<_>>().join(",")}
macro_rules! debug{($($t:tt)*)=>{}}
macro_rules! warn{($($t:tt)*)=>{}}
macro_rules! info{($($t:tt)*)=>{}}
struct Stopwatch<const N:u64>;impl<const N:u64> Stopwatch<N>{fn with_threshold(_: &str)->Self{Self}}
struct Chunks<I>{iter:RefCell<I>,n:usize}
struct ChunkIter<'a,I>(&'a Chunks<I>);
impl<'a,I:Iterator> Iterator for ChunkIter<'a,I>{type Item=std::vec::IntoIter<I::Item>;fn next(&mut self)->Option<Self::Item>{let a:Vec<_>=self.0.iter.borrow_mut().by_ref().take(self.0.n).collect();if a.is_empty(){None}else{Some(a.into_iter())}}}
impl<'a,I:Iterator> IntoIterator for &'a Chunks<I>{type Item=std::vec::IntoIter<I::Item>;type IntoIter=ChunkIter<'a,I>;fn into_iter(self)->Self::IntoIter{ChunkIter(self)}}
trait IterTools:Iterator+Sized{fn chunks(self,n:usize)->Chunks<Self>{Chunks{iter:RefCell::new(self),n}}fn collect_vec(self)->Vec<Self::Item>{self.collect()}}
impl<I:Iterator> IterTools for I{}
#[derive(Clone,Debug,PartialEq,Eq)]
struct ScriptPublicKey{version:u16,script:Vec<u8>}
#[derive(Clone,Copy)]
struct Covenant{covenant_id:TransactionId}
#[derive(Clone)]
struct Output{value:u64,script_public_key:ScriptPublicKey,covenant:Option<Covenant>}
#[derive(Clone,Debug,PartialEq,Eq)]
struct UtxoEntry{value:u64,script_public_key:ScriptPublicKey,daa:u64,coinbase:bool,covenant_id:Option<TransactionId>}
impl UtxoEntry{fn new(value:u64,script_public_key:ScriptPublicKey,daa:u64,coinbase:bool,covenant_id:Option<TransactionId>)->Self{Self{value,script_public_key,daa,coinbase,covenant_id}}}
const UNACCEPTED_DAA_SCORE:u64=u64::MAX;
#[derive(Copy,Clone,Ord,PartialOrd,Eq,PartialEq,Hash,Debug)]
struct TransactionOutpoint{transaction_id:TransactionId,index:u32}
fn pt(k:&str,index:u32)->TransactionOutpoint{TransactionOutpoint{transaction_id:id(k),index}}
#[derive(Clone)]
struct Input{previous_outpoint:TransactionOutpoint}
#[derive(Clone)]
struct Transaction{id:TransactionId,inputs:Vec<Input>,outputs:Vec<Output>,storage:u64}
impl Transaction{fn id(&self)->TransactionId{self.id}fn storage_mass(&self)->u64{self.storage}}
#[derive(Copy,Clone)]
struct MassCofactors{reference:u64,transient:f64,storage:f64}
#[derive(Copy,Clone)]
struct NonContextualMasses{compute_mass:u64,transient_mass:u64}
#[derive(Clone)]
struct MutableTransaction{tx:Arc<Transaction>,entries:Vec<Option<UtxoEntry>>,calculated_fee:Option<u64>,calculated_non_contextual_masses:Option<NonContextualMasses>,base_bytes:usize}
impl AsRef<Transaction> for MutableTransaction{fn as_ref(&self)->&Transaction{&self.tx}}
impl MutableTransaction{
 fn id(&self)->TransactionId{self.tx.id}
 // Controlled base bytes; original variable UTXO script delta above 35.
 fn mempool_estimated_bytes(&self)->usize{self.base_bytes+self.entries.iter().map(|e|e.as_ref().map_or(0,|s|s.script_public_key.script.len().saturating_sub(35))).sum::<usize>()}
}
#[derive(Copy,Clone,PartialEq,Eq)]
enum Priority{High,Low}
#[derive(Copy,Clone)]
enum TransactionQuery{TransactionsOnly}
#[derive(Clone)]
struct MempoolTransaction{mtx:MutableTransaction,priority:Priority}
impl MempoolTransaction{fn id(&self)->TransactionId{self.mtx.id()}}
type MempoolTransactionCollection=BTreeMap<TransactionId,MempoolTransaction>;
type TransactionIdSet=HashSet<TransactionId>;
type TransactionsEdges=HashMap<TransactionId,TransactionIdSet>;
#[derive(Debug,PartialEq,Eq)]
enum PopulateError{ImpossibleOutpoint}
#[derive(Debug,Copy,Clone,PartialEq,Eq)]
enum TxRuleError{MissingTxOutpoints,InjectedInvalid}
type TxResult<T>=Result<T,TxRuleError>;
#[derive(Debug,Copy,Clone,PartialEq,Eq)]
enum RuleError{RejectMissingOutpoint,InjectedInvalid,RejectMissingTransaction(TransactionId)}
impl From<TxRuleError> for RuleError{fn from(e:TxRuleError)->Self{match e{TxRuleError::MissingTxOutpoints=>Self::RejectMissingOutpoint,TxRuleError::InjectedInvalid=>Self::InjectedInvalid}}}
type RuleResult<T>=Result<T,RuleError>;
#[derive(Copy,Clone)]
enum TxRemovalReason{Muted,DoubleSpend,RevalidationWithMissingOutpoints}
#[derive(Clone)]
struct FeerateTransactionKey{id:TransactionId,fee:u64,mass:u64}
impl FeerateTransactionKey{fn from_tx(tx:&MempoolTransaction,c:&MassCofactors)->Self{Self{id:tx.id(),fee:tx.mtx.calculated_fee.unwrap(),mass:tx.mtx.calculated_non_contextual_masses.unwrap().normalized_max(c).max(tx.mtx.tx.storage_mass())}}}
#[derive(Clone)]
struct Frontier(BTreeMap<TransactionId,FeerateTransactionKey>);
impl Frontier{fn insert(&mut self,k:FeerateTransactionKey){self.0.insert(k.id,k);}fn remove(&mut self,k:&FeerateTransactionKey){self.0.remove(&k.id);}}
#[derive(Clone)]
struct Spenders(BTreeMap<TransactionOutpoint,TransactionId>);
impl Spenders{fn remove_transaction(&mut self,tx:&MutableTransaction){for i in &tx.tx.inputs{self.0.remove(&i.previous_outpoint);}}}
#[derive(Clone)]
struct Config{mempool_mass_cofactors:MassCofactors}
#[derive(Clone)]
struct TransactionsPool{config:Config,all_transactions:MempoolTransactionCollection,parent_transactions:TransactionsEdges,chained_transactions:TransactionsEdges,estimated_size:usize,ready_transactions:Frontier,spenders:Spenders}
impl Pool for TransactionsPool{fn all(&self)->&MempoolTransactionCollection{&self.all_transactions}fn chained(&self)->&TransactionsEdges{&self.chained_transactions}}
#[derive(Clone)]
struct OrphanPool; // Intentionally empty: the manager pass targets main pool only.
impl OrphanPool{fn has(&self,_:&TransactionId)->bool{false}fn remove_orphan(&mut self,_:&TransactionId,_:bool,_:TxRemovalReason,_:&str)->RuleResult<Vec<MempoolTransaction>>{unreachable!()}fn update_orphans_after_transaction_removed(&mut self,_:&MempoolTransaction,_:bool)->RuleResult<Vec<MempoolTransaction>>{Ok(vec![])}}
struct Mempool{transaction_pool:TransactionsPool,orphan_pool:OrphanPool,accepted:HashSet<TransactionId>,order:Vec<TransactionId>}
impl Mempool{
 fn all_transaction_ids_with_priority(&self,p:Priority)->Vec<TransactionId>{self.order.iter().copied().filter(|i|self.transaction_pool.get(i).map(|t|t.priority)==Some(p)).collect()}
 fn get_transaction(&self,i:&TransactionId,_:TransactionQuery)->Option<MutableTransaction>{self.transaction_pool.get(i).map(|t|t.mtx.clone())}
 fn has_accepted_transaction(&self,i:&TransactionId)->bool{self.accepted.contains(i)}
 fn has_transaction(&self,i:&TransactionId,_:TransactionQuery)->bool{self.transaction_pool.has(i)}
 fn update_revalidated_transaction(&mut self,tx:MutableTransaction)->bool{self.transaction_pool.update_revalidated_transaction(tx)}
}
struct FixtureLock{inner:Mutex<Mempool>,reads:Cell<usize>,pop_race:Vec<TransactionId>,update_race:Vec<TransactionId>}
impl FixtureLock{
 fn read(&self)->MutexGuard<'_,Mempool>{let mut m=self.inner.lock().unwrap();let n=self.reads.get()+1;self.reads.set(n);
  // Snapshot, fetch, then populate lock. Each bounded case is <1000.
  if n==3{for i in &self.pop_race{m.remove_transaction(i,false,TxRemovalReason::Muted,"").unwrap();}}m}
 fn write(&self)->MutexGuard<'_,Mempool>{let mut m=self.inner.lock().unwrap();for i in &self.update_race{m.remove_transaction(i,false,TxRemovalReason::Muted,"").unwrap();}m}
}
struct MiningManager{config:Config,mempool:FixtureLock}
struct UnboundedSender<T>(Arc<Mutex<Vec<T>>>);
impl<T> UnboundedSender<T>{fn send(&self,t:T)->Result<(),()>{self.0.lock().unwrap().push(t);Ok(())}}
trait UtxoView{fn get(&self,p:&TransactionOutpoint)->Option<UtxoEntry>;}
struct State(BTreeMap<TransactionOutpoint,UtxoEntry>);
impl UtxoView for State{fn get(&self,p:&TransactionOutpoint)->Option<UtxoEntry>{self.0.get(p).cloned()}}
struct VirtualState;
trait ConsensusApi{fn populate_mempool_transactions_in_parallel(&self,ts:&mut[MutableTransaction])->Vec<TxResult<()>>;}
struct Consensus{state:State,invalid:HashSet<TransactionId>,trace:RefCell<Vec<Vec<TransactionId>>>,review:RefCell<Vec<String>>}
impl ConsensusApi for Consensus{
 fn populate_mempool_transactions_in_parallel(&self,ts:&mut[MutableTransaction])->Vec<TxResult<()>>{
  self.trace.borrow_mut().push(ts.iter().map(|t|t.id()).collect());ts.iter_mut().map(|t|{
   let z=VirtualState.populate_mempool_transaction_impl(t,&self.state);
   let result=if self.invalid.contains(&t.id()){Err(TxRuleError::InjectedInvalid)}else{z};
   self.review.borrow_mut().push(format!("{}:{}:{}",t.id(),if result.is_ok(){"Ok"}else if result==Err(TxRuleError::MissingTxOutpoints){"Missing"}else{"Invalid"},slots(t)));
   result
  }).collect()
 }
}
include!("original_methods.rs");
include!("topological.rs");
fn out(v:u64,version:u16,script:Vec<u8>,cov:Option<&str>)->Output{Output{value:v,script_public_key:ScriptPublicKey{version,script},covenant:cov.map(|s|Covenant{covenant_id:id(s)})}}
fn slot(o:Output,daa:u64,coinbase:bool)->UtxoEntry{UtxoEntry::new(o.value,o.script_public_key,daa,coinbase,o.covenant.map(|c|c.covenant_id))}
fn entry(k:&str,inputs:Vec<TransactionOutpoint>,outputs:Vec<Output>,slots:Vec<Option<UtxoEntry>>,high:bool,fee:u64,compute:u64,transient:u64,storage:u64,base:usize)->MempoolTransaction{
 let tx=Arc::new(Transaction{id:id(k),inputs:inputs.into_iter().map(|previous_outpoint|Input{previous_outpoint}).collect(),outputs,storage});
 let mtx=MutableTransaction{tx,entries:slots,calculated_fee:Some(fee),calculated_non_contextual_masses:Some(NonContextualMasses{compute_mass:compute,transient_mass:transient}),base_bytes:base};
 MempoolTransaction{mtx,priority:if high{Priority::High}else{Priority::Low}}
}
fn enc(s:&Option<UtxoEntry>)->String{if let Some(v)=s{format!("{}:{}:{}:{}:{}:{}",v.value,v.script_public_key.version,v.script_public_key.script.iter().map(|b|format!("{b:02x}")).collect::<String>(),v.daa,v.coinbase,v.covenant_id.map(|i|i.to_string()).unwrap_or_else(||"-".into()))}else{"-".into()}}
fn slots(t:&MutableTransaction)->String{t.entries.iter().map(enc).collect::<Vec<_>>().join(";")}
fn run(tag:&str,main:Vec<MempoolTransaction>,root:Vec<(TransactionOutpoint,UtxoEntry)>,order:Vec<TransactionId>,accepted:Vec<TransactionId>,pr:Vec<TransactionId>,ur:Vec<TransactionId>,invalid:Vec<TransactionId>,budget:u64){
 let config=Config{mempool_mass_cofactors:MassCofactors{reference:budget,transient:0.5,storage:1.0}};
 let all_transactions:MempoolTransactionCollection=main.iter().map(|t|(t.id(),t.clone())).collect();
 let mut parent_transactions=TransactionsEdges::new();let mut chained_transactions=TransactionsEdges::new();
 let mut ready=BTreeMap::new();let mut spenders=BTreeMap::new();
 for t in &main{
  let mut p=HashSet::new();for i in &t.mtx.tx.inputs{spenders.insert(i.previous_outpoint,t.id());if all_transactions.contains_key(&i.previous_outpoint.transaction_id){p.insert(i.previous_outpoint.transaction_id);chained_transactions.entry(i.previous_outpoint.transaction_id).or_default().insert(t.id());}}
  if p.is_empty(){ready.insert(t.id(),FeerateTransactionKey::from_tx(t,&config.mempool_mass_cofactors));}parent_transactions.insert(t.id(),p);
 }
 let before=main.iter().map(|t|t.mtx.mempool_estimated_bytes()).sum::<usize>();
 let pool=TransactionsPool{config:config.clone(),all_transactions,parent_transactions,chained_transactions,estimated_size:before,ready_transactions:Frontier(ready),spenders:Spenders(spenders)};
 let m=Mempool{transaction_pool:pool,orphan_pool:OrphanPool,accepted:accepted.into_iter().collect(),order};
 let mgr=MiningManager{config,mempool:FixtureLock{inner:Mutex::new(m),reads:Cell::new(0),pop_race:pr,update_race:ur}};
 let cv=Consensus{state:State(root.into_iter().collect()),invalid:invalid.into_iter().collect(),trace:RefCell::new(vec![]),review:RefCell::new(vec![])};
 let out=Arc::new(Mutex::new(vec![]));mgr.revalidate_high_priority_transactions(&cv,UnboundedSender(out.clone()));
 let m=mgr.mempool.inner.lock().unwrap();let p=&m.transaction_pool;
 let rows=p.all_transactions.values().map(|t|format!("{}={}:{}:{}:{}:{}",t.id(),t.mtx.calculated_fee.unwrap(),t.mtx.calculated_non_contextual_masses.unwrap().compute_mass,t.mtx.calculated_non_contextual_masses.unwrap().transient_mass,t.mtx.tx.storage_mass(),slots(&t.mtx))).collect::<Vec<_>>().join(",");
 println!("{tag}|{}|{}|{}|{}|{before}|{}|{}",cv.trace.borrow().iter().map(|c|seq(c.iter().copied())).collect::<Vec<_>>().join("/"),seq(out.lock().unwrap().iter().flatten().copied()),cv.review.borrow().join(","),seq(p.ready_transactions.0.keys().copied()),p.estimated_size,rows);
}
include!("cases.rs");
