// Additional std fixture shapes. Exact prevalidator, mass, limit,
// standardness, conflict and population methods are extracted in scratch.
use std::cell::Cell;
#[derive(Clone,Copy)]
struct SigScript(usize);impl SigScript{fn len(&self)->usize{self.0}}
#[derive(Clone,Copy)]
enum ComputeCommit{Sigops(u8),Budget(u16)}
impl ComputeCommit{
 fn version_expects_compute_budget_field(v:u16)->bool{v>=1}
 fn sig_op_count(&self)->Option<u8>{if let Self::Sigops(x)=self{Some(*x)}else{None}}
 fn compute_budget(&self)->Option<u16>{if let Self::Budget(x)=self{Some(*x)}else{None}}
}
#[derive(Clone,Copy)]
struct BlockMassLimits{compute:u64,transient:u64,storage:u64}
#[derive(Clone,Copy)]
struct BlockLaneLimits{gas_per_lane:u64}
type NonContextualMasses=Mass;
#[derive(Clone,Copy,Debug)]
enum TxRuleError{TooManyInputs(usize,usize),TooManyOutputs(usize,usize),SigopCountInV1(usize,u8),ComputeBudgetInV0(usize,u16)}
type TxResult<T>=Result<T,TxRuleError>;
impl From<TxRuleError> for RuleError{fn from(e:TxRuleError)->Self{Self::MassPrecheck(e)}}
#[derive(Clone,Copy,Debug)]
enum NonStandardError{RejectScriptPublicKeyVersion(TransactionId,usize),RejectOutputScriptClass(TransactionId,usize)}
type NonStandardResult<T>=Result<T,NonStandardError>;
impl From<NonStandardError> for RuleError{fn from(e:NonStandardError)->Self{Self::NonStandard(e)}}
impl From<PopulateError> for RuleError{fn from(_:PopulateError)->Self{Self::RejectImpossibleOutpoint}}
const MAX_SCRIPT_PUBLIC_KEY_VERSION:u16=0;
const HASH_SIZE:usize=32;
const SUBNETWORK_ID_SIZE:usize=20;
const GRAMS_PER_COMPUTE_BUDGET_UNIT:u64=100;
const GRAMS_PER_SIGOP_COUNT_UNIT:u64=1000;
const TRANSIENT_BYTE_TO_MASS_FACTOR:u64=4;
mod opcodes{pub mod codes{pub const OpData32:u8=32;pub const OpData33:u8=33;pub const OpCheckSig:u8=0xac;pub const OpCheckSigECDSA:u8=0xab;pub const OpBlake2b:u8=0xaa;pub const OpEqual:u8=0x87;}}
#[derive(PartialEq,Eq)]
enum ScriptClass{NonStandard,PubKey,PubKeyECDSA,ScriptHash}
impl ScriptPublicKey{fn version(&self)->u16{self.version}fn script(&self)->&[u8]{&self.script}}
type TransactionInput=Input;type TransactionOutput=Output;
struct MassCalculator{mass_per_tx_byte:u64,mass_per_script_pub_key_byte:u64}
struct Params{max_tx_inputs:usize,max_tx_outputs:usize}
struct MassConfig{params:Params}
struct MassServices{mass_calculator:MassCalculator}
struct ConsensusMass{config:MassConfig,services:MassServices}
trait ConsensusApi{fn calculate_transaction_non_contextual_masses(&self,transaction:&Transaction)->TxResult<NonContextualMasses>;}
struct ConsensusFixture{core:ConsensusMass,observed:Cell<Option<Mass>>}
impl ConsensusApi for ConsensusFixture{
 fn calculate_transaction_non_contextual_masses(&self,transaction:&Transaction)->TxResult<NonContextualMasses>{let r=self.core.calculate_transaction_non_contextual_masses(transaction);if let Ok(m)=r{self.observed.set(Some(m));}r}
}
struct TransactionPreValidation{transaction:MutableTransaction,feerate_threshold:Option<f64>}
include!("preflight_methods.rs");
fn pretx(name:&str,points:Vec<(&str,u32)>,outputs:Vec<Output>,slots:Vec<Option<UtxoEntry>>,coinbase:bool,version:u16,gas:u64,payload:usize,sizes:Vec<usize>,commits:Vec<ComputeCommit>)->MempoolTransaction{
 let mut p=pc(name,points,outputs,slots,true);
 let tx=Arc::make_mut(&mut p.mtx.tx);tx.version=version;tx.gas=gas;tx.payload=SigScript(payload);tx.coinbase=coinbase;
 for (i,input) in tx.inputs.iter_mut().enumerate(){input.signature_script=SigScript(sizes[i]);input.compute_commit=commits[i];}
 p.mtx.calculated_non_contextual_masses=None;p
}
fn run_pre(tag:&str,m:&Mempool,p:MempoolTransaction,rbf:RbfPolicy,max_inputs:usize,max_outputs:usize){
 let cons=ConsensusFixture{core:ConsensusMass{config:MassConfig{params:Params{max_tx_inputs:max_inputs,max_tx_outputs:max_outputs}},services:MassServices{mass_calculator:MassCalculator{mass_per_tx_byte:1,mass_per_script_pub_key_byte:10}}},observed:Cell::new(None)};
 let size=transaction_estimated_serialized_size(&p.mtx.tx);
 let r=m.pre_validate_and_populate_transaction(&cons,p.mtx,rbf);
 let (status,index,owner,threshold,slots)=match r{
  Ok(p)=>("Pass",String::new(),String::new(),p.feerate_threshold.map(|t|t.to_bits().to_string()).unwrap_or_default(),p.transaction.entries.iter().map(enc).collect::<Vec<_>>().join(";")),
  Err(e)=>{
   let (s,i,o)=match e{
    RuleError::RejectCoinbase(_)=>("Coinbase",None,None),
    RuleError::RejectAlreadyAccepted(_)=>("AlreadyAccepted",None,None),
    RuleError::RejectDuplicate(_)=>("Duplicate",None,None),
    RuleError::MassPrecheck(TxRuleError::TooManyInputs(..))=>("TooManyInputs",None,None),
    RuleError::MassPrecheck(TxRuleError::TooManyOutputs(..))=>("TooManyOutputs",None,None),
    RuleError::MassPrecheck(TxRuleError::SigopCountInV1(i,_))=>("SigopsInV1",Some(i),None),
    RuleError::MassPrecheck(TxRuleError::ComputeBudgetInV0(i,_))=>("BudgetInV0",Some(i),None),
    RuleError::RejectGas(..)=>("GasLimit",None,None),
    RuleError::RejectComputeMass(..)=>("ComputeLimit",None,None),
    RuleError::RejectTransientMass(..)=>("TransientLimit",None,None),
    RuleError::NonStandard(NonStandardError::RejectScriptPublicKeyVersion(_,i))=>("ScriptVersion",Some(i),None),
    RuleError::NonStandard(NonStandardError::RejectOutputScriptClass(_,i))=>("ScriptClass",Some(i),None),
    RuleError::RejectRbfNoDoubleSpend=>("RbfNoOwner",None,None),
    RuleError::RejectRbfTooManyDoubleSpendingTransactions=>("RbfTooManyOwners",None,None),
    RuleError::RejectDoubleSpendInMempool(_,o)=>(if rbf==RbfPolicy::Forbidden{"RbfForbidden"}else{"RbfMissingRate"},None,Some(o)),
    RuleError::RejectImpossibleOutpoint=>("ImpossibleOutpoint",None,None),
    _=>panic!("unexpected {e:?}")
   };(s,i.map(|i|i.to_string()).unwrap_or_default(),o.map(hx).unwrap_or_default(),String::new(),String::new())
  }
 };
 let mass=cons.observed.get().map(|m|format!("{size}:{}:{}",m.compute_mass,m.transient_mass)).unwrap_or_default();
 println!("{tag}|{status}|{index}|{owner}|{mass}|{threshold}|{slots}");
}
include!("preflight_cases.rs");
