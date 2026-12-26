"""Compile original block mass/lane gate and exact original canonical
transaction writer on standalone public/synthetic typed txs. No signing."""
import hashlib,json,sys,subprocess,os,runpy
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parents[1]
pins={
 'consensus/src/pipeline/body_processor/body_validation_in_isolation.rs':'d8278a4e88859717eb369dc77eda66018ccb40d7530793db779e9745ca5ca218',
 'consensus/core/src/mass/mod.rs':'044a6922ac8b3638ef720e90228323c578cad3a7236537513da8a9a423452718',
 'consensus/core/src/hashing/tx.rs':'b89996b5393a526dd4e1b8b7aeaee4f4dbad515252d9e12b6e2d288a7d8f6d4d',
 'consensus/core/src/hashing/mod.rs':'06753f6981ab9b0d2a26598ca43e6599886a70fed75f767cb559b66b7bbcf213',
 'consensus/core/src/tx.rs':'23a2a831a1670505927bf660ac12d8bd76d240903bce5605fb0dc8454237c695',
 'consensus/core/src/mass/units.rs':'5880e8edea9d193989cad7bb6d1497f05f504b8748713b2aefb78fc327e31098',
 'consensus/core/src/constants.rs':'e972b0582b2e40566cb0fc1140da7cd7de88d681104a0b6b63d7a5b2e06d3a2e',
 'consensus/core/src/subnets.rs':'c85de4ac1ff9bc4d5cb6129c89fb10da2391f804b71509160439c5455b6d19c6',
 'crypto/hashes/src/lib.rs':'e4105fddf80926de1b985f1a2d1749a251ae001ed3f7041e02987e2f96773696'}
def read(p):
 raw=(R/p).read_bytes();assert hashlib.sha256(raw).hexdigest()==pins[p],p;return raw.decode()
def balanced(s,start):
 i=s.index(start);k=s.index('{',i);dep=1;j=k+1
 while dep:dep+=(s[j]=='{')-(s[j]=='}');j+=1
 return s[i:j]
for p in pins:read(p)
body=read('consensus/src/pipeline/body_processor/body_validation_in_isolation.rs')
mass=read('consensus/core/src/mass/mod.rs');tx=read('consensus/core/src/tx.rs');units=read('consensus/core/src/mass/units.rs')
writer=read('consensus/core/src/hashing/tx.rs');he=read('consensus/core/src/hashing/mod.rs')
constants=[]
for p,names in [('consensus/core/src/mass/units.rs',['GRAMS_PER_COMPUTE_BUDGET_UNIT','GRAMS_PER_SIGOP_COUNT_UNIT']),('consensus/core/src/constants.rs',['TRANSIENT_BYTE_TO_MASS_FACTOR']),('consensus/core/src/subnets.rs',['SUBNETWORK_ID_SIZE']),('crypto/hashes/src/lib.rs',['HASH_SIZE'])]:
 source=read(p)
 for n in names:constants.append(next(l for l in source.splitlines() if l.startswith('pub const '+n+':')))
m='\n'.join(balanced(mass,n) for n in ['pub fn transaction_estimated_serialized_size','pub fn transaction_input_estimated_serialized_size','const fn outpoint_estimated_serialized_size','pub fn transaction_output_estimated_serialized_size'])
m+='\nimpl MassCalculator{'+balanced(mass,'pub fn calc_non_contextual_masses')+'}'
m+='\n'+balanced(mass,'pub struct NonContextualMasses')+'\nimpl NonContextualMasses{'+balanced(mass,'pub fn new(compute_mass: u64, transient_mass: u64)')+'}'
m+='\n'+balanced(mass,'pub struct ContextualMasses')+'\nimpl ContextualMasses{'+balanced(mass,'pub fn new(storage_mass: u64)')+'}'
m+='\n'+balanced(mass,'pub struct Mass {')+'\nimpl Mass{'+balanced(mass,'pub fn new(non_contextual: NonContextualMasses, contextual: ContextualMasses)')+'}'
m+='\nimpl BlockBodyProcessor{'+balanced(body,'fn check_block_mass')+'}'
commit='#[derive(Clone,Copy)]\n'+balanced(tx,'pub enum ComputeCommit')+'\nimpl ComputeCommit{'+''.join(balanced(tx,n) for n in ['pub fn sig_op_count','pub fn compute_budget','pub fn version_expects_compute_budget_field','pub fn version_expects_sig_op_count_field'])+'}'
commit+='\n#[derive(Clone,Copy)]\npub struct SigopCount(pub u8);\n#[derive(Clone,Copy)]\npub struct ComputeBudget(pub u16);\n'+balanced(units,'impl From<SigopCount> for u8')+'\n'+balanced(units,'impl From<ComputeBudget> for u16')
w='\n'.join(balanced(writer,n) for n in ['fn write_transaction<T','fn write_input<T','fn write_outpoint<T','fn write_output<T','fn write_rest_preimage<T','fn write_transaction_v0_for_transaction_id<T','struct PreimageHasher','impl HasherBase for PreimageHasher'])
w+='\n'+balanced(he,'pub trait HasherExtensions')+'\n'+balanced(he,'impl<T: HasherBase> HasherExtensions for T')
src=r'''
#![allow(dead_code,private_interfaces)]
use std::{collections::{HashMap,hash_map::Entry},sync::Arc};
CONST_LINES
COMMIT_IMPL
#[derive(Copy,Clone,Debug,PartialEq,Eq,Hash)]struct SubnetworkId([u8;20]);
impl AsRef<[u8]> for SubnetworkId{fn as_ref(&self)->&[u8]{&self.0}}
struct ScriptPublicKey{version:u16,script:Vec<u8>}
impl ScriptPublicKey{fn version(&self)->u16{self.version}fn script(&self)->&[u8]{&self.script}}
struct TransactionOutpoint{transaction_id:[u8;32],index:u32}
struct TransactionInput{previous_outpoint:TransactionOutpoint,signature_script:Vec<u8>,sequence:u64,compute_commit:ComputeCommit}
struct CovenantBinding{authorizing_input:u16,covenant_id:[u8;32]}
struct TransactionOutput{value:u64,script_public_key:ScriptPublicKey,covenant:Option<CovenantBinding>}
struct Transaction{version:u16,inputs:Vec<TransactionInput>,outputs:Vec<TransactionOutput>,subnetwork_id:SubnetworkId,gas:u64,lock_time:u64,payload:Vec<u8>,storage:u64}
impl Transaction{fn is_coinbase(&self)->bool{self.subnetwork_id.0[0]==1&&self.subnetwork_id.0[1..]==[0;19]}fn storage_mass(&self)->u64{self.storage}}
struct Block{transactions:Vec<Transaction>}
struct MassCalculator{mass_per_tx_byte:u64,mass_per_script_pub_key_byte:u64}
#[derive(Copy,Clone)]struct BlockMassLimits{compute:u64,transient:u64,storage:u64}
#[derive(Copy,Clone)]struct BlockLaneLimits{lanes_per_block:usize,gas_per_lane:u64}
struct BlockBodyProcessor{block_mass_limits:BlockMassLimits,block_lane_limits:BlockLaneLimits,mass_calculator:MassCalculator}
#[derive(Debug)]enum RuleError{ExceedsComputeMassLimit(u64,u64),ExceedsTransientMassLimit(u64,u64),ExceedsStorageMassLimit(u64,u64),ExceedsLanesPerBlockLimit(usize,usize),ExceedsGasPerLaneLimit(SubnetworkId,u64,u64)}
type BlockProcessResult<T>=Result<T,RuleError>;
MASS_IMPL
#[derive(Copy,Clone)]struct TxEncodingFlags(u8);
impl TxEncodingFlags{const FULL:Self=Self(0);const EXCLUDE_SIGNATURE_SCRIPT:Self=Self(1<<0);const EXCLUDE_MASS_COMMIT:Self=Self(1<<1);const EXCLUDE_PAYLOAD:Self=Self(1<<2);fn contains(self,o:Self)->bool{self.0&o.0==o.0}}
impl std::ops::BitOr for TxEncodingFlags{type Output=Self;fn bitor(self,o:Self)->Self{Self(self.0|o.0)}}
trait HasherBase {fn update<A:AsRef<[u8]>>(&mut self,data:A)->&mut Self;}
type BlueWorkType=u64;
WRITER_IMPL
fn hex(v:&[u8])->String{v.iter().map(|x|format!("{x:02x}")).collect()}
fn dehex(s:&str)->Vec<u8>{s.as_bytes().chunks_exact(2).map(|c|u8::from_str_radix(std::str::from_utf8(c).unwrap(),16).unwrap()).collect()}
type In=(String,u32,String,u64,u8,u16);
type Out=(u64,u16,String,Option<(u16,String)>);
fn mk(v:u16,sub:&str,g:u64,lock:u64,payload:&str,storage:u64,ins:Vec<In>,outs:Vec<Out>)->Transaction{
 let inputs=ins.into_iter().map(|(id,idx,w,seq,s,b)|TransactionInput{previous_outpoint:TransactionOutpoint{transaction_id:dehex(&id).try_into().unwrap(),index:idx},signature_script:dehex(&w),sequence:seq,compute_commit:if v==0{ComputeCommit::SigopCount(SigopCount(s))}else{ComputeCommit::ComputeBudget(ComputeBudget(b))}}).collect();
 let outputs=outs.into_iter().map(|(value,version,script,cov)|TransactionOutput{value,script_public_key:ScriptPublicKey{version,script:dehex(&script)},covenant:cov.map(|(a,id)|CovenantBinding{authorizing_input:a,covenant_id:dehex(&id).try_into().unwrap()})}).collect();
 Transaction{version:v,subnetwork_id:SubnetworkId(dehex(sub).try_into().unwrap()),gas:g,lock_time:lock,payload:dehex(payload),storage,inputs,outputs}
}
fn run(name:&str,txs:Vec<Transaction>,l:[u64;5]){
 let p=Arc::new(BlockBodyProcessor{block_mass_limits:BlockMassLimits{compute:l[0],transient:l[1],storage:l[2]},block_lane_limits:BlockLaneLimits{lanes_per_block:l[3] as usize,gas_per_lane:l[4]},mass_calculator:MassCalculator{mass_per_tx_byte:1,mass_per_script_pub_key_byte:10}});
 let r=p.check_block_mass(&Block{transactions:txs});
 let s=match r{
  Ok(m)=>format!("OK|{}|{}|{}",m.non_contextual.compute_mass,m.non_contextual.transient_mass,m.contextual.storage_mass),
  Err(RuleError::ExceedsComputeMassLimit(a,b))=>format!("COMPUTE|{a}|{b}"),
  Err(RuleError::ExceedsTransientMassLimit(a,b))=>format!("TRANSIENT|{a}|{b}"),
  Err(RuleError::ExceedsStorageMassLimit(a,b))=>format!("STORAGE|{a}|{b}"),
  Err(RuleError::ExceedsLanesPerBlockLimit(a,b))=>format!("LANES|{a}|{b}"),
  Err(RuleError::ExceedsGasPerLaneLimit(s,a,b))=>format!("GAS|{a}|{b}|{}",hex(&s.0))
 };println!("{name}|{s}");
}
fn preimages(name:&str,tx:Transaction,full:&str,rest:&str){
 let mut a=PreimageHasher{buff:vec![]};write_transaction(&mut a,&tx,TxEncodingFlags::FULL);
 assert_eq!(hex(&a.buff),full);
 let mut b=PreimageHasher{buff:vec![]};
 if tx.version==0{write_transaction_v0_for_transaction_id(&mut b,&tx)}else{write_rest_preimage(&mut b,&tx)}
 assert_eq!(hex(&b.buff),rest);
 println!("{name}|FULL_REST_OK");
}
fn main(){CASES}
'''
for k,v in {'CONST_LINES':'\n'.join(constants),'COMMIT_IMPL':commit,'MASS_IMPL':m,'WRITER_IMPL':w}.items():
 assert src.count(k)==1;src=src.replace(k,v)
d=json.loads((H/'oracle.json').read_text());lines=[];expected=[]
def quote(x):return json.dumps(x)
def txexpr(t):
 ins='vec!['+','.join('('+quote(i['previousOutpoint']['transactionId'])+'.into(),'+str(i['previousOutpoint']['index'])+'u32,'+quote(i['signatureScript'])+'.into(),'+str(i['sequence'])+'u64,'+str(i['sigOpCount'])+'u8,'+str(i['computeBudget'])+'u16)' for i in t['inputs'])+']'
 outs=[]
 for o in t['outputs']:
  raw=bytes.fromhex(o['scriptPublicKey']);c=o['covenant']
  cov='None' if c is None else 'Some(('+str(c['authorizingInput'])+'u16,'+quote(c['covenantId'])+'.into()))'
  outs.append('('+str(o['value'])+'u64,'+str(int.from_bytes(raw[:2],'little'))+'u16,'+quote(raw[2:].hex())+'.into(),'+cov+')')
 return 'mk('+str(t['version'])+'u16,'+quote(t['subnetworkId'])+','+str(t['gas'])+'u64,'+str(t['lockTime'])+'u64,'+quote(t['payload'])+','+str(t['storageMass'])+'u64,'+ins+',vec!['+','.join(outs)+'])'
for c in d['cases']:
 if not c['mass_case']:continue
 lines.append('run('+quote(c['name'])+',vec!['+','.join(txexpr(t) for t in c['txs'])+'],['+','.join(str(x)+'u64' for x in c['limits'])+']);')
 e=c['expected'];s=f'{c["name"]}|{e["status"]}|{e["a"]}|{e["b"]}'
 if e['status']=='OK':s+='|'+str(e['c'])
 elif e['status']=='GAS':s+='|'+e['lane']
 expected.append(s)
# Reuse independent verified generator in check-only mode, not changing files.
old=sys.argv[:];sys.argv=['generate.py','--check'];p=runpy.run_path(str(H/'generate.py'),run_name='canonical_oracle');sys.argv=old;canon=p['canon']
seen={}
for c in d['cases']:
 for t in c['txs']:
  full=canon(t);rest=canon(t,False)
  if full in seen:continue
  name='preimage-'+str(len(seen));seen[full]=name
  lines.append('preimages('+quote(name)+','+txexpr(t)+','+quote(full.hex())+','+quote(rest.hex())+');')
  expected.append(name+'|FULL_REST_OK')
src=src.replace('CASES','\n'.join(lines))
out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True);p=out/'reference.rs';p.write_text(src)
subprocess.run([os.environ['RUSTC'],'--edition=2021','-Awarnings',str(p),'-O','-o',str(out/'reference')],check=True)
actual=subprocess.check_output([str(out/'reference')],text=True).splitlines();assert actual==expected,(actual,expected)
receipt=dict(reference_pins=pins,compiled_exact=['check_block_mass','calc_non_contextual_masses','transaction estimated serialized sizes','ComputeCommit selected accessors/version helpers','write_transaction/write_input/write_output/write_outpoint/write_rest_preimage','HasherExtensions and PreimageHasher'],adapter=['typed transaction/SubnetworkId/Commit containers and original flag bits; no full Rust node','canonical full/rest bytes exact separately from independent BLAKE2b/BLAKE3 Merkle/identity oracle'],mass_lane_cases=sum(c['mass_case']for c in d['cases']),unique_original_writer_cases=len(seen),outputs=actual)
t=json.dumps(receipt,indent=2,sort_keys=True)+'\n'
if '--check' in sys.argv:assert(H/'rust-receipt.json').read_text()==t
else:(H/'rust-receipt.json').write_text(t)
print('Rust exact original body mass/writer checks',len(actual))
