"""Compile original full transaction isolation, header-context and populated
amount/mass/sequence gates. Script callback is an ordering control only;
actual Blood script execution independently tested."""
import hashlib,json,os,subprocess,sys
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parents[1]
pins={
'consensus/src/processes/transaction_validator/tx_validation_in_isolation.rs':'820cc3ae6e3f7343154b21c455f21f22fecc3e0ab3324ab00e05abc741b8c847',
'consensus/src/processes/transaction_validator/tx_validation_in_utxo_context.rs':'8e6f22b0f0280df9c3baad39654e3ce15c0b25cc5a97b720add1bbdc721e6786',
'consensus/src/processes/transaction_validator/tx_validation_in_header_context.rs':'3790dbc361c1adc6acf4e74ea503361910e7f09658caac097edd3f1e6b393abb',
'consensus/core/src/mass/mod.rs':'044a6922ac8b3638ef720e90228323c578cad3a7236537513da8a9a423452718',
'consensus/core/src/constants.rs':'e972b0582b2e40566cb0fc1140da7cd7de88d681104a0b6b63d7a5b2e06d3a2e',
'consensus/core/src/subnets.rs':'c85de4ac1ff9bc4d5cb6129c89fb10da2391f804b71509160439c5455b6d19c6',
'crypto/hashes/src/lib.rs':'e4105fddf80926de1b985f1a2d1749a251ae001ed3f7041e02987e2f96773696',
'crypto/txscript/src/lib.rs':'365a6f05b7cfe747f6003774591f02c6dfeec9f91456931d2226edf04012ae41',
'crypto/txscript/src/opcodes/mod.rs':'d69e5a00dbc0a27f07c244bc986eeb22069492b6f8151aa2847447ad4ed00ad4'}
def read(p):
 a=(R/p).read_bytes();assert hashlib.sha256(a).hexdigest()==pins[p],p
 return a.decode()
def balanced(s,start):
 i=s.index(start);k=s.index('{',i);dep=1;j=k+1
 while dep:
  dep+=(s[j]=='{')-(s[j]=='}');j+=1
 return s[i:j]
iso=read(next(p for p in pins if 'in_isolation' in p))
utxo=read(next(p for p in pins if 'in_utxo_context' in p))
head=read(next(p for p in pins if 'in_header_context' in p))
mass=read('consensus/core/src/mass/mod.rs')
opcodes=read('crypto/txscript/src/opcodes/mod.rs')
cs=[]
for path,names in [('consensus/core/src/constants.rs',['SOMPI_PER_KASPA','MAX_SOMPI','TX_VERSION_TOCCATA','LOCK_TIME_THRESHOLD']),('consensus/core/src/subnets.rs',['SUBNETWORK_ID_SIZE','SUBNETWORK_NAMESPACE_LEN','SUBNETWORK_ZERO_TAIL_LEN']),('crypto/hashes/src/lib.rs',['HASH_SIZE']),('crypto/txscript/src/lib.rs',['SEQUENCE_LOCK_TIME_DISABLED','SEQUENCE_LOCK_TIME_MASK'])]:
 s=read(path)
 for n in names:cs.append(next(l for l in s.splitlines() if l.startswith('pub const '+n+':')))
isocode=iso[iso.index('impl TransactionValidator {'):iso.index('#[cfg(test)]')]
headcode=head[head.index('pub(crate) enum LockTimeType'):]
gates=['pub fn validate_populated_transaction_and_get_fee','fn check_feerate_threshold','fn check_transaction_coinbase_maturity','fn check_transaction_input_amounts','fn check_transaction_output_values','fn check_mass_commitment','fn check_sequence_lock','fn check_covenant_info']
impls='impl TransactionValidator{\n'+'\n'.join(balanced(utxo,n) for n in gates)+'\n'
flag='#[derive(Clone,Copy,PartialEq,Eq)]\n'+balanced(utxo,'pub enum TxValidationFlags')
m=balanced(mass,'pub fn utxo_plurality')+'\n'+balanced(mass,'pub trait UtxoPlurality')+'\n'+balanced(mass,'impl UtxoPlurality for UtxoEntry')+'\n'+balanced(mass,'impl UtxoPlurality for TransactionOutput')
m+='\n#[derive(Clone,Copy)]\n'+balanced(mass,'pub struct UtxoCell')+'\n'+balanced(mass,'impl UtxoCell')+'\n'+balanced(mass,'impl From<&UtxoEntry> for UtxoCell')+'\n'+balanced(mass,'impl From<&TransactionOutput> for UtxoCell')+'\n'+balanced(mass,'pub fn calc_storage_mass')
m+='\nimpl MassCalculator{'+balanced(mass,'pub fn calc_contextual_masses')+'}'
# Compile exact two opcode bodies with typed stack/output index adapter.
count=balanced(opcodes,'opcode OpTxOutputCount<0xb4, 1>')
amt=balanced(opcodes,'opcode OpTxOutputAmount<0xc2, 1>')
count=count[count.index('{'):]
amt=amt[amt.index('{'):]
src=r'''
#![allow(dead_code,private_bounds,private_interfaces,unused_variables)]
use std::{collections::HashSet,num::TryFromIntError};
CONST
#[derive(Debug)]
enum TxRuleError{
 NoTxInputs,TooManyInputs(usize,usize),TooBigSignatureScript(usize,usize),TooManyOutputs(usize,usize),TooBigScriptPublicKey(usize,usize),
 CoinbaseHasInputs(usize),CoinbaseNonZeroMassCommitment,CoinbaseTooManyOutputs(usize,u64),CoinbaseScriptPublicKeyTooLong(usize),
 TxOutZero(usize),TxOutTooHigh(usize),OutputsValueOverflow,TotalTxOutTooHigh,TxDuplicateInputs,
 TxHasGas(&'static str),UnknownTxVersion(u16),SubnetworksDisabled(SubnetworkId),SigopCountInV1(usize,u8),ComputeBudgetInV0(usize,u16),CovenantBindingInV0(usize),
 NotFinalized(usize),ImmatureCoinbaseSpend(usize,u64,u64,u64,u64),InputAmountOverflow,InputAmountTooHigh,SpendTooHigh(u64,u64),MassIncomputable,WrongMass(u64,u64),SequenceLockConditionsAreNotMet,FeerateTooLow,ScriptControl
}
type TxResult<T>=Result<T,TxRuleError>;
#[derive(Debug,Clone,Copy)]struct SubnetworkId([u8;20]);
impl SubnetworkId{fn as_bytes(&self)->&[u8]{&self.0}}
struct NativeSubnetwork;impl NativeSubnetwork{const FIRST_BYTE:u8=0;}
struct CoinbaseSubnetwork;impl CoinbaseSubnetwork{const FIRST_BYTE:u8=1;}
struct Commit{version:u16}
impl Commit{fn compute_budget(&self)->Option<u16>{(self.version==1).then_some(0)} fn sig_op_count(&self)->Option<u8>{(self.version==0).then_some(0)}}
struct ScriptPublicKey(Vec<u8>);impl ScriptPublicKey{fn script(&self)->&[u8]{&self.0}}
struct UtxoEntry{amount:u64,block_daa_score:u64,is_coinbase:bool,script_public_key:ScriptPublicKey,covenant_id:Option<()>}
struct TransactionOutput{value:u64,script_public_key:ScriptPublicKey,covenant:Option<()>}
struct TransactionInput{sequence:u64,previous_outpoint:u64,signature_script:Vec<u8>,compute_commit:Commit}
struct Transaction{version:u16,inputs:Vec<TransactionInput>,outputs:Vec<TransactionOutput>,storage:u64,entries:Vec<UtxoEntry>,subnetwork_id:SubnetworkId,gas:u64,lock_time:u64,script_bad:bool}
impl Transaction{fn storage_mass(&self)->u64{self.storage} fn is_coinbase(&self)->bool{self.subnetwork_id.0[0]==1&&self.subnetwork_id.0[1..].iter().all(|&b|b==0)}}
trait VerifiableTransaction{
 fn populated_inputs(&self)->impl ExactSizeIterator<Item=(&TransactionInput,&UtxoEntry)>+Clone;
 fn outputs(&self)->&[TransactionOutput];fn tx(&self)->&Transaction;fn is_coinbase(&self)->bool;
}
impl VerifiableTransaction for Transaction{
 fn populated_inputs(&self)->impl ExactSizeIterator<Item=(&TransactionInput,&UtxoEntry)>+Clone{self.inputs.iter().zip(self.entries.iter())}
 fn outputs(&self)->&[TransactionOutput]{&self.outputs}
 fn tx(&self)->&Transaction{self}
 fn is_coinbase(&self)->bool{self.is_coinbase()}
}
struct MassCalculator{storage_mass_parameter:u64}
struct ContextualMasses{storage_mass:u64}
impl ContextualMasses{fn new(storage_mass:u64)->Self{Self{storage_mass}}}
struct TransactionValidator{max_tx_inputs:usize,max_tx_outputs:usize,max_signature_script_len:usize,max_script_public_key_len:usize,coinbase_payload_script_public_key_max_len:u8,ghostdag_k:u8,coinbase_maturity:u64,mass_calculator:MassCalculator}
trait SeqCommitAccessor{}
struct CovenantsContext;
impl CovenantsContext{fn from_tx(_: &impl VerifiableTransaction)->TxResult<Self>{Ok(Self)}}
FLAG
MASS_BODY
ISOLATION_BODY
HEADER_BODY
GATES
 fn check_scripts(&self,t:&(impl VerifiableTransaction+Sync),_:CovenantsContext,_:u64,_:Option<&dyn SeqCommitAccessor>)->TxResult<()>{if t.tx().script_bad{Err(TxRuleError::ScriptControl)}else{Ok(())}}
}
#[derive(Debug,PartialEq,Eq)]enum TxScriptError{InvalidSource(String),InvalidOutputIndex(i32,usize),NumberTooBig(String)}
type OpResult=Result<(),TxScriptError>;
enum ScriptSource<'a>{TxInput{tx:&'a Transaction},Other}
struct Stack{data:Vec<i64>}
impl Stack{fn pop_items(&mut self)->Result<[i32;1],TxScriptError>{Ok([self.data.pop().unwrap().try_into().unwrap()])}}
struct Vm<'a>{script_source:ScriptSource<'a>,dstack:Stack}
fn push_number(n:i64,vm:&mut Vm)->OpResult{vm.dstack.data.push(n);Ok(())}
fn count(vm:&mut Vm)->OpResult COUNT_BODY
fn amount(vm:&mut Vm)->OpResult AMOUNT_BODY
type Input=(u64,u64,usize,u64,bool,u64,bool);
type Output=(u64,usize,bool);
fn run(name:&str,version:u16,subnet:[u8;20],gas:u64,lock:u64,ins:&[Input],outs:&[Output],storage:u64,pov:u64,script_bad:bool){
 let t=Transaction{version,storage,subnetwork_id:SubnetworkId(subnet),gas,lock_time:lock,script_bad,
 inputs:ins.iter().map(|x|TransactionInput{previous_outpoint:x.0,sequence:x.1,signature_script:vec![],compute_commit:Commit{version}}).collect(),
 entries:ins.iter().map(|x|UtxoEntry{script_public_key:ScriptPublicKey(vec![0x51;x.2]),amount:x.3,is_coinbase:x.4,block_daa_score:x.5,covenant_id:x.6.then_some(())}).collect(),
 outputs:outs.iter().map(|x|TransactionOutput{value:x.0,script_public_key:ScriptPublicKey(vec![0x51;x.1]),covenant:x.2.then_some(())}).collect()};
 let validator=TransactionValidator{max_tx_inputs:1000,max_tx_outputs:1000,max_signature_script_len:250000,max_script_public_key_len:10000,coinbase_payload_script_public_key_max_len:150,ghostdag_k:124,coinbase_maturity:1000,mass_calculator:MassCalculator{storage_mass_parameter:1000000000000}};
 let mut vm=Vm{script_source:ScriptSource::TxInput{tx:&t},dstack:Stack{data:vec![]}};
 count(&mut vm).unwrap();assert_eq!(vm.dstack.data.pop().unwrap(),outs.len() as i64);
 if outs.is_empty(){vm.dstack.data.push(0);assert_eq!(amount(&mut vm),Err(TxScriptError::InvalidOutputIndex(0,0)));}
 let result=validator.validate_tx_in_isolation(&t).and_then(|_|validator.validate_tx_in_header_context_with_args(&t,pov,500000000000)).and_then(|_|validator.validate_populated_transaction_and_get_fee(&t,pov,pov,TxValidationFlags::Full,None,None));
 let status=match result{
  Ok(fee)=>format!("OK|{fee}|{}",validator.mass_calculator.calc_contextual_masses(&t).unwrap().storage_mass),
  Err(TxRuleError::TxOutZero(_))=>"ISOLATION|ZERO_OUTPUT".into(),
  Err(TxRuleError::TxDuplicateInputs)=>"ISOLATION|DUPLICATE".into(),
  Err(TxRuleError::NoTxInputs)=>"ISOLATION|NO_INPUTS".into(),
  Err(TxRuleError::WrongMass(a,b))=>format!("MASS|{a}|{b}"),
  Err(TxRuleError::ImmatureCoinbaseSpend(..))=>"IMMATURE".into(),
  Err(TxRuleError::SequenceLockConditionsAreNotMet)=>"SEQUENCE".into(),
  Err(TxRuleError::NotFinalized(_))=>"FINALITY".into(),
  Err(TxRuleError::ScriptControl)=>"SCRIPT".into(),
  x=>panic!("{x:?}")
 };
 println!("{name}|{status}");
}
fn main(){CASES}
'''
for k,v in {'CONST':'\n'.join(cs),'FLAG':flag,'MASS_BODY':m,'ISOLATION_BODY':isocode,'HEADER_BODY':headcode,'GATES':impls,'COUNT_BODY':count,'AMOUNT_BODY':amt}.items():
 assert src.count(k)==1,(k,src.count(k));src=src.replace(k,v)
d=json.loads((H/'oracle.json').read_text())
lines=[];exp=[];b=lambda x:str(x).lower()
for c in d['cases']:
 t=c['tx'];inp=[]
 for i,v in zip(t['inputs'],c['view']):
  outpoint=int(i['previousOutpoint']['transactionId'][:2],16)*1000+i['previousOutpoint']['index']
  inp.append(f'({outpoint}u64,{i["sequence"]}u64,{len(bytes.fromhex(v["script"]))}usize,{v["amount"]}u64,{b(v["coinbase"])},{v["daa"]}u64,{b(v["cov"])})')
 outs=[f'({o["value"]}u64,{len(bytes.fromhex(o["scriptPublicKey"]))-2}usize,{b(o["covenant"] is not None)})' for o in t['outputs']]
 subnet='['+','.join(map(str,bytes.fromhex(t['subnetworkId'])))+']'
 lines.append(f'run("{c["name"]}",{t["version"]},{subnet},{t["gas"]}u64,{t["lockTime"]}u64,&['+','.join(inp)+'],&['+','.join(outs)+f'],{t["storageMass"]}u64,{c["pov"]}u64,{b(c["rust"]=="SCRIPT")});')
 r=c['rust']
 if r=='OK':r+=f'|{c["fee"]}|0'
 if r=='ISOLATION':r+='|'+c['isolation']
 if r=='MASS':r+='|0|1'
 exp.append(c['name']+'|'+r)
src=src.replace('CASES','\n'.join(lines))
out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True);p=out/'reference.rs';p.write_text(src)
subprocess.run([os.environ['RUSTC'],'--edition=2021','-Awarnings',str(p),'-O','-o',str(out/'reference')],check=True)
actual=subprocess.check_output([str(out/'reference')],text=True).splitlines()
assert actual==exp,(actual,exp)
receipt=dict(reference_pins=pins,compiled_exact=['full original TransactionValidator isolation implementation and its free helpers','original header-context validator','original populated validation orchestrator/amount/coinbase/mass/sequence/feerate methods','original UtxoCell/plurality/ctx/storage mass calculation','actual OpTxOutputCount and OpTxOutputAmount bodies'],adapter=['synthetic typed transaction/UTXO containers and equivalent commit tag accessors','covenant and script outcome are ordering stubs, real Blood VM separately executes all programs','isolated opcode receiver/stack adapters for count and nonexistent output index'],outputs=actual)
s=json.dumps(receipt,indent=2,sort_keys=True)+'\n'
if '--check' in sys.argv:assert(H/'rust-receipt.json').read_text()==s
else:(H/'rust-receipt.json').write_text(s)
print('original Rust ordered zero-output controls',len(actual),'opcode controls per case')
