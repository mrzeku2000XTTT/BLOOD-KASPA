"""Compile exact original populated validation orchestrator, numeric gates,
plurality and KIP9 mass calculation. Script and covenant callbacks are
standalone stage controls; real Blood signature/covenant VM tests separate.
"""
import hashlib,json,sys,subprocess,os
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parents[1]
pins={'consensus/src/processes/transaction_validator/tx_validation_in_utxo_context.rs':'8e6f22b0f0280df9c3baad39654e3ce15c0b25cc5a97b720add1bbdc721e6786','consensus/core/src/mass/mod.rs':'044a6922ac8b3638ef720e90228323c578cad3a7236537513da8a9a423452718','consensus/core/src/constants.rs':'e972b0582b2e40566cb0fc1140da7cd7de88d681104a0b6b63d7a5b2e06d3a2e','crypto/hashes/src/lib.rs':'e4105fddf80926de1b985f1a2d1749a251ae001ed3f7041e02987e2f96773696','crypto/txscript/src/lib.rs':'365a6f05b7cfe747f6003774591f02c6dfeec9f91456931d2226edf04012ae41'}
def read(p):
 raw=(R/p).read_bytes();assert hashlib.sha256(raw).hexdigest()==pins[p],p;return raw.decode()
def balanced(s,start):
 i=s.index(start);k=s.index('{',i);dep=1;j=k+1
 while dep:
  dep+=(s[j]=='{')-(s[j]=='}');j+=1
 return s[i:j]
tx=read(next(p for p in pins if 'validator' in p));mass=read('consensus/core/src/mass/mod.rs')
constant_lines=[]
for path,names in [('consensus/core/src/constants.rs',['SOMPI_PER_KASPA','MAX_SOMPI']),('crypto/hashes/src/lib.rs',['HASH_SIZE']),('crypto/txscript/src/lib.rs',['SEQUENCE_LOCK_TIME_DISABLED','SEQUENCE_LOCK_TIME_MASK'])]:
 source=read(path)
 for name in names:constant_lines.append(next(l for l in source.splitlines() if l.startswith('pub const '+name+':')))
gates=['pub fn validate_populated_transaction_and_get_fee','fn check_feerate_threshold','fn check_transaction_coinbase_maturity','fn check_transaction_input_amounts','fn check_transaction_output_values','fn check_mass_commitment','fn check_sequence_lock','fn check_covenant_info']
impls='impl TransactionValidator{\n'+'\n'.join(balanced(tx,n) for n in gates)+'\n'
flag='#[derive(Clone,Copy,PartialEq,Eq)]\n'+balanced(tx,'pub enum TxValidationFlags')
m=balanced(mass,'pub fn utxo_plurality')+'\n'+balanced(mass,'pub trait UtxoPlurality')+'\n'+balanced(mass,'impl UtxoPlurality for UtxoEntry')+'\n'+balanced(mass,'impl UtxoPlurality for TransactionOutput')
m+='\n#[derive(Clone,Copy)]\n'+balanced(mass,'pub struct UtxoCell')+'\n'+balanced(mass,'impl UtxoCell')+'\n'+balanced(mass,'impl From<&UtxoEntry> for UtxoCell')+'\n'+balanced(mass,'impl From<&TransactionOutput> for UtxoCell')+'\n'+balanced(mass,'pub fn calc_storage_mass')
m+='\nimpl MassCalculator{'+balanced(mass,'pub fn calc_contextual_masses')+'}'
src=r'''
#![allow(dead_code,private_bounds,private_interfaces)]
CONSTANT_LINES
#[derive(Debug)]
enum TxRuleError{ImmatureCoinbaseSpend(usize,u64,u64,u64,u64),InputAmountOverflow,InputAmountTooHigh,SpendTooHigh(u64,u64),MassIncomputable,WrongMass(u64,u64),SequenceLockConditionsAreNotMet,FeerateTooLow,CovenantControl,ScriptControl}
type TxResult<T>=Result<T,TxRuleError>;
struct ScriptPublicKey(Vec<u8>);
impl ScriptPublicKey{fn script(&self)->&[u8]{&self.0}}
struct UtxoEntry{amount:u64,block_daa_score:u64,is_coinbase:bool,script_public_key:ScriptPublicKey,covenant_id:Option<()>}
struct TransactionOutput{value:u64,script_public_key:ScriptPublicKey,covenant:Option<()>}
struct TransactionInput{sequence:u64,previous_outpoint:u64}
struct Transaction{inputs:Vec<TransactionInput>,outputs:Vec<TransactionOutput>,storage:u64,entries:Vec<UtxoEntry>,covenant_bad:bool,script_bad:bool}
impl Transaction{fn storage_mass(&self)->u64{self.storage}}
trait VerifiableTransaction{
 fn populated_inputs(&self)->impl ExactSizeIterator<Item=(&TransactionInput,&UtxoEntry)>+Clone;
 fn outputs(&self)->&[TransactionOutput];
 fn tx(&self)->&Transaction;
 fn is_coinbase(&self)->bool;
}
impl VerifiableTransaction for Transaction{
 fn populated_inputs(&self)->impl ExactSizeIterator<Item=(&TransactionInput,&UtxoEntry)>+Clone{self.inputs.iter().zip(self.entries.iter())}
 fn outputs(&self)->&[TransactionOutput]{&self.outputs}
 fn tx(&self)->&Transaction{self}
 fn is_coinbase(&self)->bool{false}
}
struct MassCalculator{storage_mass_parameter:u64}
struct ContextualMasses{storage_mass:u64}
impl ContextualMasses{fn new(storage_mass:u64)->Self{Self{storage_mass}}}
struct TransactionValidator{coinbase_maturity:u64,mass_calculator:MassCalculator}
trait SeqCommitAccessor{}
struct CovenantsContext;
impl CovenantsContext{
 fn from_tx(t:&impl VerifiableTransaction)->TxResult<Self>{if t.tx().covenant_bad{Err(TxRuleError::CovenantControl)}else{Ok(Self)}}
}
FLAG
MASS_BODY
GATES
// ONLY purpose is observing original orchestrator call precedence. This
// does not claim any Rust cryptographic or covenant conformance in the stub.
fn check_scripts(&self,t:&(impl VerifiableTransaction+Sync),_:CovenantsContext,_:u64,_:Option<&dyn SeqCommitAccessor>)->TxResult<()>{if t.tx().script_bad{Err(TxRuleError::ScriptControl)}else{Ok(())}}
}
type In=(u64,u64,bool,u64,usize,bool);
type Out=(u64,usize,bool);
fn run(name:&str,ins:&[In],outs:&[Out],pov:u64,maturity:u64,param:u64,committed:u64,cov_bad:bool,script_bad:bool){
 let t=Transaction{inputs:ins.iter().enumerate().map(|(i,x)|TransactionInput{sequence:x.3,previous_outpoint:i as u64}).collect(),outputs:outs.iter().map(|x|TransactionOutput{value:x.0,script_public_key:ScriptPublicKey(vec![0x51;x.1]),covenant:x.2.then_some(())}).collect(),storage:committed,entries:ins.iter().map(|x|UtxoEntry{amount:x.0,block_daa_score:x.1,is_coinbase:x.2,script_public_key:ScriptPublicKey(vec![0x51;x.4]),covenant_id:x.5.then_some(())}).collect(),covenant_bad:cov_bad,script_bad};
 let v=TransactionValidator{coinbase_maturity:maturity,mass_calculator:MassCalculator{storage_mass_parameter:param}};
 let r=v.validate_populated_transaction_and_get_fee(&t,pov,pov,TxValidationFlags::Full,None,None);
 let s=match r{
  Ok(f)=>format!("OK|{f}|{}",v.mass_calculator.calc_contextual_masses(&t).unwrap().storage_mass),
  Err(TxRuleError::ImmatureCoinbaseSpend(i,..))=>format!("IMMATURE|{i}"),
  Err(TxRuleError::InputAmountOverflow)=>"INPUT_OVERFLOW".into(),
  Err(TxRuleError::InputAmountTooHigh)=>"INPUT_TOO_HIGH".into(),
  Err(TxRuleError::SpendTooHigh(a,b))=>format!("SPEND_TOO_HIGH|{a}|{b}"),
  Err(TxRuleError::WrongMass(a,b))=>format!("WRONG_MASS|{a}|{b}"),
  Err(TxRuleError::SequenceLockConditionsAreNotMet)=>"SEQUENCE".into(),
  Err(TxRuleError::CovenantControl)=>"COVENANT_CONTROL".into(),
  Err(TxRuleError::ScriptControl)=>"SCRIPT_CONTROL".into(),
  x=>panic!("{x:?}")
 };
 println!("{name}|{s}")
}
fn main(){CASES}
'''
for k,v in {'FLAG':flag,'MASS_BODY':m,'GATES':impls,'CONSTANT_LINES':'\n'.join(constant_lines)}.items():
 assert src.count(k)==1;src=src.replace(k,v)
d=json.loads((H/'oracle.json').read_text());lines=[];expected=[]
b=lambda x:str(x).lower()
def line(c,cov=False,script=False):
 a='&['+','.join(f'({x["amount"]}u64,{x["daa"]}u64,{b(x["coinbase"])},{x["sequence"]}u64,{x["script_len"]}usize,{b(x["covenant"])})' for x in c['inputs'])+']'
 o='&['+','.join(f'({x["amount"]}u64,{x["script_len"]}usize,{b(x["covenant"])})' for x in c['outputs'])+']'
 return 'run('+json.dumps(c['name'])+','+a+','+o+','+','.join(f'{c[k]}u64' for k in ('pov','maturity','param','committed'))+','+b(cov)+','+b(script)+');'
for c in d['cases']:
 lines.append(line(c));r=c['result'];s=r['status']
 if s=='OK':s+=f'|{r["fee"]}|{r["storage"]}'
 elif s=='IMMATURE':s+=f'|{r["index"]}'
 elif s=='SPEND_TOO_HIGH':s+=f'|{r["total_out"]}|{r["total_in"]}'
 elif s=='WRONG_MASS':s+=f'|{r["calculated"]}|{r["committed"]}'
 # Original sequence error does not expose input index.
 expected.append(c['name']+'|'+s)
for name,source,cov,script,status in [('mass_before_cov_script','wrong_mass_precedes_sequence',True,True,'WRONG_MASS|11|12'),('seq_before_cov_script','relative_fails_one_over',True,True,'SEQUENCE'),('cov_before_script','current_one_input_fee_mass',True,True,'COVENANT_CONTROL'),('script_last','current_one_input_fee_mass',False,True,'SCRIPT_CONTROL')]:
 c=dict(next(c for c in d['cases'] if c['name']==source),name=name);lines.append(line(c,cov,script));expected.append(name+'|'+status)
src=src.replace('CASES','\n'.join(lines))
out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True);p=out/'reference.rs';p.write_text(src)
subprocess.run([os.environ['RUSTC'],'--edition=2021','-Awarnings',str(p),'-O','-o',str(out/'reference')],check=True)
actual=subprocess.check_output([str(out/'reference')],text=True).splitlines();assert actual==expected,(actual,expected)
receipt=dict(reference_pins=pins,compiled_exact=gates+['TxValidationFlags','utxo_plurality','UtxoCell conversion','calc_storage_mass','calc_contextual_masses'],adapter=['public/synthetic typed UTXO/transaction view, no signing','covenant/script callback controls only; actual Blood VM tests independently','sequence error does not encode index in Rust'],outputs=actual)
s=json.dumps(receipt,indent=2,sort_keys=True)+'\n'
if '--check' in sys.argv:assert(H/'rust-receipt.json').read_text()==s
else:(H/'rust-receipt.json').write_text(s)
print('Exact original Rust populated validation/ordering cases',len(actual))
