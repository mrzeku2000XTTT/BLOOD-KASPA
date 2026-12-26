// Diagnostic terminal fixture for original selection-control loops.
// No block header, reward, PoW, wallet address, job or serialization.
use std::{cell::RefCell,rc::Rc,sync::Mutex,collections::hash_map::Entry};
macro_rules! error{($($t:tt)*)=>{}}
type SubnetworkId=[u8;20];
#[derive(Clone)]
struct Policy{max_block_mass:u64,lanes_per_block_limit:usize,gas_per_lane_limit:u64}
trait TemplateTransactionSelector{fn select_transactions(&mut self)->Vec<Transaction>;fn reject_selection(&mut self,tx_id:TransactionId);fn is_successful(&self)->bool;}
include!("original_selectors.rs");
#[derive(Clone,Copy,Debug,PartialEq,Eq)]
enum TemplateBuildMode{Standard,Infallible}
#[derive(Clone,Copy,PartialEq,Eq)]
struct MinerData; // empty diagnostic label only, no payout data.
#[derive(Clone)]
struct DiagnosticBlock{transactions:Vec<Transaction>}
#[derive(Clone)]
struct BlockTemplate{block:DiagnosticBlock,miner_data:MinerData,fees:Vec<u64>}
#[derive(Debug)]
enum BlockRuleError{InvalidTransactionsInNewBlock(HashMap<TransactionId,TxRuleError>)}
#[derive(Debug)]
enum BuilderError{ConsensusError(BlockRuleError)}
impl From<BlockRuleError> for BuilderError{fn from(x:BlockRuleError)->Self{Self::ConsensusError(x)}}
type BuilderResult<T>=Result<T,BuilderError>;
type MiningManagerResult<T>=Result<T,BuilderError>;
struct BlockTemplateBuilder;
impl BlockTemplateBuilder{
 // Never reached: no cache is supplied and no real template exists.
 fn modify_block_template(_: &dyn ConsensusApi,_:&MinerData,_:&BlockTemplate)->BuilderResult<BlockTemplate>{unreachable!()}
}
struct BlockTemplateCache;
struct CacheLock;
impl BlockTemplateCache{fn lock(&self,_:u64)->CacheLock{CacheLock}}
impl CacheLock{fn get_immutable_cached_template(&mut self)->Option<Arc<BlockTemplate>>{None}fn set_immutable_cached_template(&mut self,x:BlockTemplate)->Arc<BlockTemplate>{Arc::new(x)}}
#[derive(Default)]
struct AttemptTrace{mode:Option<TemplateBuildMode>,branch:&'static str,frontier:Vec<TransactionId>,initial_main:Vec<TransactionId>,batches:Vec<Vec<TransactionId>>,valid:Vec<TransactionId>,fees:Vec<u64>,invalid:Vec<(TransactionId,TxRuleError)>,success:bool,removed:Vec<TransactionId>}
type Traces=Rc<RefCell<Vec<AttemptTrace>>>;
struct TraceSelector{inner:Box<dyn TemplateTransactionSelector>,trace:Traces}
impl TemplateTransactionSelector for TraceSelector{
 fn select_transactions(&mut self)->Vec<Transaction>{let tx=self.inner.select_transactions();self.trace.borrow_mut().last_mut().unwrap().batches.push(tx.iter().map(|t|t.id()).collect());tx}
 fn reject_selection(&mut self,id:TransactionId){self.inner.reject_selection(id)}
 fn is_successful(&self)->bool{let v=self.inner.is_successful();self.trace.borrow_mut().last_mut().unwrap().success=v;v}
}
struct DiagnosticVirtualState;
struct StateStore;
impl StateStore{fn get(&self)->Option<Arc<DiagnosticVirtualState>>{Some(Arc::new(DiagnosticVirtualState))}}
struct VirtualStores{state:StateStore,utxo_set:()}
impl VirtualStores{fn read(&self)->&Self{self}}
struct VirtualProcessor{virtual_stores:VirtualStores,verdicts:BTreeMap<TransactionId,TxResult<u64>>,trace:Traces}
impl VirtualProcessor{
 fn validate_block_template_transactions_in_parallel(&self,txs:&[Transaction],_:&DiagnosticVirtualState,_:&())->Vec<TxResult<u64>>{
  let mut trace=self.trace.borrow_mut();let a=trace.last_mut().unwrap();
  txs.iter().map(|t|{let x=self.verdicts[&t.id()];match x{Ok(f)=>{a.valid.push(t.id());a.fees.push(f)},Err(e)=>a.invalid.push((t.id(),e))};x}).collect()
 }
 // Original terminal callback is replaced by a pure ID/fee receipt.
 // It does not calculate any coinbase, header, parents, hash or job.
 fn build_block_template_from_virtual_state(&self,_:Arc<DiagnosticVirtualState>,miner_data:MinerData,txs:Vec<Transaction>,calculated_fees:Vec<u64>)->Result<BlockTemplate,BlockRuleError>{
  Ok(BlockTemplate{block:DiagnosticBlock{transactions:txs},miner_data,fees:calculated_fees})
 }
}
mod original_virtual_scope{
 use super::*;
 type RuleError=BlockRuleError;
 mod hashbrown{pub use std::collections::HashMap;}
 include!("original_selection_virtual.rs");
}
struct SelectionConsensus{processor:VirtualProcessor}
impl ConsensusApi for SelectionConsensus{
 fn calculate_transaction_non_contextual_masses(&self,_:&Transaction)->TxResult<NonContextualMasses>{unreachable!()}
 fn get_virtual_daa_score(&self)->u64{0}
 fn get_virtual_state_approx_id(&self)->u64{0}
 fn build_block_template(&self,miner_data:MinerData,selector:Box<dyn TemplateTransactionSelector>,mode:TemplateBuildMode)->Result<BlockTemplate,BlockRuleError>{
  self.processor.trace.borrow_mut().last_mut().unwrap().mode=Some(mode);self.processor.build_block_template(miner_data,selector,mode)
 }
}
struct MiningManager{
 config:Config,mempool:Mutex<Mempool>,block_template_cache:BlockTemplateCache,policy:Policy,tapes:Vec<Vec<TransactionId>>,trace:Traces
}
trait WriteRead<T>{fn write(&self)->std::sync::MutexGuard<'_,T>;}
impl<T> WriteRead<T> for Mutex<T>{fn write(&self)->std::sync::MutexGuard<'_,T>{self.lock().unwrap()}}
impl MiningManager{
 fn build_selector(&self)->Box<dyn TemplateTransactionSelector>{
  let p=self.mempool.lock().unwrap();let m=&p.transaction_pool;let rows=m.all_transactions.keys().copied().collect::<Vec<_>>();let mut trace=self.trace.borrow_mut();
  if let Some(prev)=trace.last_mut(){prev.removed=prev.initial_main.iter().copied().filter(|i|!rows.contains(i)).collect()}
  let mut frontier=m.ready_transactions.0.clone();frontier.reverse();
  let total:u64=frontier.iter().map(|t|t.mtx.mass).sum();let tape=&self.tapes[trace.len()];
  // Exact original branch criterion. Unsupported mutating-tree random
  // branch never instantiated; Sequence receives explicit sampled IDs.
  let (branch,selector):(&str,Box<dyn TemplateTransactionSelector>)=if total<=self.policy.max_block_mass{
   assert!(tape.is_empty());("TakeAll",Box::new(TakeAllSelector::new(frontier.iter().map(|t|t.mtx.tx.clone()).collect(),self.policy.clone())))
  }else if total>4*self.policy.max_block_mass{
   let sample:SequenceSelectorInput=tape.iter().map(|i|{let x=frontier.iter().find(|t|t.id()==*i).unwrap();SequenceSelectorTransaction::new(x.mtx.tx.clone(),x.mtx.mass)}).collect();
   ("Sequence",Box::new(SequenceSelector::new(sample,self.policy.clone())))
  }else{panic!("outside bounded reference selection scope")};
  trace.push(AttemptTrace{branch,frontier:frontier.iter().map(|x|x.id()).collect(),initial_main:rows,..Default::default()});
  Box::new(TraceSelector{inner:selector,trace:self.trace.clone()})
 }
}
include!("original_selection_manager.rs");
impl std::fmt::Display for TxRuleError{fn fmt(&self,f:&mut std::fmt::Formatter)->std::fmt::Result{write!(f,"{self:?}")}}
impl std::fmt::Display for BuilderError{fn fmt(&self,f:&mut std::fmt::Formatter)->std::fmt::Result{write!(f,"{self:?}")}}
fn run_selection(tag:&str,mut m:Mempool,rows:Vec<(&str,[u8;20],u64,u8,u64)>,policy:Policy,tapes:Vec<Vec<TransactionId>>,max_attempts:u64){
 let mut verdicts=BTreeMap::new();
 for (i,l,g,k,f) in rows{
  let t=m.transaction_pool.all_transactions.get_mut(&id(i)).unwrap();
  let tx=Arc::make_mut(&mut t.mtx.tx);tx.subnetwork_id=l;tx.gas=g;
  verdicts.insert(id(i),match k{0=>Ok(f),1=>Err(TxRuleError::MissingTxOutpoints),2=>Err(TxRuleError::FixtureInvalid),_=>panic!()});
 }
 // Rebuild stub ready frontier Arcs (policy/ranks unchanged).
 for t in &mut m.transaction_pool.ready_transactions.0{*t=m.transaction_pool.all_transactions.get(&t.id()).unwrap().clone();}
 let mut cfg=m.config;cfg.maximum_build_block_template_attempts=max_attempts;
 let tr:Traces=Rc::new(RefCell::new(vec![]));
 let cons=SelectionConsensus{processor:VirtualProcessor{virtual_stores:VirtualStores{state:StateStore,utxo_set:()},verdicts,trace:tr.clone()}};
 let mgr=MiningManager{config:cfg,mempool:Mutex::new(m),block_template_cache:BlockTemplateCache,policy,tapes,trace:tr.clone()};
 let r=mgr.get_block_template(&cons,&MinerData).unwrap();
 let trace=tr.borrow();assert_eq!(trace.len(),mgr.tapes.len());
 for (i,a) in trace.iter().enumerate(){
  let returned=i+1==trace.len();let iv=a.invalid.iter().map(|(id,e)|format!("{}:{}",hx(*id),if *e==TxRuleError::MissingTxOutpoints{"Missing"}else{"Invalid"})).collect::<Vec<_>>().join(",");
  println!("{tag}_{i}|{:?}|{}|{}|{}|{}|{}|{iv}|{}|{}|{}",a.mode.unwrap(),a.branch,seq(a.frontier.iter().copied()),a.batches.iter().map(|b|seq(b.iter().copied())).collect::<Vec<_>>().join("/"),seq(a.valid.iter().copied()),a.fees.iter().map(|x|x.to_string()).collect::<Vec<_>>().join(","),a.success,returned,ids(a.removed.iter().copied()));
 }
 let m=mgr.mempool.lock().unwrap();println!("{tag}_final|{}|{}|{}|{}",seq(r.block.transactions.iter().map(|t|t.id())),r.fees.iter().map(|x|x.to_string()).collect::<Vec<_>>().join(","),ids(m.transaction_pool.all_transactions.keys().copied()),seq(m.transaction_pool.ready_transactions.0.iter().rev().map(|t|t.id())));
}
include!("selection_cases.rs");
