#!/usr/bin/env python3
"""Actual D4 opcode, accessor and meter reference, source-bound archive and current input."""
import argparse,gzip,hashlib,json,os,re,random,shutil,subprocess,tempfile
from pathlib import Path
pa=argparse.ArgumentParser();pa.add_argument('--upstream',type=Path,required=True);pa.add_argument('--native',action='store_true');a=pa.parse_args()
D=Path(__file__).resolve().parent;B=D.parent;sha=lambda b:hashlib.sha256(b).hexdigest();hx=bytes.fromhex;arr=lambda b:'['+','.join(map(str,b))+']';le=lambda n,w=8:n.to_bytes(w,'little')
def check(p,want):raw=p.read_bytes();assert sha(raw)==want,(p,sha(raw));return raw
commit='2607c4629fe3eddad4e957247c6955358fc96e04'
refs={
'crypto/txscript/src/opcodes/mod.rs':'d69e5a00dbc0a27f07c244bc986eeb22069492b6f8151aa2847447ad4ed00ad4',
'crypto/txscript/src/lib.rs':'365a6f05b7cfe747f6003774591f02c6dfeec9f91456931d2226edf04012ae41',
'crypto/txscript/src/data_stack.rs':'1ca3024dc0eb1d7eb431d9e643cf1191d55f88daa0b7846bcf0077a502f5ea58',
'crypto/txscript/src/runtime_resource_meter.rs':'e20be933cb5f49eabe2de9ccaa1fefbd9d5af3a7cf2c256c3fdbd0eab8875e6c',
'crypto/txscript/test-data/script_tests.json':'be49304b40f56e83240f73be088626aa8e441a0b319372239bb5fe4911dc99aa',
'consensus/src/model/services/seq_commit_accessor.rs':'2dd18ece15612dccc14ac6124c9e73811d9d2b17f5fa2c446081d43170ffe2d9',
'consensus/src/pipeline/virtual_processor/utxo_validation.rs':'dc018541a13ddf7f06eaae96d6f427eff57d3ab63302cfab3fc5bbbcd8bcd2a0',
'consensus/src/processes/transaction_validator/tx_validation_in_utxo_context.rs':'8e6f22b0f0280df9c3baad39654e3ce15c0b25cc5a97b720add1bbdc721e6786',
'consensus/core/src/mass/units.rs':'5880e8edea9d193989cad7bb6d1497f05f504b8748713b2aefb78fc327e31098',
'consensus/core/src/tx.rs':'23a2a831a1670505927bf660ac12d8bd76d240903bce5605fb0dc8454237c695'}
S={}
for n,h in refs.items():
 raw=subprocess.check_output(['git','-C',str(a.upstream),'show',commit+':'+n]);assert raw==check(a.upstream/n,h);S[n]=raw.decode()
op=S['crypto/txscript/src/opcodes/mod.rs'];lib=S['crypto/txscript/src/lib.rs'];meter=S['crypto/txscript/src/runtime_resource_meter.rs'];accessor=S['consensus/src/model/services/seq_commit_accessor.rs'];units=S['consensus/core/src/mass/units.rs']
assert 'Hash::try_from_slice(self).map_err(|_| TxScriptError::InvalidLengthOfBlockHash(self.len()))' in S['crypto/txscript/src/data_stack.rs']
assert 'SeqCommitAccessor::new(selected_parent, &self.reachability_service, &self.headers_store, self.finality_depth)' in S['consensus/src/pipeline/virtual_processor/utxo_validation.rs']
assert 'with_seq_commit_accessor_opt(seq_commit_accessor)' in S['consensus/src/processes/transaction_validator/tx_validation_in_utxo_context.rs']
assert 'pub const MAX_OPS_PER_SCRIPT: i32 = 1_000_000;' in lib
def brace(s,i):
 k=s.index('{',i)+1;dep=1
 while dep:dep+=(s[k]=='{')-(s[k]=='}');k+=1
 return k
def method(s,n):
 m=re.search(r'fn '+n+r'\(',s);return s[m.start():brace(s,m.start())]
start=op.index('opcode OpChainblockSeqCommit<0xd4, 1>(self, vm)')
body=op[op.index('{',start):brace(op,start)]
rust='''#![allow(dead_code)]
use std::{io::{self,BufRead},marker::PhantomData};
#[derive(Clone,Copy,Debug,Eq,PartialEq)]struct Hash([u8;32]);
impl std::fmt::Display for Hash{fn fmt(&self,f:&mut std::fmt::Formatter)->std::fmt::Result{write!(f,"{:02x?}",self.0)}}
fn hex(b:&[u8])->String{b.iter().map(|x|format!("{x:02x}")).collect()}
fn unhex(s:&str)->Vec<u8>{if s=="-"{return vec![]}s.as_bytes().chunks(2).map(|x|u8::from_str_radix(std::str::from_utf8(x).unwrap(),16).unwrap()).collect()}
#[derive(Debug)]enum TxScriptError{InvalidOpcode(String),InvalidStackOperation(usize,usize),InvalidLengthOfBlockHash(usize),BlockAlreadyPruned(String),BlockNotSelected(String),BlockIsTooDeep(String),TooManyOperations(i32),ElementTooBig(usize,usize),ExceededCommittedScriptUnits{used:u64,limit:u64}}
impl TxScriptError{fn name(&self)->&str{match self{Self::InvalidOpcode(_)=>"NoAccessor",Self::InvalidStackOperation(..)=>"Stack",Self::InvalidLengthOfBlockHash(_)=>"HashLength",Self::BlockAlreadyPruned(_)=>"BlockPruned",Self::BlockNotSelected(_)=>"BlockNotSelected",Self::BlockIsTooDeep(_)=>"BlockTooDeep",Self::TooManyOperations(_)=>"Ops",Self::ElementTooBig(..)=>"Bounds",Self::ExceededCommittedScriptUnits{..}=>"Budget"}}}
struct StoreResult<T>(Option<T>);impl<T> StoreResult<T>{fn optional(self)->Result<Option<T>,()>{Ok(self.0)}fn unwrap(self)->T{self.0.unwrap()}}
struct Reach(Option<bool>);impl Reach{fn try_is_chain_ancestor_of(&self,_:Hash,_:Hash)->StoreResult<bool>{StoreResult(self.0)}}
#[derive(Clone,Copy)]struct Header{blue_score:u64,accepted_id_merkle_root:Hash}
struct Headers{h:Option<Header>,high:u64}impl Headers{fn get_header(&self,_:Hash)->StoreResult<Header>{StoreResult(self.h)}fn get_blue_score(&self,_:Hash)->StoreResult<u64>{StoreResult(Some(self.high))}}
trait SeqCommit{fn is_chain_ancestor_from_pov(&self,b:Hash)->Option<bool>;fn seq_commitment_within_depth(&self,b:Hash)->Option<Hash>;}
struct Access<'a>{threshold:u64,selected_parent:Hash,reachability_service:&'a Reach,headers_store:&'a Headers}
'''+method(accessor,'seq_commit_within_threshold')+'''
impl SeqCommit for Access<'_>{'''+method(accessor,'is_chain_ancestor_from_pov')+method(accessor,'seq_commitment_within_depth')+'''}
#[derive(Debug,Clone,Copy)]struct ScriptUnits(u64);impl ScriptUnits{fn checked_sub(self,b:Self)->Option<Self>{self.0.checked_sub(b.0).map(Self)}fn saturating_add(self,b:Self)->Self{Self(self.0.saturating_add(b.0))}}impl From<u64> for ScriptUnits{fn from(x:u64)->Self{Self(x)}}
struct RuntimeResourceMeter{script_units_limit:ScriptUnits,remaining_script_units:ScriptUnits}
impl RuntimeResourceMeter{'''+method(meter,'consume_script_units')+method(meter,'charge_newly_pushed_bytes')+'''}
const MAX_OPS_PER_SCRIPT:i32=1_000_000;const MAX_SCRIPT_ELEMENT_SIZE:usize=1_000_000;
struct Stack{inner:Vec<Vec<u8>>,pushed:u64}impl Stack{fn pop_items(&mut self)->Result<[Hash;1],TxScriptError>{let x=self.inner.pop().ok_or(TxScriptError::InvalidStackOperation(1,0))?;let h=x.as_slice().try_into().map_err(|_|TxScriptError::InvalidLengthOfBlockHash(x.len()))?;Ok([Hash(h)])}fn push_item(&mut self,h:Hash)->Result<(),TxScriptError>{self.pushed+=32;self.inner.push(h.0.to_vec());Ok(())}}
struct Ctx<'a>{seq_commit_accessor:Option<&'a dyn SeqCommit>}
struct Vm<'a,T,Reused>{ctx:Ctx<'a>,dstack:Stack,active:bool,num_ops:i32,runtime_resource_meter:RuntimeResourceMeter,p:PhantomData<(T,Reused)>}
struct DynOpcodeImplementation<T,Reused>(PhantomData<(T,Reused)>);impl<T,Reused> std::fmt::Debug for DynOpcodeImplementation<T,Reused>{fn fmt(&self,f:&mut std::fmt::Formatter)->std::fmt::Result{write!(f,"OpChainblockSeqCommit")}}
impl<T,Reused> DynOpcodeImplementation<T,Reused>{fn is_push_opcode(&self)->bool{false}fn len(&self)->usize{1}fn is_conditional(&self)->bool{false}fn execute(&self,vm:&mut Vm<T,Reused>)->Result<(),TxScriptError>'''+body+'''}
impl<'a,T,Reused> Vm<'a,T,Reused>{fn print_opcode_execution(&self,_:&DynOpcodeImplementation<T,Reused>){}fn is_executing(&self)->bool{self.active}fn pop_pushed_bytes(&mut self)->u64{std::mem::take(&mut self.dstack.pushed)}
'''+method(lib,'execute_opcode')+'''}
const SCRIPT_UNITS_PER_COMPUTE_BUDGET_UNIT:u64=10000;
const SCRIPT_UNITS_PER_SIGOP_COUNT_UNIT:u64=100000;
'''+method(units,'free_script_units_per_input')+'''
#[derive(Clone,Copy)]enum ComputeCommit{SigopCount(u8),ComputeBudget(u16)}
impl From<ComputeCommit> for ScriptUnits{fn from(c:ComputeCommit)->ScriptUnits{match c{ComputeCommit::SigopCount(x)=>ScriptUnits(x as u64*SCRIPT_UNITS_PER_SIGOP_COUNT_UNIT),ComputeCommit::ComputeBudget(x)=>ScriptUnits(x as u64*SCRIPT_UNITS_PER_COMPUTE_BUDGET_UNIT)}}}
impl ComputeCommit{'''+method(S['consensus/core/src/tx.rs'],'allowed_script_units')+'''}
fn main(){for l in io::stdin().lock().lines(){let s=l.unwrap();let mut p=s.split_whitespace();match p.next().unwrap(){
 "D"=>{let n:Vec<u64>=p.map(|x|x.parse().unwrap()).collect();println!("{}",seq_commit_within_threshold(n[0],n[1],n[2]));}
 "B"=>{let v:u8=p.next().unwrap().parse().unwrap();let n:u16=p.next().unwrap().parse().unwrap();let c=if v==0{ComputeCommit::SigopCount(n as u8)}else{ComputeCommit::ComputeBudget(n)};println!("{}",c.allowed_script_units().0);}
 "O"=>{let m:Vec<&str>=p.collect();let n=|i:usize|m[i].parse::<u64>().unwrap();let status=match n(0){0=>None,1=>Some(false),_=>Some(true)};let query=unhex(m[7]);let root:Hash=Hash(unhex(m[8]).try_into().unwrap());let reach=Reach(status);let headers=Headers{high:n(2),h:if n(1)==0{None}else{Some(Header{blue_score:n(3),accepted_id_merkle_root:root})}};let acc=Access{threshold:n(4),selected_parent:Hash([0;32]),reachability_service:&reach,headers_store:&headers};
 let limit=n(9);let used=n(10);let mut vm=Vm::<(),()>{ctx:Ctx{seq_commit_accessor:if n(5)==1{Some(&acc)}else{None}},dstack:Stack{inner:if m[7]=="-"{vec![]}else{vec![query]},pushed:0},active:n(6)==1,num_ops:n(11)as i32,runtime_resource_meter:RuntimeResourceMeter{script_units_limit:ScriptUnits(limit),remaining_script_units:ScriptUnits(limit-used)},p:PhantomData};
 match vm.execute_opcode(DynOpcodeImplementation(PhantomData)){Ok(())=>println!("OK {} {} {}",hex(vm.dstack.inner.last().map(Vec::as_slice).unwrap_or(&[])),limit-vm.runtime_resource_meter.remaining_script_units.0,vm.num_ops),Err(e)=>println!("{}",e.name())}
 }_=>panic!()}}}
'''
# Source-bound exact original archive headers and finite selected chain.
arc=a.upstream/'testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz';check(arc,'b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970')
with gzip.open(arc,'rt')as f:cfg=json.loads(next(f));blocks=[json.loads(next(f))for _ in range(692)]
assert cfg['skip_proof_of_work'] and cfg['blockrate']['finality_depth']==200
heads=[b['header']for b in blocks];indices={h['hash']:i for i,h in enumerate(heads)}
def head(h):
 w=hx(h['blueWork']).lstrip(b'\0');parents=h['parentsByLevel']
 out=le(h['version'],2)+le(len(parents))+b''.join(le(len(v))+b''.join(hx(k)for k in v)for v in parents)+b''.join(hx(h[k])for k in ('hashMerkleRoot','acceptedIdMerkleRoot','utxoCommitment'))+le(h['timestamp'])+le(h['bits'],4)+le(h['nonce'])+le(h['daaScore'])+le(h['blueScore'])+le(len(w))+w+hx(h['pruningPoint'])
 assert hashlib.blake2b(out,key=b'BlockHash',digest_size=32).hexdigest()==h['hash'];return out
pre=[head(h)for h in heads];pov=688;chain=[];i=pov
# Exact first/direct parent plus independently calculated maximum blue-work
# tie-break against all original source parent headers. Not full consensus.
while True:
 chain.append(i);h=heads[i]
 if h['blueScore']<=heads[pov]['blueScore']-200:break
 parents=[indices[k]for k in h['parentsByLevel'][0]];selected=max(parents,key=lambda n:(int(heads[n]['blueWork'],16),heads[n]['hash']))
 assert selected==parents[0];i=selected
off=[687,689,690,691];assert len(chain)==71 and chain[-2:]==[488,487] and not set(off)&set(chain)
manifest=b'KBCOVACC1'+hx(heads[pov]['hash'])+le(200)+b''.join(le(len(rows))+b''.join(le(len(pre[i]))+pre[i]for i in rows)for rows in [chain,off])
assert sha(manifest)=='1b7600763ee853b3762ad4bbb7eba2ce541db413b79dae72f2cab7de87b81717'
# Exact reference script vector: no actual coin or signing.
scripts=json.loads(S['crypto/txscript/test-data/script_tests.json']);vec=next(t for t in scripts if isinstance(t,list) and t and t[-1]=='OpChainblockSeqCommit puts the block sequence commitment on the stack')
assert vec==["'output_root_hashffffffffffffffff' 'input_blockfffffffffffffffffffff'","0xd4 EQUAL","","OK","OpChainblockSeqCommit puts the block sequence commitment on the stack"]
root,query=[s.encode()for s in re.findall(r"'([^']+)'",vec[0])];assert len(root)==len(query)==32
requests=[];expected=[];tlines=[]
def oracle_threshold(high,low,t):
 requests.append(f'D {high} {low} {t}');out=min(2**64-1,low+t)>high;expected.append(str(out).lower());tlines.append(f'assert within_threshold({high},{low},{t})=={str(out).lower()}')
for v in [(687,487,200),(687,488,200),(687,484,200),(0,0,0),(0,0,200),(2**64-1,2**64-1,1),(2**64-2,2**64-2,100),(2**64-1,0,2**64-1),(10,11,0)]:oracle_threshold(*v)
r=random.Random(214)
for _ in range(96):
 high=r.randrange(2**64);low=r.choice([r.randrange(2**64),high,min(2**64-1,high+1),max(0,high-200)]);t=r.choice([0,1,200,432000,2**64-1]);oracle_threshold(high,low,t)
budget_lines=[]
for v,vals in [(0,[0,1,2,3,127,254,255]),(1,[0,1,9,10,11,99,65534,65535])]:
 for n in vals:
  requests.append(f'B {v} {n}');want=n*(100000 if v==0 else 10000)+9999;expected.append(str(want))
  budget_lines.append(f'assert allowed_units({v},{n if v==0 else 0},{n if v==1 else 0})==.Some({want})')
def o(status,has,high,low,f,access,active,q,out,limit=32,used=0,ops=0):
 qhex=q.hex()if q else '-';requests.append(f'O {status} {has} {high} {low} {f} {access} {active} {qhex} {out.hex()} {limit} {used} {ops}')
 if ops>=1000000:result='Ops'
 elif not active:result=f'OK {q.hex()} {used} {ops+1}'
 elif not access:result='NoAccessor'
 elif not q:result='Stack'
 elif len(q)!=32:result='HashLength'
 elif not status:result='BlockPruned'
 elif status==1:result='BlockNotSelected'
 elif not has or min(2**64-1,low+f)<=high:result='BlockTooDeep'
 elif 32>limit-used:result='Budget'
 else:result=f'OK {out.hex()} {used+32} {ops+1}'
 expected.append(result);return result
# Actual archived selected-chain headers: every known root through depth
# boundary and all 4 offchain rows.
for i in chain+off:
 h=heads[i];o(2 if i in chain else 1,1,heads[pov]['blueScore'],h['blueScore'],200,1,1,hx(h['hash']),hx(h['acceptedIdMerkleRoot']))
for args0 in [(2,1,0,0,200,1,1,query,root),(2,1,0,0,200,1,1,query,root,31),(2,1,0,0,200,1,1,query,root,99,67),(0,1,0,0,200,1,1,query,root),(1,1,0,0,200,1,1,query,root),(2,0,0,0,200,1,1,query,root),(2,1,0,0,0,1,1,query,root),(2,1,0,0,200,0,1,b'',root),(2,1,0,0,200,1,1,b'',root),(2,1,0,0,200,1,1,b'1',root),(2,1,0,0,200,0,0,query,root),(2,1,0,0,200,0,0,query,root,32,0,1000000)]:
 o(*args0)
# Actual captured current body 48 unresolved inputs, never signed/executed here.
src=json.loads(check(B/'cli-replay/public-tn10-same-block/source.json','cf9c03a44a9e29a57fb7cf2bbedcca0abac54f91c4c97736abc2aeea1d80cc7f'))['blocks'][0]
cv=json.loads(check(B/'cli-replay/public-tn10-same-block/vectors.json','4aeef040618301b3c9c16afab79e003a67cd3f7403d900cb94beed3f09bf2f49'))[0]
cid=hx(cv['hash']);cpre=hx(cv['header_hex']);cbody=[hx(x)for x in cv['tx_preimages']];assert hashlib.blake2b(cpre,key=b'BlockHash',digest_size=32).digest()==cid
assert len(cbody)==7 and sum(len(t['inputs']) for t in src['transactions'])==48
def fn(n,b):return f'priv fn {n}()->Vec<u8>{{{arr(b)}}}'
common=['namespace kaspa.tn10_covenant_context',fn('curhead',cpre),fn('curid',cid),fn('mock_query',query),fn('mock_result',root),'priv fn curbody()->Vec<Vec<u8>>{['+','.join(arr(x)for x in cbody)+']}']
for i in range(0,len(tlines),12):common += [f'test "pure actual Rust strict saturating depth cases {i}"{{']+tlines[i:i+12]+['}']
common+=['test "pure pinned compute commitment limits and tags"{']+budget_lines+['assert allowed_units(0,1,1).is_none()&&allowed_units(1,1,1).is_none()&&allowed_units(2,0,0).is_none()}',
 'test "pure exact public D4 mock vector, strict resolver error precedence and byte budget"{let h=HeaderValue{id:mock_query(),blue:0,sequence:mock_result()};assert resolve(.None,.Some(h.clone()),0,200) is .Err(.BlockPruned);assert resolve(.Some(false),.Some(h.clone()),0,200) is .Err(.BlockNotSelected);assert resolve(.Some(true),.None,0,200) is .Err(.BlockTooDeep);assert resolve(.Some(true),.Some(h.clone()),200,200) is .Err(.BlockTooDeep);let .Ok(x)=resolve(.Some(true),.Some(h),0,200) else{assert false;return};let .Ok(s)=before([mock_result(),mock_query()],0,0,32) else{assert false;return};let .Ok(r)=after(s,x,32) else{assert false;return};assert r.stack==[mock_result(),mock_result()]&&r.units==32&&r.operations==1&&r.charged==32&&r.signature_ops==0&&!r.current_authority;assert after(s,x,31) is .Err(.Budget)}',
 'test "pure inactive D4 skips accessor and stack but counts one operation"{assert step_archive(.None,[],true,0,0,0) is .Err(.NoAccessor);assert step_archive(.None,[[1]],true,0,0,0) is .Err(.NoAccessor);let .Ok(s)=step_archive(.None,[[1]],false,999999,0,0) else{assert false;return};assert s.stack==[[1]]&&s.operations==1000000&&s.charged==0&&!s.current_authority;assert step_archive(.None,[[1]],false,1000000,0,0) is .Err(.Ops)}',
 ]
for j,k0 in [(1,0),(1,7),(6,7)]:
 t=src['transactions'][j];v=t['inputs'][k0];pv=v['previousOutpoint'];common += [
 f'test "actual current TN10 input {j}:{k0} no accepted spent context"{{',
 f'let .Ok(x)=inspect_current(curhead(),curid(),curbody(),{j},{k0}) else{{assert false;return}}',
 f'assert x.ordinal=={j}&&x.input=={k0}&&x.transaction=={arr(hx(t["verboseData"]["transactionId"]))}&&x.full_hash=={arr(hx(t["verboseData"]["hash"]))}&&x.previous=={arr(hx(pv["transactionId"]))}&&x.previous_index=={int(pv.get("index",0))}&&x.selected_parent_hint=={arr(hx(src["header"]["parents"][0]["parentHashes"][0]))}&&x.version==0&&x.per_input_units==109999&&x.source_body_checked&&!x.selected_context_authenticated&&!x.spent_output_authenticated&&!x.opcode_execution_allowed&&!x.live_admission','}']
common+=['test "current invalid source ordinal and input index refuse"{assert inspect_current(curhead(),curid(),curbody(),0,0) is .Err(.Input);assert inspect_current(curhead(),curid(),curbody(),1,8) is .Err(.Input);assert inspect_current(curhead(),curid(),[],1,0) is .Err(.Source)}']
native=common[:]
for i in chain+off:native.append(fn(f'h{i}',pre[i]))
native += ['priv fn chain()->Vec<Vec<u8>>{['+','.join(f'h{i}()'for i in chain)+']}','priv fn other()->Vec<Vec<u8>>{['+','.join(f'h{i}()'for i in off)+']}',
'test "native sealed actual original selected ancestry and all 75 queried roots/statuses"{let .Ok(c)=open_archive(chain(),other()) else{assert false;return};assert archive_pov(c)=='+arr(hx(heads[pov]['hash']))]
for i in chain+off:
 h=heads[i];want=('==.Ok('+arr(hx(h['acceptedIdMerkleRoot']))+')')if i in chain and heads[pov]['blueScore']-h['blueScore']<200 else ('is .Err(.BlockTooDeep)'if i in chain else 'is .Err(.BlockNotSelected)')
 native.append(f'assert query_archive(c,{arr(hx(h["hash"]))}) {want}')
native += ['assert query_archive(c,Vec.filled(32,0u8)) is .Err(.Unavailable)}',
 'test "native actual archive D4 selected root and resource errors, not an accepted transaction"{let .Ok(c)=open_archive(chain(),other()) else{assert false;return};let k:Vec<u8>='+arr(hx(heads[488]['hash']))+';let root:Vec<u8>='+arr(hx(heads[488]['acceptedIdMerkleRoot']))+';let .Ok(r)=step_archive(.Some(c.clone()),[root.clone(),k.clone()],true,1,67,99) else{assert false;return};assert r.stack==[root.clone(),root.clone()]&&r.units==99&&r.operations==2&&r.charged==32&&r.signature_ops==0&&!r.current_authority;assert step_archive(.Some(c.clone()),[k],true,0,0,31) is .Err(.Budget);assert step_archive(.Some(c.clone()),[],true,0,0,100) is .Err(.Stack);assert step_archive(.Some(c.clone()),[[1]],true,0,0,100) is .Err(.HashLength);assert step_archive(.Some(c.clone()),['+arr(hx(heads[487]['hash']))+'],true,0,0,100) is .Err(.BlockTooDeep);assert step_archive(.Some(c),['+arr(hx(heads[690]['hash']))+'],true,0,0,100) is .Err(.BlockNotSelected)}',
 'test "native incomplete or altered fixed original archive source refuses"{assert open_archive([],other()) is .Err(.Source);let x=chain();x[0][0]=0;assert open_archive(x,other()) is .Err(.Source)}']
# Existing sources same package declarations; no modification of prior code.
mods={'header':('core-workspace/header','header hash parse'),'body':('core-workspace/body','parse'),'codec':('core-workspace/txcodec','tx blake2 blake3'),'merkle':('core-workspace/merkle','branch tree'),'txval':('transaction-validation','validation'),'bodyval':('block-body-validation','body_isolation'),'roster':('next-tn10-tx-context-integration','roster')}
pins={'header':'da7fccc284e7e8cd74e39448808ec62fed2935608625af9d930805560a5ca6d5','hash':'9399adeca8f020d7f8c117e494e36a5cb1ad19fc316ddd022a94ff4e04aff059','header/parse':'d131aaf467e494075aa28356a3ebc5aaaa7b4f38eaf502a023cce27256a2a424','body/parse':'89fdf2092b964dd90cbde4bc461f1ba27ad14a151fc15251747a09422c995f18','tx':'ca8a7aa4a443f76ff08bab5716e802858a638eb0061a0638aaa9c31fc5bdfed6','blake2':'8410602c9f3401d1b5bdbb05fd92177b46df2374a781cfd78518da1bec1c81ee','blake3':'df1419d4973226f1871053b86bb0c7113db039984d79668b0a0b32ef0b873942','branch':'cfdc5ff91633b32eebb150d5c43536d8ad79bc6c3b83288c4e0c46d34cd10c07','tree':'8857bbca798605a735753af0ce13224ea5237e9dece78d000522b09130dab4db','validation':'337a5972c0db5f5cf9f5355c513c21acdf57b7c53151a334a35e5ccab678ed1d','body_isolation':'2fd647279aa5bd6a57407e3cc6036756b1b38d9885123fc9f10d2b80f18b22fc','roster':'0f6652c1db00c507df1237f6532cf2c3eecf738437194fec4f2cf4732a320784'}
with tempfile.TemporaryDirectory(prefix='tn10-covenant-context-')as td:
 w=Path(td);(w/'oracle.rs').write_text(rust);subprocess.run([os.environ.get('RUSTC','rustc'),'--edition','2024',str(w/'oracle.rs'),'-o',str(w/'oracle')],check=True)
 ans=subprocess.run([str(w/'oracle')],input='\n'.join(requests)+'\n',text=True,capture_output=True,check=True).stdout.splitlines();assert ans==expected,next(((i,x,y)for i,(x,y)in enumerate(zip(ans,expected))if x!=y),None)
 print(f'{len(requests)} exact compiled Rust reference results: 105 strict depth, 15 budget, 87 D4/outer meter verdicts including 75 actual original archive headers; 692 canonical source headers rehashed; 71 selected-chain path and 4 offchain',flush=True)
 for alias,(base,files)in mods.items():
  d=w/alias;d.mkdir();source=B/base;shutil.copyfile(source/'package.blood',d/'package.blood')
  for f in files.split():(d/(f+'.blood')).write_bytes(check(source/(f+'.blood'),pins[alias+'/'+f if f=='parse'else f]))
 lab=w/'lab';lab.mkdir()
 for f in ['package.blood','context.blood']:shutil.copyfile(D/f,lab/f)
 (w/'workspace.blood').write_text('Workspace {members:'+json.dumps(list(mods)+['lab'])+',toolchain:"0.0.22"}\n')
 env={**os.environ,'BLOOD_OFFLINE':'1','BLOOD_TOOLCHAIN_AUTO':'0','BLOOD_NO_VERDICT_CACHE':'1'}
 for backend,tests in [('vm',common)]+([('native',native)]if a.native else []):
  (lab/'tests.blood').write_text('\n'.join(tests)+'\n')
  for cmd in [['blood','check','lab'],['blood','test','lab','--engine',backend,'--timeout','180']+(['--release']if backend=='native'else []),['blood','lint','lab']]:
   subprocess.run(cmd,cwd=w,env=env,check=True)
