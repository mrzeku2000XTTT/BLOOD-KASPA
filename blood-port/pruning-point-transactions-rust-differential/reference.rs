// Pinned original post-copy predicates + semantic store/event, serial
// iterator, scoped public P2PK script verification adapters.
#![allow(dead_code,unused_imports,unused_variables,private_interfaces,macro_expanded_macro_exports_accessed_by_absolute_paths)]
use std::{collections::{BTreeMap,HashMap},cell::{Cell,RefCell},fmt};
extern crate self as kaspa_hashes;
#[derive(Clone,Copy,Eq,PartialEq,Ord,PartialOrd,Hash,Debug,Default)]
pub struct Hash([u8;32]);
impl Hash{pub fn from_bytes(x:[u8;32])->Self{Self(x)}pub fn as_bytes(self)->[u8;32]{self.0}}
impl AsRef<[u8]> for Hash{fn as_ref(&self)->&[u8]{&self.0}}
impl fmt::Display for Hash{fn fmt(&self,f:&mut fmt::Formatter<'_>)->fmt::Result{for i in self.0{write!(f,"{i:02x}")?}Ok(())}}
const ZERO_HASH:Hash=Hash([0;32]);const HASH_SIZE:usize=32;
#[link(name="libsodium.so.23",kind="dylib",modifiers="+verbatim")]
unsafe extern "C"{fn crypto_generichash_blake2b(out:*mut u8,outlen:usize,input:*const u8,inlen:u64,key:*const u8,keylen:usize)->i32;}
pub mod blake2b_simd{
 #[derive(Clone)]pub struct State{key:Vec<u8>,data:Vec<u8>}
 pub struct Params{key:Vec<u8>,n:usize}
 pub struct Output([u8;32]);impl Output{pub fn as_bytes(&self)->&[u8]{&self.0}}
 impl Params{pub fn new()->Self{Self{key:vec![],n:32}}pub fn hash_length(mut self,n:usize)->Self{self.n=n;self}pub fn key(mut self,k:&[u8])->Self{self.key=k.to_vec();self}pub fn to_state(self)->State{assert_eq!(self.n,32);State{key:self.key,data:vec![]}}}
 impl State{pub fn update(&mut self,d:&[u8]){self.data.extend(d)}pub fn finalize(self)->Output{let mut out=[0;32];assert_eq!(unsafe{super::crypto_generichash_blake2b(out.as_mut_ptr(),32,self.data.as_ptr(),self.data.len()as u64,self.key.as_ptr(),self.key.len())},0);Output(out)}}
}
include!("hashers.rs");struct BlueWorkType([u8;24]);impl BlueWorkType{fn to_be_bytes(self)->[u8;24]{self.0}}
include!("extensions.rs");include!("constants.rs");include!("sighash_type.rs");
#[derive(Clone,Copy,Eq,PartialEq,Ord,PartialOrd,Hash,Debug)]
struct TransactionOutpoint{transaction_id:Hash,index:u32}
#[derive(Clone,Debug)]struct ScriptPublicKey{version:u16,script:Vec<u8>}
impl ScriptPublicKey{fn version(&self)->u16{self.version}fn script(&self)->&[u8]{&self.script}}
#[derive(Clone,Debug)]struct UtxoEntry{amount:u64,block_daa_score:u64,is_coinbase:bool,script_public_key:ScriptPublicKey,covenant_id:Option<Hash>}
#[derive(Clone,Copy,Debug)]struct ComputeCommit(u8);impl ComputeCommit{fn sig_op_count(&self)->Option<u8>{Some(self.0)}}
#[derive(Clone,Debug)]struct TransactionInput{previous_outpoint:TransactionOutpoint,sequence:u64,signature_script:Vec<u8>,compute_commit:ComputeCommit}
#[derive(Clone,Copy,Debug)]struct CovenantBinding{authorizing_input:u16,covenant_id:Hash}
#[derive(Clone,Debug)]struct TransactionOutput{value:u64,script_public_key:ScriptPublicKey,covenant:Option<CovenantBinding>}
#[derive(Clone,Copy,Debug)]struct SubnetworkId([u8;20]);impl AsRef<[u8]> for SubnetworkId{fn as_ref(&self)->&[u8]{&self.0}}impl SubnetworkId{fn is_native(self)->bool{self.0==[0;20]}}
#[derive(Clone,Debug)]struct Transaction{version:u16,inputs:Vec<TransactionInput>,outputs:Vec<TransactionOutput>,lock_time:u64,subnetwork_id:SubnetworkId,gas:u64,payload:Vec<u8>,storage_mass:u64}
impl Transaction{fn storage_mass(&self)->u64{self.storage_mass}fn id(&self)->Hash{ZERO_HASH /* log only, independent full ID/body in fixture */}}
trait VerifiableTransaction{
 fn tx(&self)->&Transaction;fn entries(&self)->&[UtxoEntry];
 fn populated_inputs(&self)->std::iter::Zip<std::slice::Iter<'_,TransactionInput>,std::slice::Iter<'_,UtxoEntry>>{self.inputs().iter().zip(self.entries().iter())}
 fn populated_input(&self,i:usize)->(&TransactionInput,&UtxoEntry){(&self.inputs()[i],&self.entries()[i])}
 fn inputs(&self)->&[TransactionInput]{&self.tx().inputs}
 fn outputs(&self)->&[TransactionOutput]{&self.tx().outputs}
 fn is_coinbase(&self)->bool{self.tx().subnetwork_id.0[0]==1}
 fn utxo(&self,i:usize)->Option<&UtxoEntry>{self.entries().get(i)}
}
struct PopulatedTransaction<'a>{tx:&'a Transaction,entries:Vec<UtxoEntry>}
impl<'a> PopulatedTransaction<'a>{fn new(tx:&'a Transaction,entries:Vec<UtxoEntry>)->Self{Self{tx,entries}}}
impl VerifiableTransaction for PopulatedTransaction<'_>{fn tx(&self)->&Transaction{self.tx}fn entries(&self)->&[UtxoEntry]{&self.entries}}
struct ValidatedTransaction<'a>{populated:PopulatedTransaction<'a>,fee:u64}
impl<'a> ValidatedTransaction<'a>{fn new(populated:PopulatedTransaction<'a>,fee:u64)->Self{Self{populated,fee}}}
impl VerifiableTransaction for ValidatedTransaction<'_>{fn tx(&self)->&Transaction{self.populated.tx()}fn entries(&self)->&[UtxoEntry]{self.populated.entries()}}
type UtxoMap=BTreeMap<TransactionOutpoint,UtxoEntry>;
trait UtxoView{fn get(&self,p:&TransactionOutpoint)->Option<UtxoEntry>;}
impl UtxoView for UtxoMap{fn get(&self,p:&TransactionOutpoint)->Option<UtxoEntry>{BTreeMap::get(self,p).cloned()}}
impl<T:UtxoView> UtxoView for &T{fn get(&self,p:&TransactionOutpoint)->Option<UtxoEntry>{(**self).get(p)}}
include!("sighash.rs");mod schnorr;
#[derive(Debug)]enum CovenantsError{AuthInputOutOfBounds(usize,u16),WrongGenesisCovenantId(usize,Hash)}
mod hashing{pub mod covenant_id{use crate::*;pub fn covenant_id<'a>(_:TransactionOutpoint,_:impl Iterator<Item=(u32,&'a TransactionOutput)>)->Hash{panic!("covenant genesis outside this v0 test scope")}}}
include!("covenants.rs");
#[derive(Debug)]enum TxRuleError{
 FeerateTooLow,ImmatureCoinbaseSpend(usize,TransactionOutpoint,u64,u64,u64),InputAmountOverflow,InputAmountTooHigh,SpendTooHigh(u64,u64),MassIncomputable,WrongMass(u64,u64),SequenceLockConditionsAreNotMet,MissingTxOutpoints,Script,Covenant(CovenantsError)
}
impl From<CovenantsError> for TxRuleError{fn from(x:CovenantsError)->Self{Self::Covenant(x)}}type TxResult<T>=Result<T,TxRuleError>;
impl fmt::Display for TxRuleError{fn fmt(&self,f:&mut fmt::Formatter<'_>)->fmt::Result{write!(f,"{self:?}")}}
include!("flags.rs");
struct ContextualMasses{storage_mass:u64}impl ContextualMasses{fn new(storage_mass:u64)->Self{Self{storage_mass}}}
struct MassCalculator{storage_mass_parameter:u64}
include!("mass.rs");
trait SeqCommitAccessor{fn selected(&self)->Hash;}
struct SeqAccess(Hash);impl SeqCommitAccessor for SeqAccess{fn selected(&self)->Hash{self.0}}impl SeqAccess{fn new(p:Hash,_:&(),_:&HeaderStore,_:u64)->Self{Self(p)}}
struct TransactionValidator{coinbase_maturity:u64,mass_calculator:MassCalculator,expected_parent:Hash}
impl TransactionValidator{
 // Only exact supported fixture script (native v0 P2PK), using compiled
 // original signature hash and independent public BIP340 EC verification.
 // Original script VM is NOT reimplemented or compiled here.
 fn check_scripts(&self,tx:&(impl VerifiableTransaction+Sync),ctx:CovenantsContext,_:u64,sp:Option<&dyn SeqCommitAccessor>)->TxResult<()>{
  if sp.map(|x|x.selected())!=Some(self.expected_parent)||!ctx.input_ctxs.is_empty()||!ctx.shared_ctxs.is_empty(){return Err(TxRuleError::Script)}
  if !tx.tx().subnetwork_id.is_native()||tx.tx().version!=0||tx.tx().lock_time!=0||tx.tx().gas!=0||!tx.tx().payload.is_empty(){return Err(TxRuleError::Script)}
  for (j,(inp,utxo))in tx.populated_inputs().enumerate(){
   let w=&inp.signature_script;let spk=utxo.script_public_key.script();if utxo.script_public_key.version()!=0||spk.len()!=34||spk[0]!=32||spk[33]!=0xac||utxo.covenant_id.is_some()||w.len()!=66||w[0]!=65||inp.compute_commit.0!=1{return Err(TxRuleError::Script)}
   let mode=SigHashType::from_u8(w[65]).map_err(|_|TxRuleError::Script)?;
   let digest=calc_schnorr_signature_hash(tx,j,mode,&SigHashReusedValuesUnsync::new());
   if !schnorr::verify(&spk[1..33],digest.as_ref(),&w[1..65]){return Err(TxRuleError::Script)}
  }Ok(())
 }
}
include!("validator.rs");
macro_rules! info{($($t:tt)*)=>{()}}macro_rules! warn{($($t:tt)*)=>{()}}
struct ThreadPool;impl ThreadPool{fn install<T>(&self,f:impl FnOnce()->T)->T{f()}}
trait ParIter<T>{fn par_iter(&self)->std::slice::Iter<'_,T>;}impl<T> ParIter<T> for Vec<T>{fn par_iter(&self)->std::slice::Iter<'_,T>{self.iter()}}
#[derive(Clone)]struct Header{direct_parents:Vec<Hash>,daa_score:u64}
impl Header{fn direct_parents(&self)->&[Hash]{&self.direct_parents}}
struct HeaderStore(Hash,Header);impl HeaderStore{fn get_header(&self,h:Hash)->Option<Header>{if h==self.0{Some(self.1.clone())}else{None}}}
struct TxStore(Hash,Vec<Transaction>);impl TxStore{fn get(&self,h:Hash)->Option<Vec<Transaction>>{if h==self.0{Some(self.1.clone())}else{None}}}
struct VirtualStores{utxo_set:UtxoMap}impl VirtualStores{fn upgradable_read(&self)->&Self{self}}
#[derive(Clone,Debug,Eq,PartialEq)]struct MuHash(Hash); // only already-root-checked identity passed through, not arithmetic here.
#[derive(Default)]struct UtxoDiff;#[derive(Default)]struct ChainPath;
#[derive(Clone,Copy)]struct StatusUTXOValid;
#[derive(Debug,Eq,PartialEq)]enum PruningImportError{NewPruningPointTxErrors,VirtualCalculationError}
type PruningImportResult<T>=Result<T,PruningImportError>;
#[derive(Debug,Eq,PartialEq)]enum Event{Multiset(Hash,Hash),UtxoValid(Hash),Batch(Vec<Event>),VirtualRequest(Vec<Hash>,Hash)}
#[derive(Default)]struct WriteBatch(Vec<Event>);struct Multisets;impl Multisets{fn set_batch(&self,b:&mut WriteBatch,h:Hash,m:MuHash)->Result<(),()>{b.0.push(Event::Multiset(h,m.0));Ok(())}}
struct Statuses;struct Guard;impl Statuses{fn set_batch(&self,b:&mut WriteBatch,h:Hash,_:StatusUTXOValid)->Result<Guard,()>{b.0.push(Event::UtxoValid(h));Ok(Guard)}}
struct Db(RefCell<Vec<Event>>);impl Db{fn write(&self,b:WriteBatch)->Result<(),()>{self.0.borrow_mut().push(Event::Batch(b.0));Ok(())}}
struct GhostdagManager;impl GhostdagManager{fn ghostdag(&self,p:&[Hash])->Vec<Hash>{p.to_vec()}}
struct VirtualStateProcessor{headers_store:HeaderStore,virtual_stores:VirtualStores,block_transactions_store:TxStore,transaction_validator:TransactionValidator,reachability_service:(),finality_depth:u64,thread_pool:ThreadPool,utxo_multisets_store:Multisets,statuses_store:Statuses,db:Db,ghostdag_manager:GhostdagManager,force_virtual_failure:bool}
impl VirtualStateProcessor{
 fn calculate_and_commit_virtual_state(&self,_:&VirtualStores,parents:Vec<Hash>,gd:Vec<Hash>,m:MuHash,_:&mut UtxoDiff,_:&ChainPath)->PruningImportResult<()>{assert_eq!(parents,gd);self.db.0.borrow_mut().push(Event::VirtualRequest(parents,m.0));if self.force_virtual_failure{Err(PruningImportError::VirtualCalculationError)}else{Ok(())}}
}
mod vp{use super::*;use super::SeqAccess as SeqCommitAccessor;include!("virtual_tx.rs");}
include!("tail.rs");
fn next<'a>(it:&mut std::str::SplitWhitespace<'a>)->&'a str{it.next().unwrap()}
fn num(it:&mut std::str::SplitWhitespace<'_>)->u64{next(it).parse().unwrap()}
fn bytes(it:&mut std::str::SplitWhitespace<'_>)->Vec<u8>{let t=next(it);if t=="-"{return vec![]}assert_eq!(t.len()%2,0);(0..t.len()/2).map(|i|u8::from_str_radix(&t[2*i..2*i+2],16).unwrap()).collect()}
fn hash(it:&mut std::str::SplitWhitespace<'_>)->Hash{Hash(bytes(it).try_into().unwrap())}
struct Fixture{row:u64,point:Hash,parent:Hash,daa:u64,root:Hash,rows:UtxoMap,txs:Vec<Transaction>}
fn read(it:&mut std::str::SplitWhitespace<'_>)->Fixture{
 let row=num(it);let point=hash(it);let parent=hash(it);let daa=num(it);let root=hash(it);let n=num(it);let count=num(it);let mut rows=UtxoMap::new();
 for _ in 0..n{let p=TransactionOutpoint{transaction_id:hash(it),index:num(it)as u32};let amount=num(it);let block_daa_score=num(it);let is_coinbase=num(it)!=0;let version=num(it)as u16;let script=bytes(it);let cov=bytes(it);assert!(cov.is_empty());assert!(rows.insert(p,UtxoEntry{amount,block_daa_score,is_coinbase,script_public_key:ScriptPublicKey{version,script},covenant_id:None}).is_none())}
 let mut txs=vec![];for _ in 0..count{let version=num(it)as u16;let ni=num(it);let no=num(it);let lock_time=num(it);let subnetwork_id=SubnetworkId(bytes(it).try_into().unwrap());let gas=num(it);let payload=bytes(it);let storage_mass=num(it);
 let mut inputs=vec![];for _ in 0..ni{let previous_outpoint=TransactionOutpoint{transaction_id:hash(it),index:num(it)as u32};let signature_script=bytes(it);let sequence=num(it);let compute_commit=ComputeCommit(num(it)as u8);assert_eq!(num(it),0);inputs.push(TransactionInput{previous_outpoint,sequence,signature_script,compute_commit})}
 let mut outputs=vec![];for _ in 0..no{let value=num(it);let version=num(it)as u16;let script=bytes(it);outputs.push(TransactionOutput{value,script_public_key:ScriptPublicKey{version,script},covenant:None})}
 txs.push(Transaction{version,inputs,outputs,lock_time,subnetwork_id,gas,payload,storage_mass})}
 Fixture{row,point,parent,daa,root,rows,txs}
}
fn processor(f:&Fixture,rows:UtxoMap,txs:Vec<Transaction>)->VirtualStateProcessor{
 VirtualStateProcessor{headers_store:HeaderStore(f.point,Header{direct_parents:vec![f.parent],daa_score:f.daa}),virtual_stores:VirtualStores{utxo_set:rows},block_transactions_store:TxStore(f.point,txs),transaction_validator:TransactionValidator{coinbase_maturity:200,mass_calculator:MassCalculator{storage_mass_parameter:10000},expected_parent:f.parent},reachability_service:(),finality_depth:200,thread_pool:ThreadPool,utxo_multisets_store:Multisets,statuses_store:Statuses,db:Db(RefCell::new(vec![])),ghostdag_manager:GhostdagManager,force_virtual_failure:false}
}
fn detail(p:&VirtualStateProcessor,f:&Fixture)->TxRuleError{let r=p.validate_transaction_in_utxo_context(&p.block_transactions_store.1[1],&p.virtual_stores.utxo_set,f.daa,f.daa,TxValidationFlags::Full,f.parent);match r{Err(e)=>e,Ok(_)=>panic!("expected direct predicate error")}}
fn no_writes(p:&VirtualStateProcessor,f:&Fixture){assert_eq!(p.post_copy(f.point,MuHash(f.root)),Err(PruningImportError::NewPruningPointTxErrors));assert!(p.db.0.borrow().is_empty())}
fn main(){
 let args:Vec<_>=std::env::args().collect();assert_eq!(args.len(),2);let raw=std::fs::read_to_string(&args[1]).unwrap();let mut it=raw.split_whitespace();assert_eq!(next(&mut it),"KBPTX001");assert_eq!(num(&mut it),2);
 for _ in 0..2{
  let f=read(&mut it);let p=processor(&f,f.rows.clone(),f.txs.clone());
  let vv=p.validate_transactions_in_parallel(&f.txs,&f.rows,f.daa,f.daa,TxValidationFlags::Full,f.parent);assert_eq!(vv.len(),f.txs.len()-1);
  for(v,i)in vv{let d=calc_schnorr_signature_hash(&v,0,SigHashType::from_u8(v.inputs()[0].signature_script[65]).unwrap(),&SigHashReusedValuesUnsync::new());println!("ACTUAL {} ordinal {} fee {} digest {} previous {}:{} amount {} daa {} coinbase {}",f.row,i,v.fee,d,v.inputs()[0].previous_outpoint.transaction_id,v.inputs()[0].previous_outpoint.index,v.entries()[0].amount,v.entries()[0].block_daa_score,v.entries()[0].is_coinbase);}
  assert!(p.post_copy(f.point,MuHash(f.root)).is_ok());assert_eq!(*p.db.0.borrow(),vec![Event::Batch(vec![Event::Multiset(f.point,f.root),Event::UtxoValid(f.point)]),Event::VirtualRequest(vec![f.point],f.root)]);
  // Positive only means original post-copy qualification and requested
  // virtual calculation, not actual transaction/state application.
  println!("ACTUAL {} root-bound rows {} bodies {} partial marker and single virtual request",f.row,f.rows.len(),f.txs.len());
  let mut vf=processor(&f,f.rows.clone(),f.txs.clone());vf.force_virtual_failure=true;assert_eq!(vf.post_copy(f.point,MuHash(f.root)),Err(PruningImportError::VirtualCalculationError));assert_eq!(vf.db.0.borrow().len(),2);println!("CONTROL {} virtual failure after partial marker",f.row);
  if f.txs.len()==1{continue}
  let prev=f.txs[1].inputs[0].previous_outpoint;
  let mut r=f.rows.clone();r.remove(&prev);let q=processor(&f,r,f.txs.clone());assert!(matches!(detail(&q,&f),TxRuleError::MissingTxOutpoints));no_writes(&q,&f);println!("CONTROL missing input refused before partial marker");
  let mut r=f.rows.clone();let x=r.get_mut(&prev).unwrap();x.is_coinbase=true;x.block_daa_score=f.daa-199;let q=processor(&f,r,f.txs.clone());assert!(matches!(detail(&q,&f),TxRuleError::ImmatureCoinbaseSpend(..)));no_writes(&q,&f);println!("CONTROL immature coinbase refused");
  let mut v=f.txs.clone();v[1].inputs[0].sequence=f.daa-f.rows[&prev].block_daa_score+1;let q=processor(&f,f.rows.clone(),v);assert!(matches!(detail(&q,&f),TxRuleError::SequenceLockConditionsAreNotMet));no_writes(&q,&f);println!("CONTROL sequence lock refused");
  let mut v=f.txs.clone();v[1].outputs[0].value=f.rows[&prev].amount+1;let q=processor(&f,f.rows.clone(),v);assert!(matches!(detail(&q,&f),TxRuleError::SpendTooHigh(..)));no_writes(&q,&f);println!("CONTROL spend too high refused");
  let mut v=f.txs.clone();v[1].storage_mass+=1;let q=processor(&f,f.rows.clone(),v);assert!(matches!(detail(&q,&f),TxRuleError::WrongMass(0,1)));no_writes(&q,&f);println!("CONTROL wrong storage mass refused");
  let mut v=f.txs.clone();v[1].inputs[0].signature_script[1]^=1;let q=processor(&f,f.rows.clone(),v);assert!(matches!(detail(&q,&f),TxRuleError::Script));no_writes(&q,&f);println!("CONTROL wrong signature refused");
  let mut v=f.txs.clone();v[1].inputs[0].signature_script[65]=0;let q=processor(&f,f.rows.clone(),v);assert!(matches!(detail(&q,&f),TxRuleError::Script));no_writes(&q,&f);println!("CONTROL invalid sighash type refused");
  let mut v=f.txs.clone();v.push(v[1].clone());let mut wrong=v[1].clone();wrong.inputs[0].signature_script[1]^=1;v[2]=wrong;
  let q=processor(&f,f.rows.clone(),v.clone());let accepted=q.validate_transactions_in_parallel(&v,&f.rows,f.daa,f.daa,TxValidationFlags::Full,f.parent);assert_eq!(accepted.len(),1);assert_eq!(accepted[0].1,1);no_writes(&q,&f);println!("CONTROL partial validated count must refuse whole point");
 }
 assert!(it.next().is_none());
}
