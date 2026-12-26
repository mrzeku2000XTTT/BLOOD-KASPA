"""Run exact original count entry, unlimited constructor wrapper, default
flags, meter, selected signature opcode and ordered multisig methods. Mock
only verifier results/stack/parser and surrounding context. Real public
signature and branch execution is separately tested in Blood."""
import hashlib,json,sys,os,subprocess
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parents[1]
pins={'crypto/txscript/src/lib.rs':'365a6f05b7cfe747f6003774591f02c6dfeec9f91456931d2226edf04012ae41',
'crypto/txscript/src/opcodes/mod.rs':'d69e5a00dbc0a27f07c244bc986eeb22069492b6f8151aa2847447ad4ed00ad4',
'crypto/txscript/src/runtime_resource_meter.rs':'e20be933cb5f49eabe2de9ccaa1fefbd9d5af3a7cf2c256c3fdbd0eab8875e6c',
'consensus/core/src/mass/units.rs':'5880e8edea9d193989cad7bb6d1497f05f504b8748713b2aefb78fc327e31098'}
def get(p):
 s=(R/p).read_bytes();assert hashlib.sha256(s).hexdigest()==pins[p];return s.decode()
def bal(s,start):
 i=s.index(start);k=s.index('{',i);j=k+1;d=1
 while d:d+=(s[j]=='{')-(s[j]=='}');j+=1
 return s[i:j]
lib=get('crypto/txscript/src/lib.rs');ops=get('crypto/txscript/src/opcodes/mod.rs');meter=get('crypto/txscript/src/runtime_resource_meter.rs');units=get('consensus/core/src/mass/units.rs')
meter=meter[meter.index('#[derive(Debug, Clone)]'):meter.index('#[cfg(test)]')]
flags=bal(lib,'pub struct EngineFlags')+'\n'+bal(lib,'impl Default for EngineFlags')
ctor=bal(lib,'pub fn from_transaction_input(')
count=bal(lib,'pub fn get_sig_op_count<T')
multi=bal(lib,'fn op_check_multisig_schnorr_or_ecdsa(')
sig=bal(ops,'opcode OpCheckSig<0xac, 1>');sig=sig[sig.index('{'):]
raw=bal(ops,'opcode OpCheckSigFromStack<0xd7, 1>');raw=raw[raw.index('{'):]
ecdsa=bal(ops,'opcode OpCheckSigFromStackECDSA<0xd8, 1>');ecdsa=ecdsa[ecdsa.index('{'):]
# Exact constant conversion source, verify independent rate pin.
gram_to_units=bal(units,'impl From<Gram> for ScriptUnits')
src=r'''
#![allow(dead_code,private_interfaces,private_bounds,unused_variables)]
use std::marker::PhantomData;
#[derive(Debug,Clone,Copy,PartialEq,Eq)]struct ScriptUnits(u64);
impl ScriptUnits{fn checked_sub(self,v:Self)->Option<Self>{self.0.checked_sub(v.0).map(Self)}}
impl std::ops::Sub for ScriptUnits{type Output=Self;fn sub(self,x:Self)->Self{Self(self.0-x.0)}}
impl From<u64> for ScriptUnits{fn from(x:u64)->Self{Self(x)}}
struct Gram(u64);
const SCRIPT_UNITS_PER_GRAM:u64=100;
GRAM_TO_UNITS
#[derive(Debug,Clone,PartialEq,Eq)]enum TxScriptError{ExceededCommittedScriptUnits{used:u64,limit:u64},InvalidInputIndex(i32,usize),InvalidPubKeyCount(String),InvalidSignatureCount(String),TooManyOperations(i32),InvalidStackOperation(usize,usize),InvalidSigHashType(u8),InvalidState(String),NullFail,EvalFalse}
METER
FLAGS
#[derive(Clone,Copy)]struct SigHashType(u8);
impl SigHashType{fn from_u8(x:u8)->Result<Self,()>{if matches!(x,1|2|4|129|130|132){Ok(Self(x))}else{Err(())}}}
type Hash=[u8;32];
const MAX_PUB_KEYS_PER_MUTLTISIG:i32=20;
const MAX_OPS_PER_SCRIPT:i32=201;
struct Cache;impl Cache{fn new(_:usize)->Self{Self}}
struct SigHashReusedValuesUnsync;impl SigHashReusedValuesUnsync{fn new()->Self{Self}}
struct CovenantsContext;trait SeqCommitAccessor{}
struct EngineCtx;
struct EngineContext<'a,Reused>{p:PhantomData<&'a Reused>}
impl EngineCtx{fn new(_: &Cache)->Self{Self} fn with_reused<'a,R>(self,_:&'a R)->EngineContext<'a,R>{EngineContext{p:PhantomData}}}
impl<'a,R> EngineContext<'a,R>{fn with_covenants_ctx(self,_:&CovenantsContext)->Self{self} fn with_seq_commit_accessor_opt(self,_:Option<&dyn SeqCommitAccessor>)->Self{self}}
#[derive(Clone,Copy)]enum Plan{Sig,Raw,Ecdsa,Skip,Empty,Multi,MultiFail,False}
struct TransactionInput{plan:Plan,prefix:u64,tail:u64}
struct UtxoEntry;
trait VerifiableTransaction{fn inputs(&self)->&[TransactionInput];fn utxo(&self,i:usize)->Option<&UtxoEntry>;}
struct Tx{ins:Vec<TransactionInput>,entry:UtxoEntry}
impl VerifiableTransaction for Tx{fn inputs(&self)->&[TransactionInput]{&self.ins}fn utxo(&self,i:usize)->Option<&UtxoEntry>{(i==0).then_some(&self.entry)}}
struct Stack{v:Vec<Vec<u8>>}
impl Stack{
 fn len(&self)->usize{self.v.len()} fn split_off(&mut self,i:usize)->Vec<Vec<u8>>{self.v.split_off(i)}
 fn pop_items(&mut self)->Result<[i32;1],TxScriptError>{let n=self.v.pop().ok_or(TxScriptError::InvalidStackOperation(1,0))?;Ok([n.first().copied().unwrap_or(0) as i32])}
 fn pop_raw<const N:usize>(&mut self)->Result<[Vec<u8>;N],TxScriptError>{if self.v.len()<N{return Err(TxScriptError::InvalidStackOperation(N,self.v.len()))}Ok(self.v.split_off(self.v.len()-N).try_into().unwrap())}
 fn pop_raw_bytes<const N:usize>(&mut self)->Result<[Vec<u8>;N],TxScriptError>{self.pop_raw()}
 fn push_item(&mut self,val:bool)->Result<(),TxScriptError>{self.v.push(if val{vec![1]}else{vec![]});Ok(())}
}
struct TxScriptEngine<'a,T:VerifiableTransaction,Reused>{input:&'a TransactionInput,runtime_resource_meter:RuntimeResourceMeter,num_ops:i32,dstack:Stack,p:PhantomData<(&'a T,Reused)>}
impl<'a,T:VerifiableTransaction,Reused> TxScriptEngine<'a,T,Reused>{
 CTOR
 // Standalone state adapter; the exact original wrapper controls the limit.
 fn from_transaction_input_with_script_units_limit(_tx:&'a T,input:&'a TransactionInput,_idx:usize,_entry:&'a UtxoEntry,_ctx:EngineContext<'a,Reused>,flags:EngineFlags,limit:ScriptUnits)->Self{
  Self{input,runtime_resource_meter:RuntimeResourceMeter::new_script_units(flags.sigop_script_units,limit),num_ops:0,dstack:Stack{v:vec![]},p:PhantomData}
 }
 fn used_sig_ops(&self)->u16{self.runtime_resource_meter.used_sig_ops()}
 fn check_schnorr_signature(&mut self,_:SigHashType,key:&[u8],sig:&[u8])->Result<bool,TxScriptError>{
  self.runtime_resource_meter.consume_sig_op_cost(1)?;Ok(key==sig)
 }
 fn check_ecdsa_signature(&mut self,t:SigHashType,key:&[u8],sig:&[u8])->Result<bool,TxScriptError>{self.check_schnorr_signature(t,key,sig)}
 fn check_schnorr_signature_with_msg_hash<F>(&mut self,key:&[u8],sig:&[u8],_:F)->Result<bool,TxScriptError>where F:FnOnce(&Reused)->Hash{
  self.runtime_resource_meter.consume_sig_op_cost(1)?;Ok(key==sig)
 }
 fn check_ecdsa_signature_with_msg_hash<F>(&mut self,key:&[u8],sig:&[u8],f:F)->Result<bool,TxScriptError>where F:FnOnce(&Reused)->Hash{self.check_schnorr_signature_with_msg_hash(key,sig,f)}
 MULTI
 // Parser and branch fixture adapter intentionally not original engine:
 // invoke original selected opcode bodies under exact meter, and model
 // pushed-byte prefix/suffix separately. Validity of public real witnesses
 // is established by native Blood separately.
 fn execute(&mut self)->Result<(),TxScriptError>{
  self.runtime_resource_meter.charge_newly_pushed_bytes(self.input.prefix)?;
  match self.input.plan{
   Plan::Sig=>{self.dstack.v=vec![vec![1,1],vec![1]];op_sig(self)?;},
   Plan::Raw=>{self.dstack.v=vec![vec![1],vec![0;32],vec![1]];op_raw(self)?;},
   Plan::Ecdsa=>{self.dstack.v=vec![vec![1],vec![0;32],vec![1]];op_ecdsa(self)?;},
   Plan::Skip=>{self.dstack.push_item(true)?;},
   Plan::Empty=>{self.dstack.v=vec![vec![],vec![1]];op_sig(self)?;assert!(self.dstack.v.pop().unwrap().is_empty());self.dstack.push_item(true)?;},
   Plan::Multi|Plan::MultiFail=>{
    let second=if matches!(self.input.plan,Plan::Multi){4}else{5};
    self.dstack.v=vec![vec![2,1],vec![second,1],vec![2],vec![1],vec![2],vec![3],vec![4],vec![4]];
    self.op_check_multisig_schnorr_or_ecdsa(false)?;
   },
   Plan::False=>{self.dstack.push_item(false)?;}
  }
  if self.dstack.v.last().map(|x|x.is_empty()).unwrap_or(true){return Err(TxScriptError::EvalFalse)}
  self.runtime_resource_meter.charge_newly_pushed_bytes(self.input.tail)?;
  Ok(())
 }
}
fn op_sig<T:VerifiableTransaction,R>(vm:&mut TxScriptEngine<T,R>)->Result<(),TxScriptError>SIG
fn op_raw<T:VerifiableTransaction,R>(vm:&mut TxScriptEngine<T,R>)->Result<(),TxScriptError>RAW
fn op_ecdsa<T:VerifiableTransaction,R>(vm:&mut TxScriptEngine<T,R>)->Result<(),TxScriptError>ECDSA
COUNT
fn run(name:&str,plan:Plan,prefix:u64,suffix:u64,committed:u64){
 let tx=Tx{ins:vec![TransactionInput{plan,prefix,tail:suffix}],entry:UtxoEntry};
 let reused=SigHashReusedValuesUnsync;
 let ctx=||EngineCtx::new(&Cache).with_reused(&reused);
 let mut bounded=TxScriptEngine::from_transaction_input_with_script_units_limit(&tx,&tx.ins[0],0,&tx.entry,ctx(),Default::default(),ScriptUnits(committed));
 let limited=bounded.execute();
 let result=get_sig_op_count(&tx,0,&CovenantsContext,None);
 let a=match result{Ok(n)=>format!("OK|{n}"),Err(TxScriptError::EvalFalse)=>"FALSE".into(),Err(TxScriptError::NullFail)=>"NULLFAIL".into(),x=>panic!("{x:?}")};
 let b=match limited{Ok(())=>format!("OK|{}",bounded.used_sig_ops()),Err(TxScriptError::ExceededCommittedScriptUnits{used,limit})=>format!("BUDGET|{used}|{limit}"),Err(TxScriptError::EvalFalse)=>"FALSE".into(),Err(TxScriptError::NullFail)=>"NULLFAIL".into(),x=>panic!("{x:?}")};
 println!("{name}|{a}|{b}");
}
fn main(){CASES}
'''
for key,val in [('GRAM_TO_UNITS',gram_to_units),('METER',meter),('FLAGS',flags),('CTOR',ctor),('MULTI',multi),('SIG',sig),('RAW',raw),('ECDSA',ecdsa),('COUNT',count)]:
 # Full-word placeholders avoid replacing count fields / opcode names.
 import re
 src,n=re.subn(r'(?<![a-zA-Z0-9_])'+key+r'(?![a-zA-Z0-9_])',lambda m:val,src,count=1);assert n==1,key
cases=[
 ('public_schnorr_stack_low_budget','Raw',9700,1,99999,'OK|1|BUDGET|109700|99999'),
 ('public_ecdsa_stack_low_budget','Ecdsa',9800,1,99999,'OK|1|BUDGET|109800|99999'),
 ('original_p2pk','Sig',0,1,109999,'OK|1|OK|1'),
 ('inactive_branch','Skip',0,0,99999,'OK|0|OK|0'),
 ('empty_signature_then_not','Empty',0,1,99999,'OK|0|OK|0'),
 ('ordered_multisig_four_attempts','Multi',303,1,409999,'OK|4|OK|4'),
 ('same_multisig_low_budget','Multi',303,1,309999,'OK|4|BUDGET|400303|309999'),
 ('late_multisig_nullfail','MultiFail',303,1,409999,'NULLFAIL|NULLFAIL'),
 ('false_clean_stack','False',0,0,99999,'FALSE|FALSE')]
src=src.replace('CASES','\n'.join(f'run("{n}",Plan::{p},{a},{b},{l});' for n,p,a,b,l,r in cases))
out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True);p=out/'reference.rs';p.write_text(src)
subprocess.run([os.environ['RUSTC'],'--edition=2021','-Awarnings',str(p),'-O','-o',str(out/'reference')],check=True)
actual=subprocess.check_output([str(out/'reference')],text=True).splitlines()
assert actual==[n+'|'+r for n,p,a,b,l,r in cases],actual
v=dict(reference_pins=pins,compiled_exact=['get_sig_op_count','from_transaction_input wrapper','EngineFlags default','Gram to ScriptUnits conversion','RuntimeResourceMeter','OpCheckSig','OpCheckSigFromStack','OpCheckSigFromStackECDSA','op_check_multisig_schnorr_or_ecdsa'],adapter=['typed fixture stack and limited parser/branch/pop controls','actual meter and selected original opcode bodies; public cryptographic validity independently established by Blood; verify callback uses deterministic key match','constructor interior stub receives exact original max limit; low commitment compared separately'],outputs=actual)
s=json.dumps(v,indent=2,sort_keys=True)+'\n'
if '--check' in sys.argv:assert(H/'rust-receipt.json').read_text()==s
else:(H/'rust-receipt.json').write_text(s)
print('Original count entry / metering / opcode controls',len(actual))
