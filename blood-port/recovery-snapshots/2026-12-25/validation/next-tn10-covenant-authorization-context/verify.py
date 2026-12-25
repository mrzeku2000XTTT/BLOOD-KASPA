#!/usr/bin/env python3
"""Exact Rust v0 covenant group and 9 contextual opcodes; fixed original signed context."""
import argparse,gzip,hashlib,json,os,re,runpy,shutil,subprocess,tempfile
from pathlib import Path
pa=argparse.ArgumentParser();pa.add_argument('--upstream',type=Path,required=True);pa.add_argument('--native',action='store_true');a=pa.parse_args()
D=Path(__file__).resolve().parent;B=D.parent;sha=lambda b:hashlib.sha256(b).hexdigest();hx=bytes.fromhex;arr=lambda b:'['+','.join(map(str,b))+']';le=lambda n,w=8:n.to_bytes(w,'little');Z=bytes(32)
def check(p,w):b=p.read_bytes();assert sha(b)==w,(p,sha(b));return b
commit='2607c4629fe3eddad4e957247c6955358fc96e04'
pins={
 'crypto/txscript/src/covenants.rs':'152ff055a603aa50cc24fdf8a8ae281b944892e1c0a55631425652cd54c08ec0',
 'crypto/txscript/src/opcodes/mod.rs':'d69e5a00dbc0a27f07c244bc986eeb22069492b6f8151aa2847447ad4ed00ad4',
 'crypto/txscript/src/data_stack.rs':'1ca3024dc0eb1d7eb431d9e643cf1191d55f88daa0b7846bcf0077a502f5ea58',
 'crypto/txscript/src/runtime_resource_meter.rs':'e20be933cb5f49eabe2de9ccaa1fefbd9d5af3a7cf2c256c3fdbd0eab8875e6c',
 'consensus/src/processes/transaction_validator/tx_validation_in_isolation.rs':'820cc3ae6e3f7343154b21c455f21f22fecc3e0ab3324ab00e05abc741b8c847',
 'consensus/src/processes/transaction_validator/tx_validation_in_utxo_context.rs':'8e6f22b0f0280df9c3baad39654e3ce15c0b25cc5a97b720add1bbdc721e6786'}
S={}
for f,h in pins.items():
 b=subprocess.check_output(['git','-C',str(a.upstream),'show',commit+':'+f]);assert b==check(a.upstream/f,h);S[f]=b.decode()
c=S['crypto/txscript/src/covenants.rs'];op=S['crypto/txscript/src/opcodes/mod.rs'];ds=S['crypto/txscript/src/data_stack.rs'];iso=S['consensus/src/processes/transaction_validator/tx_validation_in_isolation.rs'];meter=S['crypto/txscript/src/runtime_resource_meter.rs']
assert 'Ok(CovenantsContext::from_tx(tx)?)' in S['consensus/src/processes/transaction_validator/tx_validation_in_utxo_context.rs']
def br(s,i):
 k=s.index('{',i)+1;d=1
 while d:d+=(s[k]=='{')-(s[k]=='}');k+=1
 return k
def meth(s,n):
 m=re.search(r'fn '+n+r'(?:<[^\n]*?>)?\(',s);assert m,n
 return s[m.start():br(s,m.start())]
source_unit=meth(c,'test_no_covenant_outputs')
assert 'Transaction::new(0,' in source_unit and 'covenant_id: Some(42u64.into())' in source_unit and 'input_indices: vec![0], output_indices: vec![]' in source_unit
codes=[0xcb,0xcc,0xcf,0xd0,0xd1,0xd2,0xd3,0xd5,0xd6]
names=['OpAuthOutputCount','OpAuthOutputIdx','OpInputCovenantId','OpCovInputCount','OpCovInputIdx','OpCovOutputCount','OpCovOutputIdx','OpOutputCovenantId','OpOutputAuthorizingInput']
bodies={}
for code,n in zip(codes,names):
 p=op.index(f'opcode {n}<0x{code:02x}, 1>(self, vm)')
 bodies[code]=op[op.index('{',p):br(op,p)]
ctx=c[c.index('/// Context for an input'):c.index('    #[test]') if False else c.index('#[cfg(test)]\nmod tests')]
# Only the original structs and actual methods; no unrelated LazyLock.
ctx=ctx.replace('pub static EMPTY_COV_CONTEXT: LazyLock<CovenantsContext> = LazyLock::new(CovenantsContext::default);','')
rust='''#![allow(dead_code,unused_variables,private_interfaces,private_bounds)]
use std::{collections::HashMap,io::{self,BufRead},iter,mem::size_of,marker::PhantomData};
#[derive(Clone,Copy,Debug,Eq,PartialEq,Hash)]struct Hash([u8;32]);impl Hash{fn as_bytes(&self)->[u8;32]{self.0}}
const ZERO_HASH:Hash=Hash([0;32]);
#[derive(Clone,Copy,Debug)]struct CovenantBinding{covenant_id:Hash,authorizing_input:u16}
struct Entry{covenant_id:Option<Hash>}
struct Compute{sig:Option<u8>,budget:Option<u16>}impl Compute{fn sig_op_count(&self)->Option<u8>{self.sig}fn compute_budget(&self)->Option<u16>{self.budget}}
struct Input{previous_outpoint:usize,compute_commit:Compute}
struct Output{covenant:Option<CovenantBinding>}
struct Transaction{version:u16,inputs:Vec<Input>,outputs:Vec<Output>,entries:Vec<Entry>}
trait VerifiableTransaction{fn inputs(&self)->&[Input];fn outputs(&self)->&[Output];fn utxo(&self,i:usize)->Option<&Entry>;fn populated_inputs(&self)->impl Iterator<Item=(&Input,&Entry)>;}
impl VerifiableTransaction for Transaction{fn inputs(&self)->&[Input]{&self.inputs}fn outputs(&self)->&[Output]{&self.outputs}fn utxo(&self,i:usize)->Option<&Entry>{self.entries.get(i)}fn populated_inputs(&self)->impl Iterator<Item=(&Input,&Entry)>{self.inputs.iter().zip(self.entries.iter())}}
mod hashing{pub mod covenant_id{use super::super::{Hash,Output};pub fn covenant_id<'a>(_op:usize,_io:impl Iterator<Item=(u32,&'a Output)>)->Hash{panic!("genesis branch is forbidden by actual v0 isolation")}}}
#[derive(Debug)]enum CovenantsError{InvalidAuthCovOutIndex(usize,usize,usize),InvalidCovInIndex(Hash,usize),InvalidCovOutIndex(Hash,usize),AuthInputOutOfBounds(usize,u16),WrongGenesisCovenantId(usize,Hash)}
#[derive(Debug)]enum TxRuleError{SigopCountInV1(usize,u8),ComputeBudgetInV0(usize,u16),CovenantBindingInV0(usize)}
type TxResult<T>=Result<T,TxRuleError>;
#[derive(Debug)]enum TxScriptError{InvalidIndex(i32),NumberTooBig(String),NotMinimalData(String),InvalidLengthOfBlockHash(usize),InvalidStackOperation(usize,usize),InvalidInputIndex(i32,usize),InvalidOutputIndex(i32,usize),InvalidSource(String),Covenant(CovenantsError)}
impl From<CovenantsError> for TxScriptError{fn from(x:CovenantsError)->Self{Self::Covenant(x)}}
impl TxScriptError{fn name(&self)->&str{match self{Self::InvalidIndex(_)=>"Negative",Self::NumberTooBig(_)|Self::NotMinimalData(_)=>"Number",Self::InvalidLengthOfBlockHash(_)=>"HashLength",Self::InvalidStackOperation(..)=>"Stack",Self::InvalidInputIndex(..)=>"Input",Self::InvalidOutputIndex(..)=>"Output",Self::InvalidSource(_)=>"Source",Self::Covenant(CovenantsError::InvalidAuthCovOutIndex(..))=>"AuthIndex",Self::Covenant(CovenantsError::InvalidCovInIndex(..))=>"CovInputIndex",Self::Covenant(CovenantsError::InvalidCovOutIndex(..))=>"CovOutputIndex",_=>"Other"}}}
#[derive(Debug)]enum SerializationError{NumberTooLong(i64,usize)}
struct SmallVec<T>(Vec<u8>,PhantomData<T>);impl<T> SmallVec<T>{fn with_capacity(n:usize)->Self{Self(Vec::with_capacity(n),PhantomData)}}
impl<T> std::ops::Deref for SmallVec<T>{type Target=Vec<u8>;fn deref(&self)->&Self::Target{&self.0}}impl<T> std::ops::DerefMut for SmallVec<T>{fn deref_mut(&mut self)->&mut Vec<u8>{&mut self.0}}
impl<T> From<SmallVec<T>> for Vec<u8>{fn from(x:SmallVec<T>)->Self{x.0}}
type StackEntry=Vec<u8>;
'''+meth(ds,'deserialize_i64')+meth(ds,'serialize_i64')+'''
trait Decode: std::fmt::Debug+Sized{fn decode(b:&[u8])->Result<Self,TxScriptError>;}
impl Decode for i32{fn decode(b:&[u8])->Result<Self,TxScriptError>{if b.len()>8{return Err(TxScriptError::NumberTooBig("width".into()))};deserialize_i64(b)?.try_into().map_err(|e:std::num::TryFromIntError|TxScriptError::NumberTooBig(e.to_string()))}}
impl Decode for Hash{fn decode(b:&[u8])->Result<Self,TxScriptError>{b.try_into().map(Hash).map_err(|_|TxScriptError::InvalidLengthOfBlockHash(b.len()))}}
struct Stack{inner:Vec<Vec<u8>>,pushed:u64}impl Stack{fn pop_items<const N:usize,T:Decode>(&mut self)->Result<[T;N],TxScriptError>{if self.inner.len()<N{return Err(TxScriptError::InvalidStackOperation(N,self.inner.len()))}Ok(self.inner.split_off(self.inner.len()-N).iter().map(|x|T::decode(x)).collect::<Result<Vec<T>,_>>()?.try_into().expect("exact length"))}fn push(&mut self,b:Vec<u8>)->Result<(),TxScriptError>{self.pushed+=b.len()as u64;self.inner.push(b);Ok(())}}
enum ScriptSource<'a>{TxInput{tx:&'a Transaction},Other}
struct Vm<'a>{script_source:ScriptSource<'a>,dstack:Stack,covenants_ctx:CovenantsContext}
fn push_number(n:i64,vm:&mut Vm)->Result<(),TxScriptError>{vm.dstack.push(serialize_i64(n,None).unwrap())}
fn push_data(b:Vec<u8>,vm:&mut Vm)->Result<(),TxScriptError>{vm.dstack.push(b)}
'''+ctx+meth(iso,'check_tx_version_specific_fields')+meth(op,'i32_to_usize')+meth(op,'i32s_to_usizes')+'''
fn execute(code:u8,vm:&mut Vm)->Result<(),TxScriptError>{match code{'''+''.join(f'{n}=>{b},'for n,b in bodies.items())+'''_=>panic!()}}
fn hex(b:&[u8])->String{if b.is_empty(){return "-".into()}b.iter().map(|x|format!("{x:02x}")).collect()}
fn unhex(s:&str)->Vec<u8>{if s=="-"{return vec![]}s.as_bytes().chunks(2).map(|x|u8::from_str_radix(std::str::from_utf8(x).unwrap(),16).unwrap()).collect()}
fn id(n:u64)->Hash{let mut z=[0;32];z[..8].copy_from_slice(&n.to_le_bytes());Hash(z)}
fn tx(groups:&str,outputs:usize,kind:u8)->Transaction{let e:Vec<_>=groups.split(',').map(|x|Entry{covenant_id:if x=="n"{None}else{Some(id(x.parse().unwrap()))}}).collect();Transaction{version:if kind==2{1}else{0},inputs:(0..e.len()).map(|i|Input{previous_outpoint:i,compute_commit:Compute{sig:if kind==1{None}else{Some(0)},budget:if kind==1{Some(0)}else{None}}}).collect(),outputs:(0..outputs).map(|i|Output{covenant:if kind==3&&i==0{Some(CovenantBinding{covenant_id:id(42),authorizing_input:0})}else{None}}).collect(),entries:e}}
fn main(){for l in io::stdin().lock().lines(){let l=l.unwrap();let p:Vec<_>=l.split_whitespace().collect();let t=tx(p[1],p[2].parse().unwrap(),p[3].parse().unwrap());
 match check_tx_version_specific_fields(&t){Err(TxRuleError::ComputeBudgetInV0(..))=>{println!("BudgetTag");continue},Err(TxRuleError::CovenantBindingInV0(..))=>{println!("Binding");continue},Err(TxRuleError::SigopCountInV1(..))=>{println!("SigopsTag");continue},Ok(())=>{}}
 let c=CovenantsContext::from_tx(&t).unwrap();
 if p[0]=="G"{let mut pairs:Vec<_>=c.shared_ctxs.iter().map(|(k,v)|(hex(&k.0),v.input_indices.iter().map(|x|x.to_string()).collect::<Vec<_>>().join(","))).collect();pairs.sort();println!("G {} {}",c.input_ctxs.len(),pairs.iter().map(|(k,v)|format!("{k}:{v}")).collect::<Vec<_>>().join(";"));continue}
 let input=p[5]=="1";let mut vm=Vm{script_source:if input{ScriptSource::TxInput{tx:&t}}else{ScriptSource::Other},dstack:Stack{inner:p[6..].iter().map(|x|unhex(x)).collect(),pushed:0},covenants_ctx:c};
 match execute(p[4].parse().unwrap(),&mut vm){Ok(())=>println!("OK {} {}",hex(vm.dstack.inner.last().unwrap()),vm.dstack.pushed),Err(e)=>println!("{}",e.name())}
}}
'''
# Actual original published v0 fixture, and separate multi-input/numeric cases.
def gid(n):return le(n)+bytes(24)
def num(n):
 if n==0:return b''
 x=abs(n).to_bytes((abs(n).bit_length()+7)//8,'little')
 if x[-1]&128:return x+bytes([128 if n<0 else 0])
 return x[:-1]+bytes([x[-1]|(128 if n<0 else 0)])
def idx(b):
 if len(b)>8:raise ValueError('Number')
 n=int.from_bytes(b,'little');sgn=bool(b and b[-1]&128);n=n&~(128<<(8*(len(b)-1)))if b else n;n=-n if sgn else n
 if not -2**31<=n<2**31:raise ValueError('Number')
 return n
def nonnegative(n):
 if n<0:raise ValueError('Negative')
 return n
def hasharg(b):
 if len(b)!=32:raise ValueError('HashLength')
 return b
def oracle(ids,nout,code,src,stack):
 if not src:return 'Source'
 try:
  if code in (0xd1,0xd3):
   if not stack:raise ValueError('Stack')
   k=nonnegative(idx(stack[-1]))
   if len(stack)<2:raise ValueError('Stack')
   id=hasharg(stack[-2]);group=[i for i,x in enumerate(ids) if x==id]
   if code==0xd3:raise ValueError('CovOutputIndex')
   if k>=len(group):raise ValueError('CovInputIndex')
   out=num(group[k])
  elif code==0xcc:
   if len(stack)<2:raise ValueError('Stack')
   a,b=map(idx,stack[-2:]);a=nonnegative(a);b=nonnegative(b)
   if a>=len(ids):raise ValueError('Input')
   raise ValueError('AuthIndex')
  else:
   if not stack:raise ValueError('Stack')
   b=stack[-1]
   if code in (0xcb,0xcf,0xd5,0xd6):
    n=nonnegative(idx(b));inp=code in (0xcb,0xcf)
    if n>=(len(ids)if inp else nout):raise ValueError('Input'if inp else 'Output')
    out=b''if code==0xcb else (ids[n]or Z)if code==0xcf else Z if code==0xd5 else num(-1)
   else:
    h=hasharg(b);out=num(sum(x==h for x in ids))if code==0xd0 else b''
  return f'OK {out.hex()or"-"} {len(out)}'
 except ValueError as e:return str(e)
req=[];expected=[];tests=[]
ids0=[42];ids1=[42,None,42,0,7]
groups=lambda ids:','.join('n'if x is None else str(x)for x in ids)
for ids,kind in [(ids0,0),(ids1,0),(ids0,1),(ids0,2),(ids0,3)]:
 req.append(f'G {groups(ids)} 2 {kind}')
 if kind:expected.append({1:'BudgetTag',2:'SigopsTag',3:'Binding'}[kind])
 else:
  d={}
  for i,v in enumerate(ids):
   if v is not None:d.setdefault(gid(v).hex(),[]).append(i)
  expected.append('G 0 '+';'.join(f'{k}:'+','.join(map(str,d[k]))for k in sorted(d)))
def case(vals,code,src,stack):
 ids=[None if v is None else gid(v)for v in vals];q=oracle(ids,2,code,src,stack)
 req.append(f'O {groups(vals)} 2 0 {code} {int(src)}'+(' '+' '.join(x.hex()or'-'for x in stack)if stack else ''));expected.append(q)
 tests.append((vals,code,src,stack,q))
for vals in (ids0,ids1):
 for code in codes:
  case(vals,code,False,[]);case(vals,code,True,[])
 for code in (0xcb,0xcf,0xd5,0xd6):
  for b in [num(x)for x in (0,1,2,3,4,5,-1,2**31-1,2**31,-2**31-1)]+[b'\1'+bytes(7),bytes(9)]:case(vals,code,True,[b])
 for code in [0xd0,0xd2]:
  for h in [gid(x)for x in (0,7,42,99)]+[b'\1']:case(vals,code,True,[h])
 for code in [0xd1,0xd3]:
  for h in [gid(x)for x in (0,7,42,99)]:
   for k in [num(n)for n in (0,1,2,-1)]:case(vals,code,True,[h,k])
  case(vals,code,True,[num(-1)]);case(vals,code,True,[bytes(9)]);case(vals,code,True,[b'\0']);case(vals,code,True,[b'\1',b'\1'])
 for st in [[num(0),num(0)],[num(1),num(0)],[num(-1),bytes(9)],[num(0),num(-1)],[num(99),num(0)]]:case(vals,0xcc,True,st)
# Exact original archival signed noncovenant input, not a covenant-bearing
# signature proof. Independently derive and check its public signature.
arc=a.upstream/'testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz';check(arc,'b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970')
with gzip.open(arc,'rt')as f:cfg=json.loads(next(f));blocks=[json.loads(next(f))for _ in range(603)]
assert cfg['skip_proof_of_work'] and cfg['blockrate']['finality_depth']==200
block=blocks[-1];t=block['transactions'][1];i=t['inputs'][0];target=hx(i['previousOutpoint']['transactionId']);index=i['previousOutpoint']['index'];assert t['version']==0 and len(t['inputs'])==1 and i['sigOpCount']==1
f=check(B/'archive-pruning-wire-utxo-state/utxo-fixture.blood.source','0de1b92c9638255c8d14f6991268b85b09b3af6c15bef65284a7ecac83c18df0').decode()
frame=hx(re.search(r'fn data_frame\(\).*?unhex\(b"([a-f0-9]+)"\)',f)[1])
def var(b,p):
 v=0
 for j in range(10):
  c=b[p];p+=1;v|=(c&127)<<(7*j)
  if c<128:return v,p
 raise ValueError
def fields(b):
 p=0
 while p<len(b):
  k,p=var(b,p)
  if k%8==2:n,p=var(b,p);assert p+n<=len(b);yield k//8,b[p:p+n];p+=n
  elif k%8==0:n,p=var(b,p);yield k//8,n
  else:raise ValueError
entries=[]
for _,raw in fields(dict(fields(frame))[25]):
 r=dict(fields(raw));o=dict(fields(r[1]))
 if dict(fields(o[1]))[1]==target and o.get(2,0)==index:entries.append(dict(fields(r[2])))
assert len(entries)==1;e=entries[0];s=dict(fields(e[2]));spk=s[1];sv=s.get(2,0);val=e.get(1,0);daa=e.get(3,0);assert val==21484374 and daa==597 and 5 not in e and not e.get(4,0)
dh=lambda b:hashlib.blake2b(b,key=b'TransactionSigningHash',digest_size=32).digest();v=lambda b:le(len(b))+b;outpre=b''.join(le(o['value'])+hx(o['scriptPublicKey'])[:2]+v(hx(o['scriptPublicKey'])[2:])for o in t['outputs']);op0=target+le(index,4);seq=le(i['sequence']);witness=hx(i['signatureScript'])
pre=le(0,2)+dh(op0)+dh(seq)+dh(bytes([1]))+op0+le(sv,2)+v(spk)+le(val)+seq+b'\1'+dh(outpre)+le(0)+bytes(20)+le(0)+bytes(32)+b'\1';digest=dh(pre)
check(B/'signature-verification/generate_vectors.py','4883c5231e5766d7fdb6493cd918e704ad48a5ead76179144345586d3cc1a40d');oracle_sig=runpy.run_path(str(B/'signature-verification/generate_vectors.py'),run_name='public_reference');assert oracle_sig['verify']('schnorr',spk[1:-1],digest,witness[1:-1])=='Valid'
assert digest.hex()=='a8e903373dba5d453b2b213bffa66a95d84241117bde2f51aa67150c3e6bb432'
# Blood fixtures; v0 reference unit original amount + outputs, synthetic
# multi-input contexts in reversed source view positions.
def inp(id,index,script=b'',seq=0,commit='.Sigops(0)'):
 return f'kaspa.validation.Input{{transaction_id:{arr(id)},index:{index},signature_script:{arr(script)},sequence:{seq},commit:{commit}}}'
def out(amount,script=b'',ver=0,cov='.None'):
 return f'kaspa.validation.Output{{value:{amount},script_version:{ver},script:{arr(script)},covenant:{cov}}}'
def entry(id,index,amount,cov=None,script=b'',version=0,score=0):
 cv='.None'if cov is None else '.Some('+arr(cov)+')'
 return f'kaspa.context_validation.UtxoEntry{{transaction_id:{arr(id)},index:{index},unspent:true,amount:{amount},script_version:{version},script:{arr(script)},block_daa_score:{score},is_coinbase:false,covenant_id:{cv}}}'
def tx(ins,outs,ver=0,storage=0):return f'kaspa.validation.Tx{{version:{ver},inputs:[{",".join(ins)}],outputs:[{",".join(outs)}],lock_time:0,subnet:[0u8;20],gas:0,payload:[],storage_mass:{storage}}}'
lines=['namespace kaspa.tn10_covenant_authorization']
for name,ids in [('unit',ids0),('multi',ids1)]:
 ins=[inp(gid(i+1),0)for i in range(len(ids))];view=[entry(gid(i+1),0,1000,None if x is None else gid(x))for i,x in enumerate(ids)]
 lines += [f'priv fn {name}_tx()->kaspa.validation.Tx{{{tx(ins,[out(100),out(200)])}}}',f'priv fn {name}_view()->Vec<kaspa.context_validation.UtxoEntry>{{[{",".join(reversed(view))}]}}']
lines += ['test "actual public Rust v0 fixture keeps covenant input group with no bound outputs"{let .Ok(c)=build_content(unit_tx(),unit_view()) else{assert false;return};assert input_count(c)==1&&group_count(c)==1&&group_inputs(c,'+arr(gid(42))+')==[0]&&!current_authority(c)}',
 'test "multi-input groups preserve actual transaction order, Some zero distinct from absent"{let .Ok(c)=build_content(multi_tx(),multi_view()) else{assert false;return};assert input_count(c)==5&&group_count(c)==3&&group_inputs(c,'+arr(gid(42))+')==[0,2]&&group_inputs(c,'+arr(Z)+')==[3]&&group_inputs(c,'+arr(gid(7))+')==[4]&&!current_authority(c)}',
 'test "v0 output covenant and wrong tagged budget fail, missing and ambiguous exact old outpoint"{let t=unit_tx();t.outputs[0].covenant=.Some(kaspa.validation.Covenant{authorizing_input:0,id:'+arr(gid(42))+'});assert build_content(t,unit_view()) is .Err(.Isolation(.CovenantBindingInV0(0)));t.outputs[0].covenant=.None;t.inputs[0].commit=.Budget(0);assert build_content(t,unit_view()) is .Err(.Isolation(.ComputeBudgetInV0(0,0)));assert build_content(unit_tx(),[]) is .Err(.Missing(0));let v=unit_view();v[0].unspent=false;assert build_content(unit_tx(),v) is .Err(.Missing(0));v[0].unspent=true;assert build_content(unit_tx(),[v[0].clone(),v[0].clone()]) is .Err(.Ambiguous(0))}']
def result(q,stack):
 if q.startswith('OK '):
  _,v,n=q.split();o=[]if v=='-'else list(hx(v));n=int(n);return f'let .Ok(s)=step(c,.Some(0),CODE,STACK,0) else{{assert false;return}};assert s.stack==[{arr(o)}]&&s.charged=={n}&&s.units=={n}&&s.allowed==9999&&!s.live_admission'
 if q=='Input':return 'assert step(c,SRC,CODE,STACK,0) is .Err(.Input(_))'
 if q=='Output':return 'assert step(c,SRC,CODE,STACK,0) is .Err(.Output(_))'
 if q=='AuthIndex':return 'assert step(c,SRC,CODE,STACK,0) is .Err(.AuthIndex(_,_))'
 return f'assert step(c,SRC,CODE,STACK,0) is .Err(.{q})'
for start in range(0,len(tests),10):
 group=tests[start:start+10]
 # The same typed source is used per individual test scenario to keep
 # contexts explicit even where a chunk crosses the fixture boundary.
 lines+=[f'test "compiled upstream v0 covenant opcode cases {start}"{{']
 for j,(ids,code,src,stack,q)in enumerate(group):
  name='unit'if ids==ids0 else 'multi';ss='['+','.join(arr(x)for x in stack)+']'
  lines+=[f'let .Ok(c)=build_content({name}_tx(),{name}_view()) else{{assert false;return}}',result(q,stack).replace('SRC','.Some(0)'if src else '.None').replace('STACK',ss).replace('CODE',str(code))]
 lines+=['}']
lines+=['test "meter exact one byte and 32-byte pushes, no aggregate input budget"{let .Ok(c)=build_content(unit_tx(),unit_view()) else{assert false;return};assert step(c,.Some(0),0xcf,[[]],9968) is .Err(.Budget);let .Ok(r)=step(c,.Some(0),0xcf,[[]],9967) else{assert false;return};assert r.units==9999&&r.charged==32&&!r.live_admission;assert step(c,.Some(0),0xd6,[[]],9999) is .Err(.Budget);let .Ok(q)=step(c,.Some(0),0xcb,[[]],9999) else{assert false;return};assert q.units==9999&&q.charged==0}']
atx=tx([inp(target,index,witness,i['sequence'],'.Sigops(1)')],[out(o['value'],hx(o['scriptPublicKey'])[2:],int.from_bytes(hx(o['scriptPublicKey'])[:2],'little'))for o in t['outputs']],storage=t['storageMass'])
lines += ['test "actual original archived already signed v0 previous-output context has no covenant, hypothetical query only"{let .Ok(c)=build_content('+atx+',['+entry(target,index,val,None,spk,sv,daa)+']) else{assert false;return};assert group_count(c)==0&&group_inputs(c,[0u8;32])==[]&&!current_authority(c);let .Ok(r)=step(c,.Some(0),0xcf,[[]],0) else{assert false;return};assert r.stack==[Vec.filled(32,0u8)]&&r.charged==32&&r.allowed==109999&&!r.live_admission}']
cur=json.loads(check(B/'cli-replay/public-tn10-same-block/vectors.json','4aeef040618301b3c9c16afab79e003a67cd3f7403d900cb94beed3f09bf2f49'))[0]
lines+=['test "genuine current TN10 body has no authenticated input covenant state"{let .Ok(d)=wait_current('+arr(hx(cur['header_hex']))+','+arr(hx(cur['hash']))+',['+','.join(arr(hx(x))for x in cur['tx_preimages'])+'],1,0) else{assert false;return};assert d.source_body_checked&&!d.spent_output_authenticated&&!d.selected_context_authenticated&&!d.opcode_execution_allowed&&!d.live_admission}']
# Exact previous source dependencies, including the prior V0 UTXO type
# alone, not a copied independent implementation or UTXO proof claim.
mods={'header':('core-workspace/header','header hash parse'),'body':('core-workspace/body','parse'),'codec':('core-workspace/txcodec','tx blake2 blake3'),'merkle':('core-workspace/merkle','branch tree'),'txval':('transaction-validation','validation'),'bodyval':('block-body-validation','body_isolation'),'roster':('next-tn10-tx-context-integration','roster'),'prior':('next-tn10-covenant-context-parity','context'),'script':('script-validation','script')}
source_pins={'header':'da7fccc284e7e8cd74e39448808ec62fed2935608625af9d930805560a5ca6d5','hash':'9399adeca8f020d7f8c117e494e36a5cb1ad19fc316ddd022a94ff4e04aff059','header/parse':'d131aaf467e494075aa28356a3ebc5aaaa7b4f38eaf502a023cce27256a2a424','body/parse':'89fdf2092b964dd90cbde4bc461f1ba27ad14a151fc15251747a09422c995f18','tx':'ca8a7aa4a443f76ff08bab5716e802858a638eb0061a0638aaa9c31fc5bdfed6','blake2':'8410602c9f3401d1b5bdbb05fd92177b46df2374a781cfd78518da1bec1c81ee','blake3':'df1419d4973226f1871053b86bb0c7113db039984d79668b0a0b32ef0b873942','branch':'cfdc5ff91633b32eebb150d5c43536d8ad79bc6c3b83288c4e0c46d34cd10c07','tree':'8857bbca798605a735753af0ce13224ea5237e9dece78d000522b09130dab4db','validation':'337a5972c0db5f5cf9f5355c513c21acdf57b7c53151a334a35e5ccab678ed1d','body_isolation':'2fd647279aa5bd6a57407e3cc6036756b1b38d9885123fc9f10d2b80f18b22fc','roster':'0f6652c1db00c507df1237f6532cf2c3eecf738437194fec4f2cf4732a320784','context':'5f6eb5c1e02fa6fc6982f2cc98af7a3189fe4bf09affb1ff6dca6ebd07a04f1e','script':'f5bdfb1aae6b6a16531dcad51b9cbce6c6bbef233722b71347d92e66985a0783'}
with tempfile.TemporaryDirectory(prefix='tn10-covenant-authorization-')as td:
 w=Path(td);(w/'oracle.rs').write_text(rust);subprocess.run([os.environ.get('RUSTC','rustc'),'--edition','2024',str(w/'oracle.rs'),'-o',str(w/'oracle')],check=True)
 resp=subprocess.run([str(w/'oracle')],input='\n'.join(req)+'\n',text=True,capture_output=True,check=True).stdout.splitlines();assert resp==expected,next(((i,req[i],x,y)for i,(x,y)in enumerate(zip(resp,expected))if x!=y),None)
 print(f'{len(req)} actual compiled Rust covenant/group and opcode outcomes ({len(tests)} opcode cases, 5 group/version cases), exact original archived signature verified independently, current captured body remains unresolved',flush=True)
 for alias,(base,files)in mods.items():
  d=w/alias;d.mkdir();source=B/base;shutil.copyfile(source/'package.blood',d/'package.blood')
  for f in files.split():(d/(f+'.blood')).write_bytes(check(source/(f+'.blood'),source_pins[alias+'/'+f if f=='parse'else f]))
 old=check(B/'transaction-context-validation/contextual.blood','bf176ccad53ae6c0f535389470949f7d6c5b2168c1bb9fd8719e45a0de87c27e').decode()
 utxo=old[old.index('pub struct UtxoEntry'):br(old,old.index('pub struct UtxoEntry'))]
 (w/'utxo').mkdir();(w/'utxo/package.blood').write_text('Package {name:"kaspa_context_validation",src:".",caps:[]}\n');(w/'utxo/utxo.blood').write_text('namespace kaspa.context_validation\n'+utxo+'\n')
 lab=w/'lab';lab.mkdir()
 for f in ('package.blood','authorization.blood'):shutil.copyfile(D/f,lab/f)
 (lab/'tests.blood').write_text('\n'.join(lines)+'\n');(w/'workspace.blood').write_text('Workspace {members:'+json.dumps(list(mods)+['utxo','lab'])+',toolchain:"0.0.22"}\n')
 env={**os.environ,'BLOOD_OFFLINE':'1','BLOOD_TOOLCHAIN_AUTO':'0','BLOOD_NO_VERDICT_CACHE':'1'}
 for backend in ['vm']+(['native']if a.native else []):
  for cmd in [['blood','check','lab'],['blood','test','lab','--engine',backend,'--timeout','180']+(['--release']if backend=='native'else []),['blood','lint','lab']]:
   subprocess.run(cmd,cwd=w,env=env,check=True)
