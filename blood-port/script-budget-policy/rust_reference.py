"""Exact original SDK/scanner/tag/budget bodies; small standalone parser/VM
adapter. Deprecated ZK verification not invoked; explicit unavailable boundary.
"""
import hashlib,json,sys,subprocess,os,re
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parents[1]
pins={
'crypto/txscript/src/lib.rs':'365a6f05b7cfe747f6003774591f02c6dfeec9f91456931d2226edf04012ae41',
'crypto/txscript/src/opcodes/mod.rs':'d69e5a00dbc0a27f07c244bc986eeb22069492b6f8151aa2847447ad4ed00ad4',
'crypto/txscript/src/opcodes/macros.rs':'ab52f4a7e7b14a3c0a2487ef999c53bf771f1a7dd9f1b91d5848ebe343d9e822',
'crypto/txscript/src/script_class.rs':'7199dfe439441e3c25cabc25b73d0afe065122828ea2bb864257a4cb49bd9b66',
'crypto/txscript/src/data_stack.rs':'1ca3024dc0eb1d7eb431d9e643cf1191d55f88daa0b7846bcf0077a502f5ea58',
'crypto/txscript/src/zk_precompiles/mod.rs':'0b74a7c6b9b8a3ce7445bc5cb64da9a3843a3e23a709ac20c1ebda78dc86dc27',
'crypto/txscript/src/zk_precompiles/tags.rs':'b16cefed563716e3c11c2c1982944398d6ca666ac8f7e559a7ad4b3f1fe6a0c5',
'crypto/txscript/src/zk_precompiles/error.rs':'385f715a521ec6a891e61217091cd99d30414672306132a6b9429489e1780929',
'crypto/txscript/src/runtime_resource_meter.rs':'e20be933cb5f49eabe2de9ccaa1fefbd9d5af3a7cf2c256c3fdbd0eab8875e6c',
'consensus/core/src/mass/units.rs':'5880e8edea9d193989cad7bb6d1497f05f504b8748713b2aefb78fc327e31098',
}
def get(p):
 s=(R/p).read_bytes();assert hashlib.sha256(s).hexdigest()==pins[p],p;return s.decode()
def balanced(s,start):
 i=s.index(start);k=s.index('{',i);dep=1;j=k+1
 while dep:
  dep+=(s[j]=='{')-(s[j]=='}');j+=1
 return s[i:j]
for p in pins:get(p)
lib=get('crypto/txscript/src/lib.rs');ops=get('crypto/txscript/src/opcodes/mod.rs');stack=get('crypto/txscript/src/data_stack.rs')
tags=get('crypto/txscript/src/zk_precompiles/tags.rs');zk=get('crypto/txscript/src/zk_precompiles/mod.rs')
units=get('consensus/core/src/mass/units.rs');meter=get('crypto/txscript/src/runtime_resource_meter.rs')
# Copy all original opcode numeric definitions, including aliases.
codes=[]
for m in re.finditer(r'opcode\s+(?:\|(\w+)\|\s*)?(\w+)<(0x[0-9a-f]+),',ops,re.I):
 for name in (m[1],m[2]):
  if name:codes.append(f'pub const {name}:u8={m[3]};')
assert len(codes)>=256 and any('OpTrue:' in c for c in codes)
fn_names=['pub fn p2sh_sig_scanner','pub fn get_sig_op_count_upper_bound','pub fn estimate_script_units_upper_bound','pub fn get_zk_script_units_upper_bound','fn get_zk_script_units_upper_bound_by_opcodes','fn get_sig_op_count_by_opcodes','pub fn parse_script<']
originals='\n'.join(balanced(lib,n) for n in fn_names)
originals+='\n'+balanced(ops,'pub fn to_small_int')+'\n'+balanced(stack,'pub fn deserialize_i64')
class_impl='impl ScriptClass{'+balanced(get('crypto/txscript/src/script_class.rs'),'pub fn is_pay_to_script_hash')+'}'
tag_impl='#[derive(Copy,Clone)]\n'+balanced(tags,'pub enum ZkTag')+'\n'+balanced(tags,'impl TryFrom<u8> for ZkTag')+'\n'+balanced(tags,'impl ZkTag')
tag_impl+='\n'+balanced(zk,'pub(crate) fn parse_tag')+'\n'+balanced(zk,'pub fn compute_zk_cost')
consts='\n'.join(l for l in units.splitlines() if l.startswith('pub const ') and 'u64 =' in l)
unit_impl=consts+'\n'+balanced(units,'pub const fn free_script_units_per_input')+'\n#[derive(Copy,Clone,Debug,PartialEq,Eq)]\n'+units[units.index('pub struct ScriptUnits(pub u64);'):units.index('impl From<ScriptUnits> for u64')]
unit_impl+='\n#[derive(Copy,Clone,Debug,PartialEq,Eq)]\n'+units[units.index('pub struct ComputeBudget(pub u16);'):units.index('#[derive(',units.index('impl From<ComputeBudget> for u16'))]
unit_impl+='\n#[derive(Copy,Clone)]\npub struct Gram(pub u64);\n'+balanced(units,'impl From<Gram> for ScriptUnits')
meter_impl=balanced(meter,'pub struct RuntimeResourceMeter')+'\n'+balanced(meter,'impl RuntimeResourceMeter')
opcode=balanced(ops,'opcode OpZkPrecompile<0xa6, 1>')[len('opcode OpZkPrecompile<0xa6, 1>(self, vm) '):]
src=r'''
#![allow(non_upper_case_globals,deprecated,private_bounds,private_interfaces,dead_code)]
use std::{fmt::{Display,Formatter},convert::{TryFrom,TryInto},mem::size_of};
pub mod codes {CODES}
mod opcodes{pub use crate::codes;}
const MAX_PUB_KEYS_PER_MUTLTISIG:i32=20;
trait VerifiableTransaction:'static{}
trait SigHashReusedValues:'static{}
struct PopulatedTransaction;
impl VerifiableTransaction for PopulatedTransaction{}
struct SigHashReusedValuesUnsync;
impl SigHashReusedValues for SigHashReusedValuesUnsync{}
type DynOpcodeImplementation<T,R>=Box<dyn OpCodeImplementation<T,R>>;
trait OpCodeImplementation<T,R>{fn value(&self)->u8;fn get_data(&self)->&[u8];}
struct Op{code:u8,data:Vec<u8>}
impl<T,R> OpCodeImplementation<T,R> for Op{fn value(&self)->u8{self.code}fn get_data(&self)->&[u8]{&self.data}}
trait IterTools:Iterator+Sized{
 fn collect_vec(self)->Vec<Self::Item>{self.collect()}
 fn batching<B,F>(mut self,mut f:F)->impl Iterator<Item=B> where F:FnMut(&mut Self)->Option<B>{std::iter::from_fn(move||f(&mut self))}
}
impl<I:Iterator> IterTools for I{}
#[derive(Debug)]
enum TxScriptError{MalformedPush,EmptyStack,NotMinimalData(String),ZkIntegrity(String),ExceededCommittedScriptUnits{used:u64,limit:u64},VerifierUnavailable}
#[derive(Debug)]pub enum ZkIntegrityError{UnknownTag(u8)}
impl Display for ZkIntegrityError{fn fmt(&self,f:&mut Formatter<'_>)->std::fmt::Result{match self{Self::UnknownTag(n)=>write!(f,"Unknown tag: {n}")}}}
struct ScriptPublicKey(Vec<u8>);
impl ScriptPublicKey{fn script(&self)->&[u8]{&self.0}}
struct ScriptClass;
CLASS
// Standalone stock opcode-data parser adapter uses the pinned macro's exact
// fixed/variable length interpretation, not the Rust full opcode classes.
fn deserialize_next_opcode<'i,I:Iterator<Item=&'i u8>,T:VerifiableTransaction,Reused:SigHashReusedValues>(it:&mut I)->Option<Result<DynOpcodeImplementation<T,Reused>,TxScriptError>>{
 let code=*it.next()?;
 let size=match code{
  1..=75=>code as usize,
  0x4c..=0x4e=>{
   let width=1usize<<(code-0x4c);let b:Vec<u8>=it.take(width).copied().collect();if b.len()!=width{return Some(Err(TxScriptError::MalformedPush))}
   b.iter().enumerate().map(|(i,x)|(*x as usize)<<(8*i)).sum()
  },_=>0};
 let data:Vec<u8>=it.take(size).copied().collect();if data.len()!=size{return Some(Err(TxScriptError::MalformedPush))}
 Some(Ok(Box::new(Op{code,data})))
}
UNITS
METER
TAGS
ORIGINALS
struct Stack{inner:Vec<Vec<u8>>}
impl Stack{
 fn pop(&mut self)->Result<Vec<u8>,TxScriptError>{self.inner.pop().ok_or(TxScriptError::EmptyStack)}
 fn push_item(&mut self,b:bool)->Result<(),TxScriptError>{self.inner.push(if b{vec![1]}else{vec![]});Ok(())}
}
fn verify_zk(_tag:ZkTag,_stack:&mut Stack,_meter:&mut RuntimeResourceMeter)->Result<(),TxScriptError>{Err(TxScriptError::VerifierUnavailable)}
struct Vm{dstack:Stack,runtime_resource_meter:RuntimeResourceMeter}
impl Vm{fn consume_script_units(&mut self,n:ScriptUnits)->Result<(),TxScriptError>{self.runtime_resource_meter.consume_script_units(n)}}
struct ZkOpcode;
impl ZkOpcode{fn execute(&self,vm:&mut Vm)->Result<(),TxScriptError> OPCODE}
fn hex(s:&str)->Vec<u8>{s.as_bytes().chunks_exact(2).map(|c|u8::from_str_radix(std::str::from_utf8(c).unwrap(),16).unwrap()).collect()}
fn opt(b:Option<ComputeBudget>)->String{b.map(|x|x.0.to_string()).unwrap_or("NONE".into())}
fn run(name:&str,w:&str,s:&str,price:u64){
 let w=hex(w);let s=ScriptPublicKey(hex(s));let p2sh=ScriptClass::is_pay_to_script_hash(s.script());
 let scanner=p2sh_sig_scanner(&w,&s);
 let z=get_zk_script_units_upper_bound::<PopulatedTransaction,SigHashReusedValuesUnsync>(&w,&s).0;
 let estimate=std::panic::catch_unwind(||{
  let n=get_sig_op_count_upper_bound::<PopulatedTransaction,SigHashReusedValuesUnsync>(&w,&s);
  let t=estimate_script_units_upper_bound::<PopulatedTransaction,SigHashReusedValuesUnsync>(&w,&s,price);
  (n,t)
 });
 match estimate{Ok((n,t))=>println!("{name}|{p2sh}|{scanner}|{n}|{z}|{}|{}",t.0,opt(ComputeBudget::checked_covering_script_units(t))),Err(_)=>println!("{name}|{p2sh}|{scanner}|PANIC|{z}|PANIC|NONE")}
}
fn tag(raw:&str){
 let mut s=Stack{inner:vec![hex(raw)]};match parse_tag(&mut s){
  Ok(t)=>println!("tag-{raw}|OK|{}",t.cost().0),
  Err(TxScriptError::ZkIntegrity(e))=>println!("tag-{raw}|{}|NONE",if e=="Tag byte is missing"{"MISSING"}else if e.starts_with("Tag byte length "){"LENGTH"}else{"UNKNOWN"}),
  r=>panic!("{r:?}"),
 }
}
fn active(raw:Option<&str>,limit:u64,name:&str){
 let mut vm=Vm{dstack:Stack{inner:raw.map(|x|vec![hex(x)]).unwrap_or_default()},runtime_resource_meter:RuntimeResourceMeter::new_script_units(ScriptUnits(100000),ScriptUnits(limit))};
 let r=ZkOpcode.execute(&mut vm);
 match r{
  Err(TxScriptError::EmptyStack)=>println!("{name}|EMPTY|0"),
  Err(TxScriptError::ZkIntegrity(e))=>println!("{name}|{}|0",if e=="Tag byte is missing"{"MISSING"}else if e.starts_with("Tag byte length "){"LENGTH"}else{"UNKNOWN"}),
  Err(TxScriptError::ExceededCommittedScriptUnits{used,limit})=>println!("{name}|BUDGET|{used}|{limit}"),
  Err(TxScriptError::VerifierUnavailable)=>println!("{name}|UNAVAILABLE|{}",vm.runtime_resource_meter.used_script_units().0),
  x=>panic!("unexpected opcode result {x:?}")
 }
}
fn main(){std::panic::set_hook(Box::new(|_|{}));CASES}
'''
# Debug for enum only to permit error reporting in test harness, no changes to logic.
tag_impl=tag_impl.replace('#[derive(Copy,Clone)]','#[derive(Copy,Clone,Debug)]',1)
for key,val in {'CODES':'\n'.join(codes),'CLASS':class_impl,'UNITS':unit_impl,'METER':meter_impl,'TAGS':tag_impl,'ORIGINALS':originals,'OPCODE':opcode}.items():
 assert src.count(key)==1,key;src=src.replace(key,val)
d=json.loads((H/'oracle.json').read_text());lines=[];expected=[]
b=lambda x:str(x).lower()
opt=lambda x:'NONE' if x is None else str(x)
for c in d['cases']:
 lines.append('run('+','.join(json.dumps(c[k]) for k in ['name','witness','spk'])+f',{c["sigop_units"]}u64);')
 expected.append(f'{c["name"]}|{b(c["p2sh"])}|{c["p2sh_scan"]}|'+('PANIC' if c['static_panic'] else str(c['sigops']))+f'|{c["zk_units"]}|'+('PANIC' if c['static_panic'] else str(c['total_units']))+'|'+opt(c['covering']))
for c in d['budget_cases']:
 n=c['required'];lines.append(f'println!("budget-{n}|{{}}|{{}}",opt(ComputeBudget::checked_covering_script_units(ScriptUnits({n}u64))),opt(ComputeBudget::try_from(ScriptUnits({n}u64)).ok()));')
 expected.append(f'budget-{n}|{opt(c["covering"])}|{opt(c["rounded"])}')
for c in d['tag_cases']:
 lines.append('tag('+json.dumps(c['raw'])+');');expected.append(f'tag-{c["raw"]}|{c["status"]}|{opt(c["cost"])}')
for raw,n,label,exp in [
(None,30009999,'empty','EMPTY|0'),('',30009999,'missing','MISSING|0'),('2021',30009999,'length','LENGTH|0'),('ff',30009999,'unknown','UNKNOWN|0'),
('20',13999999,'groth_low','BUDGET|14000000|13999999'),('20',14009999,'groth_gate','UNAVAILABLE|14000000'),
('21',24999999,'r0_low','BUDGET|25000000|24999999'),('21',25009999,'r0_gate','UNAVAILABLE|25000000')]:
 lines.append(f'active('+('None' if raw is None else 'Some('+json.dumps(raw)+')')+f',{n}u64,{json.dumps(label)});');expected.append(label+'|'+exp)
src=src.replace('CASES','\n'.join(lines))
out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True);p=out/'reference.rs';p.write_text(src)
subprocess.run([os.environ['RUSTC'],'--edition=2021','-Awarnings',str(p),'-O','-o',str(out/'reference')],check=True)
actual=subprocess.check_output([str(out/'reference')],text=True).splitlines()
if actual!=expected:
 for i,(a,b) in enumerate(zip(actual,expected)):
  if a!=b:print(i,a,b)
 raise RuntimeError('differential mismatch')
receipt=dict(reference_pins=pins,compiled_exact=fn_names+['to_small_int','deserialize_i64','is_pay_to_script_hash','ZkTag TryFrom/cost/max_cost','parse_tag','compute_zk_cost','OpZkPrecompile body (verifier deliberately refused)','ScriptUnits/ComputeBudget/Gram','RuntimeResourceMeter'],standalone_adapter=['standard opcode-data parser using pinned source length semantics and exact opcode constants','dummy generic transaction/reused-values/static script keys','ZK verifier unavailable sentinel (never success)'],outputs=actual)
s=json.dumps(receipt,indent=2,sort_keys=True)+'\n'
if '--check' in sys.argv:assert (H/'rust-receipt.json').read_text()==s
else:(H/'rust-receipt.json').write_text(s)
print('Rust compiled parity',len(actual),'checks; exact original Op16 panic caught, not ported')
