// Exact original chain qualification and virtual commit method bodies
// with read-only actual-source semantic adapters. No actual RocksDB,
// original signature/SMT/window computation, network or status write.
#![allow(dead_code,unused_imports,private_interfaces)]
use std::{collections::{HashMap,HashSet},sync::Arc,cell::RefCell,ops::Deref};
#[derive(Clone,Copy,Debug,Hash,Eq,PartialEq)]struct Hash([u8;32]);type BlockHashMap<T>=HashMap<Hash,T>;type BlockHashSet=HashSet<Hash>;
macro_rules! trace{($($x:tt)*)=>{}}
#[derive(Clone)]struct Header{hash:Hash,utxo_commitment:Hash,accepted_id_merkle_root:Hash,pruning_point:Hash,daa_score:u64,parents:Vec<Hash>}impl Header{fn direct_parents(&self)->&[Hash]{&self.parents}}
#[derive(Clone)]struct Transaction{hash:Hash,payload:Vec<u8>}
#[derive(Debug)]enum RuleError{BadUTXOCommitment(Hash,Hash,Hash),BadAcceptedIDMerkleRoot(Hash,Hash,Hash),BadCoinbaseTransaction,WrongHeaderPruningPoint(Hash,Hash),WrongSelectedParentOrder(Hash,Hash,Hash),InvalidTransactionsInUtxoContext(usize,usize),Window,PMT}
use RuleError::*;type BlockProcessResult<T>=Result<T,RuleError>;
#[derive(Clone)]struct GhostdagData{selected_parent:Hash,blue_score:u64}type CompactGhostdagData=GhostdagData;impl GhostdagData{fn to_compact(&self)->Self{self.clone()}}impl From<&GhostdagData>for GhostdagData{fn from(x:&GhostdagData)->Self{x.clone()}}
#[derive(Clone)]struct MuHash(Hash);impl MuHash{fn finalize(&self)->Hash{self.0}}
#[derive(Clone)]struct UtxoDiff{add:u64,remove:u64}impl UtxoDiff{fn with_diff_in_place(&mut self,x:&Self)->Result<(),()>{record(24);self.add=x.add;self.remove=x.remove;Ok(())}}
#[derive(Clone)]struct BlockRewardData;type AcceptanceData=Vec<u64>;struct SeqCommit(Hash);struct DaaWindow{daa_score:u64,mergeset_non_daa:BlockHashSet}
#[derive(Clone)]struct ChainPath{added:Vec<Hash>,removed:Vec<Hash>}
#[derive(Clone)]struct UtxoProcessingContext{ghostdag_data:GhostdagData,multiset_hash:MuHash,mergeset_diff:UtxoDiff,mergeset_rewards:BlockHashMap<BlockRewardData>,pruning_sample_from_pov:Option<Hash>}
impl UtxoProcessingContext{fn new(g:GhostdagData,m:MuHash)->Self{Self{ghostdag_data:g,multiset_hash:m,mergeset_diff:UtxoDiff{add:0,remove:0},mergeset_rewards:HashMap::new(),pruning_sample_from_pov:None}}fn selected_parent(&self)->Hash{self.ghostdag_data.selected_parent}}
thread_local!{static TRACE:RefCell<Vec<u64>>=const{RefCell::new(Vec::new())};}fn record(n:u64){TRACE.with(|t|t.borrow_mut().push(n))}
struct WriteBatch{ops:Vec<u64>}impl Default for WriteBatch{fn default()->Self{Self{ops:vec![]}}}
struct Store(u64);impl Store{fn insert_batch<T>(&self,b:&mut WriteBatch,_h:Hash,_x:T)->Result<(),()>{b.ops.push(self.0);Ok(())}}trait Idempotent{fn idempotent(self)->Self;}impl Idempotent for Result<(),()>{fn idempotent(self)->Self{self}}
struct StatusGuard;struct StatusStore;#[derive(Debug)]enum BlockStatus{StatusUTXOValid}use BlockStatus::StatusUTXOValid;
impl StatusStore{fn set_batch(&self,b:&mut WriteBatch,_h:Hash,_s:BlockStatus)->Result<StatusGuard,()>{b.ops.push(7);Ok(StatusGuard)}}
struct DB;impl DB{fn write(&self,b:WriteBatch)->Result<(),()>{for e in b.ops{record(e)};record(8);Ok(())}}
mod kaspa_smt_store{pub mod processor{use super::super::*;pub struct SmtBuild{pub payload_and_ctx_digest:Hash,pub active_lanes_count:u64,pub inactivity_shortcut_block:Hash}impl SmtBuild{pub fn flush(self,_s:&(),b:&mut WriteBatch,_blue:u64,_h:Hash)->Result<(),()>{b.ops.push(5);Ok(())}}}}
use kaspa_smt_store::processor::SmtBuild;
mod model{pub mod stores{pub mod smt_metadata{use super::super::super::*;pub struct SmtBlockMetadata;impl SmtBlockMetadata{pub fn new(_p:Hash,_h:Hash,_a:u64)->Self{Self}}}}}
trait UtxoView{fn compose(&self,d:&UtxoDiff)->View;}struct View;impl UtxoView for View{fn compose(&self,_d:&UtxoDiff)->View{View}}
struct UtxoSet;impl UtxoView for UtxoSet{fn compose(&self,_d:&UtxoDiff)->View{View}}impl UtxoSet{fn write_diff_batch(&self,b:&mut WriteBatch,d:&UtxoDiff)->Result<(),()>{assert_eq!((d.add,d.remove),(19,9));b.ops.push(31);Ok(())}}
struct VirtualState{parents:Vec<Hash>,daa:u64,bits:u32,pmt:u64,root:Hash,seq:Hash,blue:u64}
impl VirtualState{fn new(p:Vec<Hash>,daa:u64,bits:u32,pmt:u64,m:MuHash,_diff:UtxoDiff,s:SeqCommit,_r:BlockHashMap<BlockRewardData>,_n:BlockHashSet,g:GhostdagData)->Self{Self{parents:p,daa,bits,pmt,root:m.0,seq:s.0,blue:g.blue_score}}}
struct StateStore;impl StateStore{fn set_batch(&self,b:&mut WriteBatch,_s:Arc<VirtualState>)->Result<(),()>{b.ops.push(32);Ok(())}}
struct VirtualStores{utxo_set:UtxoSet,state:StateStore}
struct RwLockUpgradableReadGuard<'a,T>(&'a T);impl<T>Deref for RwLockUpgradableReadGuard<'_,T>{type Target=T;fn deref(&self)->&T{self.0}}impl<'a,T>RwLockUpgradableReadGuard<'a,T>{fn upgrade(s:Self)->Self{s}}
struct ChainStore;impl ChainStore{fn write(&self)->&Self{self}fn apply_changes(&self,b:&mut WriteBatch,path:&ChainPath)->Result<(),()>{assert_eq!(path.added.len(),2);assert_eq!(path.removed.len(),1);b.ops.push(33);Ok(())}}
struct BodyStore{tx:Vec<Transaction>}impl BodyStore{fn get(&self,_h:Hash)->Result<Vec<Transaction>,()>{Ok(self.tx.clone())}}
struct DaaStore;impl DaaStore{fn get_mergeset_non_daa(&self,_h:Hash)->Result<BlockHashSet,()>{Ok(HashSet::new())}}
struct MinerData;struct CoinbaseData{miner_data:MinerData}struct ExpectedCoinbase{tx:Transaction}
struct CoinbaseManager{expected:Hash}impl CoinbaseManager{fn deserialize_coinbase_payload(&self,_p:&[u8])->Result<CoinbaseData,()>{record(13);Ok(CoinbaseData{miner_data:MinerData})}fn expected_coinbase_transaction(&self,_daa:u64,_m:MinerData,_g:&GhostdagData,_r:&BlockHashMap<BlockRewardData>,_n:&BlockHashSet)->Result<ExpectedCoinbase,()>{Ok(ExpectedCoinbase{tx:Transaction{hash:self.expected,payload:vec![]}})}}
mod hashing{pub mod tx{use super::super::*;pub fn hash(t:&Transaction)->Hash{t.hash}}}
struct PruningPointReply{pruning_point:Hash,pruning_sample:Hash}
struct PruningManager{point:Hash,sample:Hash}impl PruningManager{fn expected_header_pruning_point(&self,_g:CompactGhostdagData)->PruningPointReply{record(14);PruningPointReply{pruning_point:self.point,pruning_sample:self.sample}}}
#[derive(Debug,PartialEq)]enum TxValidationFlags{Full}
struct WindowManager{daa:u64,bits:u32,pmt:u64,mode:u64}
impl WindowManager{fn block_daa_window(&self,_g:&GhostdagData)->BlockProcessResult<DaaWindow>{record(20);if self.mode==1{return Err(Window)};Ok(DaaWindow{daa_score:self.daa,mergeset_non_daa:HashSet::new()})}fn calculate_difficulty_bits(&self,_g:&GhostdagData,_d:&DaaWindow)->u32{record(21);self.bits}fn calc_past_median_time(&self,_g:&GhostdagData)->BlockProcessResult<(u64,())>{record(22);if self.mode==2{return Err(PMT)};Ok((self.pmt,()))}}
struct Processor{block_transactions_store:BodyStore,daa_excluded_store:DaaStore,coinbase_manager:CoinbaseManager,pruning_point_manager:PruningManager,seq:Hash,own_good:bool,
 payload:Hash,shortcut:Hash,utxo_diffs_store:Store,utxo_multisets_store:Store,acceptance_data_store:Store,pruning_samples_store:Store,smt_stores:(),smt_metadata_store:Store,statuses_store:StatusStore,db:DB,window_manager:WindowManager,selected_chain_store:ChainStore,virtual_root:Hash,virtual_seq:Hash}
impl Processor{
 fn recompute_seq_commit(&self,_ctx:&mut UtxoProcessingContext,_h:&Header)->BlockProcessResult<(Hash,SmtBuild)>{record(12);Ok((self.seq,SmtBuild{payload_and_ctx_digest:self.payload,active_lanes_count:2,inactivity_shortcut_block:self.shortcut}))}
 fn validate_transactions_in_parallel<'a,V:UtxoView+Sync>(&self,tx:&'a[Transaction],_v:&V,_a:u64,_b:u64,f:TxValidationFlags,_p:Hash)->Vec<(&'a Transaction,usize)>{record(16);assert_eq!(f,TxValidationFlags::Full);if self.own_good{tx.iter().enumerate().skip(1).map(|(i,t)|(t,i)).collect()}else{vec![]}}
 fn calculate_utxo_state<V:UtxoView+Sync>(&self,c:&mut UtxoProcessingContext,_v:&V,_daa:u64){record(23);c.multiset_hash=MuHash(self.virtual_root);c.mergeset_diff=UtxoDiff{add:19,remove:9}}
 fn compute_seq_commit(&self,_ctx:&UtxoProcessingContext,_g:&GhostdagData,_daa:u64)->Hash{record(25);self.virtual_seq}
}
include!("qualification.rs");include!("commit_selected.rs");
fn hex(x:&str)->Hash{Hash((0..x.len()).step_by(2).map(|i|u8::from_str_radix(&x[i..i+2],16).unwrap()).collect::<Vec<_>>().try_into().unwrap())}
fn n(i:&mut std::str::SplitWhitespace)->u64{i.next().unwrap().parse().unwrap()}
fn h(i:&mut std::str::SplitWhitespace)->Hash{hex(i.next().unwrap())}
fn bad(h:Hash)->Hash{let mut x=h;x.0[0]^=1;x}
fn clear(){TRACE.with(|x|x.borrow_mut().clear())}fn trace_values()->Vec<u64>{TRACE.with(|x|x.borrow().clone())}
fn main(){
 let args:Vec<_>=std::env::args().collect();let raw=std::fs::read_to_string(&args[1]).unwrap();let mut i=raw.split_whitespace();assert_eq!(i.next(),Some("KBPVRF01"));let id=h(&mut i);let root=h(&mut i);let seq=h(&mut i);let point=h(&mut i);let sample=h(&mut i);let selected=h(&mut i);let other=h(&mut i);let cb=h(&mut i);let own=h(&mut i);let payload=h(&mut i);let shortcut=h(&mut i);let vr=h(&mut i);let vs=h(&mut i);let daa=n(&mut i);let bits=n(&mut i)as u32;let pmt=n(&mut i);let blue=n(&mut i);let source_daa=n(&mut i);assert!(i.next().is_none());
 let mut out=b"KBPVRF01".to_vec();
 for mode in 0u64..7{
  clear();let p=Processor{block_transactions_store:BodyStore{tx:vec![Transaction{hash:cb,payload:vec![]},Transaction{hash:own,payload:vec![]}]},daa_excluded_store:DaaStore,coinbase_manager:CoinbaseManager{expected:if mode!=0&&mode<=3{bad(cb)}else{cb}},pruning_point_manager:PruningManager{point,sample},seq,own_good:mode==0||mode>6,payload,shortcut,utxo_diffs_store:Store(1),utxo_multisets_store:Store(2),acceptance_data_store:Store(3),pruning_samples_store:Store(4),smt_stores:(),smt_metadata_store:Store(6),statuses_store:StatusStore,db:DB,window_manager:WindowManager{daa,bits,pmt,mode:0},selected_chain_store:ChainStore,virtual_root:vr,virtual_seq:vs};
  let header=Header{hash:id,utxo_commitment:if mode==1{bad(root)}else{root},accepted_id_merkle_root:if mode!=0&&mode<=2{bad(seq)}else{seq},pruning_point:if mode!=0&&mode<=4{bad(point)}else{point},daa_score:source_daa,parents:vec![if mode!=0&&mode<=5{other}else{selected}]};let g=GhostdagData{selected_parent:selected,blue_score:blue-1};let mut ctx=UtxoProcessingContext::new(g,MuHash(root));
  let r=p.verify_expected_utxo_state(&mut ctx,&View,&header);let gate=match r{Ok(build)=>{assert_eq!(ctx.pruning_sample_from_pov,Some(sample));p.commit_utxo_state(id,ctx.mergeset_diff,ctx.multiset_hash,vec![1],sample,build,blue-1);0},Err(BadUTXOCommitment(..))=>1,Err(BadAcceptedIDMerkleRoot(..))=>2,Err(BadCoinbaseTransaction)=>3,Err(WrongHeaderPruningPoint(..))=>4,Err(WrongSelectedParentOrder(..))=>5,Err(InvalidTransactionsInUtxoContext(..))=>6,Err(e)=>panic!("{e:?}")};assert_eq!(gate,mode);
  let t=trace_values();for v in [mode,gate,ctx.pruning_sample_from_pov.is_some()as u64,t.len()as u64]{out.extend(v.to_le_bytes())}for v in t{out.extend(v.to_le_bytes())}
 }
 for mode in 0..3u64{
  clear();let p=Processor{block_transactions_store:BodyStore{tx:vec![]},daa_excluded_store:DaaStore,coinbase_manager:CoinbaseManager{expected:cb},pruning_point_manager:PruningManager{point,sample},seq,own_good:true,payload,shortcut,utxo_diffs_store:Store(1),utxo_multisets_store:Store(2),acceptance_data_store:Store(3),pruning_samples_store:Store(4),smt_stores:(),smt_metadata_store:Store(6),statuses_store:StatusStore,db:DB,window_manager:WindowManager{daa,bits,pmt,mode},selected_chain_store:ChainStore,virtual_root:vr,virtual_seq:vs};
  let stores=VirtualStores{utxo_set:UtxoSet,state:StateStore};let path=ChainPath{added:vec![selected,id],removed:vec![other]};let mut diff=UtxoDiff{add:0,remove:0};let r=p.calculate_and_commit_virtual_state(RwLockUpgradableReadGuard(&stores),vec![id],GhostdagData{selected_parent:id,blue_score:blue},MuHash(root),&mut diff,&path);
  let gate=match r{Ok(v)=>{assert_eq!((v.parents.clone(),v.daa,v.bits,v.pmt,v.root,v.seq,v.blue),(vec![id],daa,bits,pmt,vr,vs,blue));0},Err(Window)=>1,Err(PMT)=>2,Err(e)=>panic!("{e:?}")};assert_eq!(gate,mode);
  let t=trace_values();for v in [mode,gate,t.len()as u64]{out.extend(v.to_le_bytes())}for v in t{out.extend(v.to_le_bytes())}
 }
 std::fs::write(&args[2],out).unwrap();println!("Original exact chain qualification / atomic chain data batch / virtual calculate + batch order; no real writes")
}
