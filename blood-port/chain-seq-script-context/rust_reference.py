"""Compile exact pinned original opcode, threshold and accessor methods.
Only storage traits/Hash and the transaction VM shell are standalone test
adapters; the original full Rust engine is NOT built or claimed tested.
"""
from pathlib import Path
import hashlib,json,subprocess,os,sys
H=Path(__file__).resolve().parent;R=H.parents[1]
pins={
 'crypto/txscript/src/opcodes/mod.rs':'d69e5a00dbc0a27f07c244bc986eeb22069492b6f8151aa2847447ad4ed00ad4',
 'consensus/src/model/services/seq_commit_accessor.rs':'2dd18ece15612dccc14ac6124c9e73811d9d2b17f5fa2c446081d43170ffe2d9',
 'crypto/txscript/src/seq_commit_accessor.rs':'06da1e6a7f484a361486aa26d8d254cba865f9d0e56745a6a420370706d46051',
 'crypto/txscript/src/lib.rs':'365a6f05b7cfe747f6003774591f02c6dfeec9f91456931d2226edf04012ae41',
 'crypto/txscript/src/runtime_resource_meter.rs':'e20be933cb5f49eabe2de9ccaa1fefbd9d5af3a7cf2c256c3fdbd0eab8875e6c',
 'consensus/core/src/mass/units.rs':'5880e8edea9d193989cad7bb6d1497f05f504b8748713b2aefb78fc327e31098',
 'crypto/txscript/src/data_stack.rs':'1ca3024dc0eb1d7eb431d9e643cf1191d55f88daa0b7846bcf0077a502f5ea58',
 'crypto/txscript/test-data/script_tests.json':'be49304b40f56e83240f73be088626aa8e441a0b319372239bb5fe4911dc99aa',
 'consensus/src/pipeline/virtual_processor/utxo_validation.rs':'dc018541a13ddf7f06eaae96d6f427eff57d3ab63302cfab3fc5bbbcd8bcd2a0'}
def pinned(p):
 s=(R/p).read_bytes();assert hashlib.sha256(s).hexdigest()==pins[p],p;return s.decode()
# Brace-balanced exact method/impl bodies. No interpolation into source
# except exact extraction and fixture literal encoding.
def balanced(s,start):
 i=s.index(start);k=s.index('{',i);dep=1;j=k+1
 while dep:
  dep+=(s[j]=='{')-(s[j]=='}');j+=1
 return s[i:j]
a=pinned('consensus/src/model/services/seq_commit_accessor.rs')
o=pinned('crypto/txscript/src/opcodes/mod.rs')
ds=pinned('crypto/txscript/src/data_stack.rs')
lib=pinned('crypto/txscript/src/lib.rs')
for p in pins:pinned(p)
threshold=balanced(a,'pub fn seq_commit_within_threshold')
chain=balanced(a,'fn is_chain_ancestor_from_pov')
depth=balanced(a,'fn seq_commitment_within_depth')
op=balanced(o,'opcode OpChainblockSeqCommit<0xd4, 1>')[len('opcode OpChainblockSeqCommit<0xd4, 1>(self, vm) '):]
pop=balanced(ds,'pub fn pop_items<const SIZE: usize')
push=balanced(ds,'pub fn push_item<T: Debug>')
hashimpl=balanced(ds,'impl OpcodeData<Hash> for StackEntry')
meter=pinned('crypto/txscript/src/runtime_resource_meter.rs');units=pinned('consensus/core/src/mass/units.rs')
resource=balanced(meter,'pub struct RuntimeResourceMeter')+'\n'+balanced(meter,'impl RuntimeResourceMeter')
script_units='#[derive(Copy,Clone,Debug,PartialEq,Eq)]\n'+units[units.index('pub struct ScriptUnits(pub u64);'):units.index('impl From<ScriptUnits> for u64')]
# exact original execute_opcode conditional selection and meter invocation
gate=balanced(lib,'if self.is_executing() || opcode.is_conditional()'); tail=lib.split(gate,1)[1]; assert tail.startswith(' else {\n            Ok(())\n        }');gate+=tail[:len(' else {\n            Ok(())\n        }')]
src=r'''
use std::{fmt::{Debug,Display,Formatter},collections::HashMap,convert::TryFrom};
#[derive(Copy,Clone,Debug,Eq,PartialEq,Hash)]
struct Hash([u8;32]);
impl Hash{
 fn try_from_slice(x:&[u8])->Result<Self,()>{Ok(Hash(x.try_into().map_err(|_|())?))}
 fn as_bytes(&self)->&[u8;32]{&self.0}
}
impl Display for Hash{fn fmt(&self,f:&mut Formatter<'_>)->std::fmt::Result{for x in self.0{write!(f,"{x:02x}")?;}Ok(())}}
#[derive(Debug)]
enum TxScriptError {InvalidOpcode(String),BlockAlreadyPruned(String),BlockNotSelected(String),BlockIsTooDeep(String),InvalidStackOperation(usize,usize),InvalidLengthOfBlockHash(usize),ExceededCommittedScriptUnits{used:u64,limit:u64},Serialization}
#[derive(Debug)] struct SerializationError;
impl From<SerializationError> for TxScriptError{fn from(_:SerializationError)->Self{Self::Serialization}}
trait OpcodeData<T>{fn deserialize(&self)->Result<T,TxScriptError>;fn serialize(from:&T)->Result<Self,SerializationError> where Self:Sized;}
struct StackEntry(Vec<u8>);
impl std::ops::Deref for StackEntry{type Target=[u8];fn deref(&self)->&[u8]{&self.0}}
impl From<&[u8]> for StackEntry{fn from(s:&[u8])->Self{Self(s.to_vec())}}
struct DStack{inner:Vec<StackEntry>,pushed_bytes:usize}
impl DStack{
 fn len(&self)->usize{self.inner.len()}
 fn add_pushed_bytes(&mut self,n:usize){self.pushed_bytes+=n}
 POP_METHOD
 PUSH_METHOD
}
HASH_IMPL
THRESHOLD
#[derive(Copy,Clone)] struct Header {blue_score:u64,accepted_id_merkle_root:Hash}
struct Headers{headers:HashMap<Hash,Header>}
impl Headers{
 fn get_header(&self,h:Hash)->Result<Header,()>{self.headers.get(&h).copied().ok_or(())}
 fn get_blue_score(&self,h:Hash)->Result<u64,()>{Ok(self.get_header(h)?.blue_score)}
}
trait Optional<T>{fn optional(self)->Result<Option<T>,()>;}
impl<T> Optional<T> for Result<T,()>{fn optional(self)->Result<Option<T>,()>{Ok(self.ok())}}
struct Reach{entries:HashMap<Hash,bool>}
impl Reach{fn try_is_chain_ancestor_of(&self,h:Hash,_p:Hash)->Result<bool,()>{self.entries.get(&h).copied().ok_or(())}}
struct SeqCommitAccessor<'a>{threshold:u64,selected_parent:Hash,reachability_service:&'a Reach,headers_store:&'a Headers}
impl<'a> SeqCommitAccessor<'a>{
 CHAIN_METHOD
 DEPTH_METHOD
}
struct Ctx<'a>{seq_commit_accessor:Option<&'a SeqCommitAccessor<'a>>}
struct Vm<'a>{ctx:Ctx<'a>,dstack:DStack,active:bool,runtime_resource_meter:RuntimeResourceMeter}
SCRIPT_UNITS
RESOURCE_METER
#[derive(Debug)]struct Opcode;
impl Opcode{fn is_conditional(&self)->bool{false} fn execute(&self,vm:&mut Vm<'_>)->Result<(),TxScriptError> OP_METHOD}
impl<'a> Vm<'a>{
fn is_executing(&self)->bool{self.active}
fn pop_pushed_bytes(&mut self)->u64{std::mem::take(&mut self.dstack.pushed_bytes) as u64}
fn branch(&mut self,opcode:Opcode)->Result<(),TxScriptError> {GATE}
}
fn hex(s:&str)->Vec<u8>{s.as_bytes().chunks_exact(2).map(|c|u8::from_str_radix(std::str::from_utf8(c).unwrap(),16).unwrap()).collect()}
fn run(name:&str,raw:&str,expected:&str,actual:&str,high:u64,low:u64,known:bool,selected:bool,access:bool,inactive:bool,empty:bool){
 let query=hex(raw);
 let parent=Hash([0x7e;32]);let mut headers=Headers{headers:HashMap::from([(parent,Header{blue_score:high,accepted_id_merkle_root:Hash([0;32])})])};
 let mut reach=Reach{entries:HashMap::new()};
 if known{let h=Hash::try_from_slice(&query).unwrap();reach.entries.insert(h,selected);headers.headers.insert(h,Header{blue_score:low,accepted_id_merkle_root:Hash::try_from_slice(&hex(actual)).unwrap()});}
 let a=SeqCommitAccessor{threshold:200,selected_parent:parent,reachability_service:&reach,headers_store:&headers};
 let mut vm=Vm{ctx:Ctx{seq_commit_accessor:access.then_some(&a)},dstack:DStack{inner:if empty||inactive{vec![]}else{vec![StackEntry(query)]},pushed_bytes:0},active:!inactive,runtime_resource_meter:RuntimeResourceMeter::new_script_units(ScriptUnits(100000),ScriptUnits(9999))};
 let status=match vm.branch(Opcode){
   Ok(()) if inactive=> "SKIP",
   Ok(())=>{assert_eq!(vm.dstack.len(),1);if vm.dstack.inner[0].0==hex(expected){"OK"}else{"FALSE"}},
   Err(TxScriptError::InvalidOpcode(_))=>"UNAVAILABLE",
   Err(TxScriptError::BlockAlreadyPruned(_))=>"MISSING",
   Err(TxScriptError::BlockNotSelected(_))=>"NOT_SELECTED",
   Err(TxScriptError::BlockIsTooDeep(_))=>"TOO_DEEP",
   Err(TxScriptError::InvalidLengthOfBlockHash(_))=>"LENGTH",
   Err(TxScriptError::InvalidStackOperation(1,0))=>"STACK",
   x=>panic!("{x:?}"),
 };
 println!("{name}|{status}|{}",vm.runtime_resource_meter.used_script_units().0);
}
fn main(){CASES}
'''
for k,v in {'POP_METHOD':pop,'PUSH_METHOD':push,'HASH_IMPL':hashimpl,'THRESHOLD':threshold,'CHAIN_METHOD':chain,'DEPTH_METHOD':depth,'OP_METHOD':op,'GATE':gate,'SCRIPT_UNITS':script_units,'RESOURCE_METER':resource}.items():
 assert src.count(k)==1;src=src.replace(k,v)
d=json.loads((H/'source-receipt.json').read_text())
# Original public root declarations are independently fetched from pinned
# original gzip fixture, never derived from expected comparison result.
import gzip
path=R/'testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz'
assert hashlib.sha256(path.read_bytes()).hexdigest()==d['archive_sha256']
with gzip.open(path,'rt') as f:next(f);headers=[json.loads(next(f))['header'] for _ in range(1200)]
cases=[];expected_lines=[]
def b(x):return str(bool(x)).lower()
for z in d['cases']:
 j=z['block'];known=j is not None and j<z['child']
 root=headers[j]['acceptedIdMerkleRoot'] if known else '00'*32
 args=[json.dumps(x) for x in (z['name'],z['raw'],z['expected_root'],root)]+[str(z['high']),str(z['low'] or 0),b(known),b(z['selected']),b(z['access']),b(z['inactive']),b(z['empty'])]
 cases.append('run('+','.join(args)+');')
 expected_lines.append(f'{z["name"]}|{z["expected"]}|{32 if z["expected"] in ("OK","FALSE") else 0}')
for i,z in enumerate(d['thresholds']):
 cases.append('println!("threshold'+str(i)+'|{}",seq_commit_within_threshold('+','.join(str(z[k])+'u64' for k in ['high','low','threshold'])+'));')
 expected_lines.append(f'threshold{i}|{b(z["expected"])}')
# Original upstream mock script vector, exact input/expected strings.
vectors=json.loads((R/'crypto/txscript/test-data/script_tests.json').read_text())
v=next(v for v in vectors if len(v)==5 and v[4]=='OpChainblockSeqCommit puts the block sequence commitment on the stack')
expected,query=(x.strip("'").encode().hex() for x in v[0].split())
assert len(bytes.fromhex(expected))==len(bytes.fromhex(query))==32 and v[1]=='0xd4 EQUAL' and v[3]=='OK'
cases.append('run("original_mock_vector",'+json.dumps(query)+','+json.dumps(expected)+','+json.dumps(expected)+',10,9,true,true,true,false,false);')
expected_lines.append('original_mock_vector|OK|32')
cases.append('''let mut meter=RuntimeResourceMeter::new_script_units(ScriptUnits(100000),ScriptUnits(9999));meter.consume_script_units(ScriptUnits(9900)).unwrap();for _ in 0..3{meter.charge_newly_pushed_bytes(32).unwrap();}assert!(matches!(meter.charge_newly_pushed_bytes(32),Err(TxScriptError::ExceededCommittedScriptUnits{used:10028,limit:9999})));println!("budget0|10028|9999");
let mut meter=RuntimeResourceMeter::new_script_units(ScriptUnits(100000),ScriptUnits(19999));meter.consume_script_units(ScriptUnits(9900)).unwrap();for _ in 0..4{meter.charge_newly_pushed_bytes(32).unwrap();}assert_eq!(meter.used_script_units().0,10028);println!("budget1|10028|19999");''')
expected_lines.extend(['budget0|10028|9999','budget1|10028|19999'])
src=src.replace('CASES','\n'.join(cases))
out=Path(sys.argv[1]).resolve();out.mkdir(parents=True,exist_ok=True);p=out/'reference.rs';p.write_text(src)
subprocess.run([os.environ['RUSTC'],'--edition=2021','-Awarnings',str(p),'-O','-o',str(out/'reference')],check=True)
actual=subprocess.check_output([str(out/'reference')],text=True).splitlines()
assert actual==expected_lines,(actual,expected_lines)
receipt=dict(original_pins=pins,compiled_exact=['OpChainblockSeqCommit','seq_commit_within_threshold','is_chain_ancestor_from_pov','seq_commitment_within_depth','StackEntry Hash serialize/deserialize','Stack pop_items/push_item','execute_opcode conditional execution/meter branch','RuntimeResourceMeter full implementation and ScriptUnits arithmetic'],adapter=['fixed32 hash, read-only header and reachability store stand-ins','selected exact source-derived data','standalone opcode VM stack with exact original resource meter, not full Rust transaction engine'],outputs=actual)
s=json.dumps(receipt,indent=2,sort_keys=True)+'\n'
if '--check' in sys.argv:assert (H/'rust-receipt.json').read_text()==s
else:(H/'rust-receipt.json').write_text(s)
print('Rust exact source opcode/method differential:',len(actual),'checks')
