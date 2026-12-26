"""Compile original lane isolation predicates and transaction introspection
opcodes/stack encoding; small typed Tx view adapter; no full Rust node."""
import hashlib,json,sys,os,subprocess
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parents[1];d=json.loads((H/'oracle.json').read_text())
pins=dict(d['source_pins'],**{'consensus/core/src/constants.rs':'e972b0582b2e40566cb0fc1140da7cd7de88d681104a0b6b63d7a5b2e06d3a2e','crypto/txscript/src/data_stack.rs':'1ca3024dc0eb1d7eb431d9e643cf1191d55f88daa0b7846bcf0077a502f5ea58','crypto/txscript/src/lib.rs':'365a6f05b7cfe747f6003774591f02c6dfeec9f91456931d2226edf04012ae41'})
def read(p):
 raw=(R/p).read_bytes();assert hashlib.sha256(raw).hexdigest()==pins[p],p;return raw.decode()
def balanced(s,start):
 i=s.index(start);k=s.index('{',i);dep=1;j=k+1
 while dep:
  dep+=(s[j]=='{')-(s[j]=='}');j+=1
 return s[i:j]
for p in pins:read(p)
iso=read('consensus/src/processes/transaction_validator/tx_validation_in_isolation.rs');ops=read('crypto/txscript/src/opcodes/mod.rs');ds=read('crypto/txscript/src/data_stack.rs')
constants=[]
for p,names in [('consensus/core/src/constants.rs',['TX_VERSION_TOCCATA']),('consensus/core/src/subnets.rs',['SUBNETWORK_ID_SIZE','SUBNETWORK_NAMESPACE_LEN','SUBNETWORK_ZERO_TAIL_LEN']),('crypto/txscript/src/lib.rs',['MAX_SCRIPT_ELEMENT_SIZE'])]:
 source=read(p)
 for n in names:constants.append(next(l for l in source.splitlines() if l.startswith('pub const '+n+':')))
constants.append(next(l for l in iso.splitlines() if l.startswith('const ZEROES_19:')))
source=read('consensus/core/src/subnets.rs')
constants += ['impl NativeSubnetwork{'+next(l.strip() for l in source[source.index('impl Subnetwork for NativeSubnetwork'):].splitlines() if 'const FIRST_BYTE' in l)+'}', 'impl CoinbaseSubnetwork{'+next(l.strip() for l in source[source.index('impl Subnetwork for CoinbaseSubnetwork'):].splitlines() if 'const FIRST_BYTE' in l)+'}']
isofn='\n'.join(balanced(iso,n) for n in ['fn check_gas','fn check_transaction_subnetwork','fn check_transaction_version'])
encoding='\n'.join(balanced(ds,n) for n in ['pub fn serialize_i64','pub fn deserialize_i64','impl OpcodeData<i64> for StackEntry','impl OpcodeData<i32> for StackEntry','impl<const LEN: usize> OpcodeData<SizedEncodeInt<LEN>> for StackEntry','impl<const LEN: usize> From<i64> for SizedEncodeInt<LEN>','impl<const LEN: usize> From<i32> for SizedEncodeInt<LEN>','impl<const LEN: usize> TryFrom<SizedEncodeInt<LEN>> for i32','impl<const LEN: usize> From<SizedEncodeInt<LEN>> for i64'])
stack='impl DStack{fn len(&self)->usize{self.inner.len()} fn add_pushed_bytes(&mut self,n:usize){self.pushed+=n}\n'+'\n'.join(balanced(ds,n) for n in ['pub fn pop_items<const SIZE: usize','pub fn push_item<T: Debug>','pub fn push(&mut self, item: StackEntry)'])+'}'
ophelpers='\n'.join(balanced(ops,n) for n in ['fn push_data<T','fn push_number<T','fn substring(data:','pub(crate) fn i32_to_usize','pub(crate) fn i32s_to_usizes'])
opbodies=[]
for name,num in [('OpTxSubnetId','b6'),('OpTxGas','b7'),('OpTxPayloadSubstr','b8'),('OpTxPayloadLen','c4')]:
 prefix=f'opcode {name}<0x{num}, 1>(self, vm)'
 body=balanced(ops,prefix)[len(prefix):].strip()
 opbodies.append(f'fn {name}<T:VerifiableTransaction,Reused:SigHashReusedValues>(vm:&mut TxScriptEngine<T,Reused>)->OpCodeResult {body}')
src=r'''
#![allow(dead_code,non_snake_case,private_interfaces)]
use std::{fmt::Debug,convert::{TryFrom,TryInto},num::TryFromIntError,mem::size_of,iter,ops::{Deref,DerefMut},marker::PhantomData};
struct NativeSubnetwork;struct CoinbaseSubnetwork;
CONSTANT_LINES
#[derive(Copy,Clone,Debug)]struct SubnetworkId([u8;20]);
impl SubnetworkId{fn as_bytes(&self)->&[u8;20]{&self.0}}
impl From<SubnetworkId> for Vec<u8>{fn from(s:SubnetworkId)->Self{s.0.into()}}
struct Transaction{version:u16,subnetwork_id:SubnetworkId,gas:u64,payload:Vec<u8>}
#[derive(Debug)]enum TxRuleError{TxHasGas(&'static str),SubnetworksDisabled(SubnetworkId),UnknownTxVersion(u16)}
type TxResult<T>=Result<T,TxRuleError>;
ISOLATION
fn shape(name:&str,v:u16,s:[u8;20],g:u64){
 let tx=Transaction{version:v,subnetwork_id:SubnetworkId(s),gas:g,payload:vec![]};
 let x=check_gas(&tx).and_then(|_|check_transaction_subnetwork(&tx)).and_then(|_|check_transaction_version(&tx));
 let s=match x{Ok(())=>"OK",Err(TxRuleError::TxHasGas(msg))=>if msg.contains("newer"){"GAS_BEFORE"}else{"GAS_SYSTEM"},Err(TxRuleError::SubnetworksDisabled(_))=>"SUBNET_DISABLED",Err(TxRuleError::UnknownTxVersion(_))=>"VERSION"};
 println!("shape-{name}|{s}");
}
#[derive(Debug)]enum SerializationError{NumberTooLong(i64,usize)}
#[derive(Debug)]enum TxScriptError{NumberTooBig(String),NotMinimalData(String),InvalidSource(String),InvalidIndex(i32),InvalidStackOperation(usize,usize),ElementTooBig(usize,usize),InvalidRange{start:usize,end:usize},OutOfBoundsSubstring(usize,usize,usize),Serialize(SerializationError)}
impl From<SerializationError> for TxScriptError{fn from(e:SerializationError)->Self{Self::Serialize(e)}}
struct SmallVec<A>(Vec<u8>,PhantomData<A>);
impl<A> SmallVec<A>{fn with_capacity(n:usize)->Self{Self(Vec::with_capacity(n),PhantomData)}}
impl<A> Deref for SmallVec<A>{type Target=Vec<u8>;fn deref(&self)->&Self::Target{&self.0}}
impl<A> DerefMut for SmallVec<A>{fn deref_mut(&mut self)->&mut Self::Target{&mut self.0}}
#[derive(Debug)]struct StackEntry(Vec<u8>);
impl Deref for StackEntry{type Target=[u8];fn deref(&self)->&[u8]{&self.0}}
impl From<SmallVec<[u8;8]>> for StackEntry{fn from(s:SmallVec<[u8;8]>)->Self{Self(s.0)}}
impl From<Vec<u8>> for StackEntry{fn from(v:Vec<u8>)->Self{Self(v)}}
#[derive(Debug)]struct SizedEncodeInt<const LEN:usize>(i64);
trait OpcodeData<T>{fn deserialize(&self)->Result<T,TxScriptError>;fn serialize(from:&T)->Result<Self,SerializationError>where Self:Sized;}
ENCODING
struct DStack{inner:Vec<StackEntry>,pushed:usize}
STACK_IMPL
trait VerifiableTransaction{fn tx(&self)->&Transaction;}
impl VerifiableTransaction for Transaction{fn tx(&self)->&Transaction{self}}
trait SigHashReusedValues{}
struct Dummy;
impl SigHashReusedValues for Dummy{}
enum ScriptSource<'a,T>{TxInput{tx:&'a T},Other}
struct TxScriptEngine<'a,T,Reused>{script_source:ScriptSource<'a,T>,dstack:DStack,_pd:PhantomData<Reused>}
type OpCodeResult=Result<(),TxScriptError>;
OP_HELPERS
OP_BODIES
fn hex(v:&[u8])->String{v.iter().map(|x|format!("{x:02x}")).collect()}
fn run(name:&str,op:u8,gas:u64,subnet:[u8;20],payload:&[u8],indices:Option<(i32,i32)>,standalone:bool){
 let tx=Transaction{version:1,subnetwork_id:SubnetworkId(subnet),gas,payload:payload.to_vec()};
 let mut vm=TxScriptEngine::<Transaction,Dummy>{script_source:if standalone{ScriptSource::Other}else{ScriptSource::TxInput{tx:&tx}},dstack:DStack{inner:vec![],pushed:0},_pd:PhantomData};
 if let Some((a,b))=indices{vm.dstack.inner.push(OpcodeData::<i32>::serialize(&a).unwrap());vm.dstack.inner.push(OpcodeData::<i32>::serialize(&b).unwrap());}
 let r=match op{0xb6=>OpTxSubnetId(&mut vm),0xb7=>OpTxGas(&mut vm),0xb8=>OpTxPayloadSubstr(&mut vm),0xc4=>OpTxPayloadLen(&mut vm),_=>unreachable!()};
 let s=match r{
  Ok(())=>format!("OK|{}|{}",hex(&vm.dstack.inner.last().unwrap().0),vm.dstack.pushed),
  Err(TxScriptError::Serialize(SerializationError::NumberTooLong(..)))=>"NUMBER".into(),
  Err(TxScriptError::InvalidSource(_))=>"SOURCE".into(),
  Err(TxScriptError::InvalidRange{..})=>"RANGE".into(),
  Err(TxScriptError::OutOfBoundsSubstring(..))=>"OUT_OF_BOUNDS".into(),
  Err(TxScriptError::InvalidIndex(_))=>"INDEX".into(),
  x=>panic!("{x:?}")
 };
 println!("{name}|{s}")
}
fn main(){CASES}
'''
for k,v in {'CONSTANT_LINES':'\n'.join(constants),'ISOLATION':isofn,'ENCODING':encoding,'STACK_IMPL':stack,'OP_HELPERS':ophelpers,'OP_BODIES':'\n'.join(opbodies)}.items():
 assert src.count(k)==1;src=src.replace(k,v)
def vec(s):return '['+','.join(str(x) for x in bytes.fromhex(s))+']'
lines=[];expected=[]
for c in d['shape_cases']:
 lines.append(f'shape("{c["name"]}",{c["version"]}u16,{vec(c["subnet"])},{c["gas"]}u64);')
 expected.append(f'shape-{c["name"]}|{c["expected"]}')
# Actual original op bodies, with exact encodings and pushed byte metadata.
lan='01020304'+'00'*16
for c in d['gas_stack_cases']:
 name='gas-'+str(c['gas']);lines.append(f'run("{name}",0xb7,{c["gas"]}u64,{vec(lan)},&[],None,false);')
 expected.append(f'{name}|'+('NUMBER' if c['stack'] is None else f'OK|{c["stack"]}|{len(bytes.fromhex(c["stack"]))}'))
for name,op,indices,standalone,res in [
 ('subnet_user',0xb6,'None',False,'OK|'+lan+'|20'),
 ('subnet_native',0xb6,'None',False,'OK|'+'00'*20+'|20'),
 ('payload_slice',0xb8,'Some((1,3))',False,'OK|2233|2'),
 ('payload_len',0xc4,'None',False,'OK|04|1'),
 ('payload_reversed',0xb8,'Some((3,1))',False,'RANGE'),
 ('payload_oob',0xb8,'Some((1,5))',False,'OUT_OF_BOUNDS'),
 ('payload_neg',0xb8,'Some((-1,2))',False,'INDEX'),
 ('gas_no_source',0xb7,'None',True,'SOURCE'),
 ('subnet_no_source',0xb6,'None',True,'SOURCE'),
 ('payload_no_source',0xb8,'None',True,'SOURCE'),
 ('payload_len_no_source',0xc4,'None',True,'SOURCE')]:
 s='00'*20 if name=='subnet_native' else lan
 lines.append(f'run("{name}",{op},250,{vec(s)},&[0x11,0x22,0x33,0x44],{indices},{str(standalone).lower()});')
 expected.append(name+'|'+res)
src=src.replace('CASES','\n'.join(lines))
out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True);p=out/'reference.rs';p.write_text(src)
subprocess.run([os.environ['RUSTC'],'--edition=2021','-Awarnings',str(p),'-O','-o',str(out/'reference')],check=True)
actual=subprocess.check_output([str(out/'reference')],text=True).splitlines();assert actual==expected,(actual,expected)
receipt={'source_pins':pins,'compiled_exact':['check_gas','check_transaction_subnetwork','check_transaction_version','OpTxSubnetId','OpTxGas','OpTxPayloadSubstr','OpTxPayloadLen','push_data','push_number','original signed-magnitude serialize/deserialize and range conversion','Stack push/pop/meter byte counts','substring and i32_to_usize/array conversion'],'standalone_adapter':'typed original transaction and StackEntry/SmallVec containers; exact methods/op bodies compile; no full Rust transaction engine or cryptographic signing','outputs':actual}
t=json.dumps(receipt,indent=2,sort_keys=True)+'\n'
if '--check' in sys.argv:assert(H/'rust-receipt.json').read_text()==t
else:(H/'rust-receipt.json').write_text(t)
print('original Rust lane isolation/introspection checks',len(actual))
