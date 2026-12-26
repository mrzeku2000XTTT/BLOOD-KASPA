"""Compile exact original SDK wallet and consensus mass/size methods,
using public synthetic length descriptors. Original SDK's internal clone
pads empty scripts with zero bytes solely for sizing; no real signing."""
import hashlib,json,sys,os,subprocess
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parents[1]
pins={'wallet/core/src/tx/mass.rs':'c7e839b2d8f72ce32f9bd07d878a21f50859e87527c9a6d9aa12c2f7466b3008',
'consensus/core/src/mass/mod.rs':'044a6922ac8b3638ef720e90228323c578cad3a7236537513da8a9a423452718',
'consensus/core/src/mass/units.rs':'5880e8edea9d193989cad7bb6d1497f05f504b8748713b2aefb78fc327e31098',
'consensus/core/src/tx.rs':'23a2a831a1670505927bf660ac12d8bd76d240903bce5605fb0dc8454237c695',
'consensus/core/src/tx/script_public_key.rs':'4c535653d5af61eba0ebe84311e2e5b651db245fcecb9503bd215f9e22775b6f',
'consensus/core/src/constants.rs':'e972b0582b2e40566cb0fc1140da7cd7de88d681104a0b6b63d7a5b2e06d3a2e',
'consensus/core/src/subnets.rs':'c85de4ac1ff9bc4d5cb6129c89fb10da2391f804b71509160439c5455b6d19c6',
'crypto/hashes/src/lib.rs':'e4105fddf80926de1b985f1a2d1749a251ae001ed3f7041e02987e2f96773696'}
def read(p):
 a=(R/p).read_bytes();assert hashlib.sha256(a).hexdigest()==pins[p],p;return a.decode()
def bal(s,start):
 i=s.index(start);k=s.index('{',i);d=1;j=k+1
 while d:d+=(s[j]=='{')-(s[j]=='}');j+=1
 return s[i:j]
sdk=read('wallet/core/src/tx/mass.rs');m=read('consensus/core/src/mass/mod.rs');u=read('consensus/core/src/mass/units.rs');t=read('consensus/core/src/tx.rs')
const=[]
for p,names in [('wallet/core/src/tx/mass.rs',['SIGNATURE_SIZE','MINIMUM_RELAY_TRANSACTION_FEE_PER_KG','MINIMUM_RELAY_TRANSACTION_FEE_PER_GRAM','MAXIMUM_STANDARD_TRANSACTION_MASS','STANDARD_OUTPUT_SIZE_PLUS_MINIMUM_INPUT_SIZE','STANDARD_OUTPUT_SIZE_PLUS_MINIMUM_INPUT_SIZE_3X']),('consensus/core/src/constants.rs',['SOMPI_PER_KASPA','MAX_SOMPI','TRANSIENT_BYTE_TO_MASS_FACTOR']),('consensus/core/src/mass/units.rs',['GRAMS_PER_COMPUTE_BUDGET_UNIT','GRAMS_PER_SIGOP_COUNT_UNIT']),('consensus/core/src/tx/script_public_key.rs',['SCRIPT_VECTOR_SIZE']),('consensus/core/src/subnets.rs',['SUBNETWORK_ID_SIZE']),('crypto/hashes/src/lib.rs',['HASH_SIZE'])]:
 s=read(p)
 for n in names:const.append(next(l for l in s.splitlines() if ('const '+n+':') in l and not l.lstrip().startswith('//')))
sizes='\n'.join(bal(m,n) for n in ['pub fn transaction_estimated_serialized_size','pub fn transaction_input_estimated_serialized_size','const fn outpoint_estimated_serialized_size','pub fn transaction_output_estimated_serialized_size'])
storage='\n'.join(bal(m,n) for n in ['pub fn utxo_plurality','pub trait UtxoPlurality','impl UtxoPlurality for UtxoEntry','impl UtxoPlurality for TransactionOutput','pub struct UtxoCell','impl UtxoCell','impl From<&UtxoEntry> for UtxoCell','impl From<&TransactionOutput> for UtxoCell','pub fn calc_storage_mass'])
normal='\n'.join(bal(m,n) for n in ['impl NonContextualMasses','impl core::ops::Add for NonContextualMasses','impl ContextualMasses','impl MassCofactors','impl Mass {'])
sdk_funcs='\n'.join(bal(sdk,n) for n in ['pub fn calc_minimum_required_transaction_relay_fee','pub fn is_transaction_output_dust','pub const fn blank_transaction_serialized_byte_size','pub const fn transaction_standard_output_serialized_byte_size'])
methods=['pub(crate) fn blank_transaction_non_contextual_masses','pub(crate) fn calc_non_contextual_masses_for_payload','pub(crate) fn calc_non_contextual_masses_for_client_transaction_outputs','pub(crate) fn calc_non_contextual_masses_for_client_transaction_output(','pub(crate) fn calc_non_contextual_masses_for_client_transaction_input','pub(crate) fn calc_standard_non_contextual_mass','pub(crate) fn calc_standard_mass_for_parts','pub fn calc_minimum_transaction_fee_from_mass','pub fn calc_standard_mass','pub fn calc_minimum_relay_fee(','pub(crate) fn calc_minimum_relay_fee_with_additional_mass','pub(crate) fn calc_unsigned_consensus_transaction_masses','pub fn calc_storage_mass_for_transaction_parts','pub fn calc_storage_mass_output_harmonic(','pub fn calc_storage_mass_input_mean_arithmetic','pub fn calc_storage_mass(&self']
wallet='\n'.join(bal(sdk,n) for n in methods)
# The original SDK aliases consensus calc_storage_mass, not a different formula.
wallet=wallet.replace('consensus_calc_storage_mass(', 'calc_storage_mass(')
commits='#[derive(Clone,Copy)]'+bal(t,'pub enum ComputeCommit')+'\nimpl ComputeCommit{'+ '\n'.join(bal(t,n) for n in ['pub fn sig_op_count','pub fn compute_budget','pub fn version_expects_compute_budget_field'])+'}'
unitimpl='\n'.join(bal(u,n) for n in ['impl SigopCount','impl ComputeBudget','impl From<SigopCount> for u8','impl From<ComputeBudget> for u16','impl Gram {'])
# Use only actual to_grams/value methods and their primitive From methods;
# omit the unrelated ComputeBudget checked-covering script function.
cb=bal(u,'impl ComputeBudget');unitimpl=unitimpl.replace(cb,'impl ComputeBudget{'+bal(cb,'pub const fn value')+bal(cb,'pub const fn to_grams')+'}')
src=r'''
#![allow(dead_code,private_interfaces,unused_variables)]
CONST
#[derive(Clone,Copy)]struct SigopCount(u8);
#[derive(Clone,Copy)]struct ComputeBudget(u16);
struct Gram(u64);
UNITS_IMPL
COMMITS
#[derive(Clone)]struct ScriptPublicKey(Vec<u8>);impl ScriptPublicKey{fn script(&self)->&[u8]{&self.0}}
#[derive(Clone)]struct TransactionInput{signature_script:Vec<u8>,compute_commit:ComputeCommit}
#[derive(Clone)]struct TransactionOutput{value:u64,script_public_key:ScriptPublicKey,covenant:Option<()>}
#[derive(Clone)]struct UtxoEntry{amount:u64,script_public_key:ScriptPublicKey,covenant_id:Option<()>}
type UtxoEntryReference=UtxoEntry;
#[derive(Clone)]struct Transaction{version:u16,inputs:Vec<TransactionInput>,outputs:Vec<TransactionOutput>,payload:Vec<u8>}
impl Transaction{fn is_coinbase(&self)->bool{false} fn finalize(&mut self){/* SDK hash finalization irrelevant to lengths; no signer */}}
#[derive(Clone,Copy)]struct NonContextualMasses{compute_mass:u64,transient_mass:u64}
#[derive(Clone,Copy)]struct ContextualMasses{storage_mass:u64}
#[derive(Clone,Copy)]struct Mass{non_contextual:NonContextualMasses,contextual:ContextualMasses}
#[derive(Clone,Copy)]struct MassCofactors{storage:f64,transient:f64,reference:u64}
struct BlockMassLimits{compute:u64,storage:u64,transient:u64}
SIZES
STORAGE
NORMAL
struct ConsensusMassCalculator{mass_per_tx_byte:u64,mass_per_script_pub_key_byte:u64,storage_mass_parameter:u64}
impl ConsensusMassCalculator{
 CONSENSUS_NEW
 CONSENSUS_NONCTX
}
use transaction_input_estimated_serialized_size as transaction_input_serialized_byte_size;
use transaction_output_estimated_serialized_size as transaction_output_serialized_byte_size;
SDK_FUNCS
#[derive(Debug)]enum Error{MassCalculationError}
type Result<T>=std::result::Result<T,Error>;
struct MassCalculator{compute_mass_per_byte:u64,mass_per_script_pub_key_byte:u64,storage_mass_parameter:u64,mempool_mass_cofactors:MassCofactors}
impl MassCalculator{WALLET}
type In=(usize,u16,u64,usize,bool);
type Out=(u64,usize,bool);
fn run(name:&str,v:u16,ins:&[In],outs:&[Out],payload:usize,minsig:u16,extra:u64){
 let tx=Transaction{version:v,inputs:ins.iter().map(|x|TransactionInput{signature_script:vec![0;x.0],compute_commit:if v==0{ComputeCommit::SigopCount(SigopCount(x.1 as u8))}else{ComputeCommit::ComputeBudget(ComputeBudget(x.1))}}).collect(),outputs:outs.iter().map(|x|TransactionOutput{value:x.0,script_public_key:ScriptPublicKey(vec![0;x.1]),covenant:x.2.then_some(())}).collect(),payload:vec![0;payload]};
 let utxos:Vec<_>=ins.iter().map(|x|UtxoEntry{amount:x.2,script_public_key:ScriptPublicKey(vec![0;x.3]),covenant_id:x.4.then_some(())}).collect();
 let w=MassCalculator{compute_mass_per_byte:1,mass_per_script_pub_key_byte:10,storage_mass_parameter:1000000000000,mempool_mass_cofactors:MassCofactors::new(&BlockMassLimits{compute:500000,storage:500000,transient:1000000})};
 let full=w.calc_unsigned_consensus_transaction_masses(&tx,&utxos,minsig).unwrap();
 let mut inc=w.blank_transaction_non_contextual_masses()+w.calc_non_contextual_masses_for_payload(payload)+w.calc_non_contextual_masses_for_client_transaction_outputs(&tx.outputs);
 for x in &tx.inputs{inc=inc+w.calc_non_contextual_masses_for_client_transaction_input(x,v,minsig)}
 let approx=w.calc_storage_mass(w.calc_storage_mass_output_harmonic(&tx.outputs).unwrap(),utxos.iter().map(|x|x.amount).sum(),ins.len() as u64);
 let relay=full.non_contextual.normalized_max(&w.mempool_mass_cofactors)+extra;
 let fee=w.calc_minimum_relay_fee_with_additional_mass(&full,extra);
 let dust=tx.outputs.iter().map(is_transaction_output_dust).map(|x|if x{'1'}else{'0'}).collect::<String>();
 let a=full.non_contextual;let b=inc;
 let vals=[ins.iter().filter(|x|x.0==0).count() as u64,SIGNATURE_SIZE*minsig.max(1) as u64,a.transient_mass/4,a.compute_mass,a.transient_mass,b.transient_mass/4,b.compute_mass,b.transient_mass,full.contextual.storage_mass,approx,w.calc_standard_mass(&full),relay,fee];
 println!("{name}|{}|{dust}",vals.iter().map(|x|x.to_string()).collect::<Vec<_>>().join("|"));
}
fn main(){CASES}
'''
for k,a in [('CONST','\n'.join(const)),('UNITS_IMPL',unitimpl),('COMMITS',commits),('SIZES',sizes),('STORAGE',storage),('NORMAL',normal),('CONSENSUS_NEW',bal(m,'pub fn new(mass_per_tx_byte:')),('CONSENSUS_NONCTX',bal(m,'pub fn calc_non_contextual_masses')),('SDK_FUNCS',sdk_funcs),('WALLET',wallet)]:
 assert src.count(k)==1,(k,src.count(k));src=src.replace(k,a)
# Exact UtxoCell derive Copy required by source iterator; omitted unrelated derives.
src=src.replace('pub struct UtxoCell {','#[derive(Clone,Copy)]\npub struct UtxoCell {')
d=json.loads((H/'oracle.json').read_text())
calls=[];expected=[];b=lambda x:str(x).lower()
for c in d['cases']:
 ins=','.join(f'({x["witness"]},{x["commit"]},{x["amount"]}u64,{x["script"]},{b(x["cov"])})' for x in c['inputs'])
 outs=','.join(f'({x["value"]}u64,{x["script"]},{b(x["cov"])})' for x in c['outputs'])
 calls.append(f'run("{c["name"]}",{c["version"]},&[{ins}],&[{outs}],{c["payload"]},{c["minsig"]},{c["extra"]}u64);')
 r=c['result'];vals=[r['filled'],r['padding'],*r['full'],*r['incremental'],r['storage'],r['approx'],r['standard'],r['relay'],r['fee']]
 expected.append(c['name']+'|'+'|'.join(map(str,vals))+'|'+''.join('1' if x else '0' for x in r['dust']))
src=src.replace('CASES','\n'.join(calls))
out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True);p=out/'reference.rs';p.write_text(src)
subprocess.run([os.environ['RUSTC'],'--edition=2021','--cfg','feature="std"','-Awarnings',str(p),'-O','-o',str(out/'reference')],check=True)
actual=subprocess.check_output([str(out/'reference')],text=True).splitlines();assert actual==expected,(actual,expected)
v=dict(compiled_exact=['original SDK clone-and-pad unsigned consensus transaction masses','original incremental blank/payload/input/output noncontextual methods','original wallet storage exact and legacy generator approximate methods','original SDK relay fee and dust','original consensus estimated size, commit conversions, noncontextual, storage/plurality and normalized Mass methods'],reference_pins=pins,adapter=['typed synthetic lengths and referenced amount/covenant flags; original clone fills empty scripts only for size; finalization is no-op because hash irrelevant to mass','no key material, signing, transaction submission, wallet accounts or actual chain'],outputs=actual)
s=json.dumps(v,indent=2,sort_keys=True)+'\n'
if '--check' in sys.argv:assert(H/'rust-receipt.json').read_text()==s
else:(H/'rust-receipt.json').write_text(s)
print('original SDK and consensus exact versioned mass case comparisons',len(actual))
