#!/usr/bin/env python3
"""Actual pinned Rust canonical v1 covenant transaction/source and lane oracle."""
import argparse,hashlib,json,os,re,runpy,shutil,subprocess,tempfile
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--upstream',type=Path,required=True);p.add_argument('--native',action='store_true');a=p.parse_args()
D=Path(__file__).resolve().parent;B=D.parent;H=lambda b:hashlib.sha256(b).hexdigest();arr=lambda b:'['+','.join(map(str,b))+']';hexbytes=bytes.fromhex
def pin(p,h):b=p.read_bytes();assert H(b)==h,(p,H(b));return b
def src(rel,h):
 f=a.upstream/rel;b=pin(f,h);assert subprocess.check_output(['git','-C',str(a.upstream),'show','2607c4629fe3eddad4e957247c6955358fc96e04:'+rel])==b;return b.decode()
def meth(s,n):
 m=re.search(r'fn '+n+r'(?:<[^\n]*?>)?\(',s);assert m,n
 at=s.index('{',m.start())+1;depth=1
 while depth:depth+=(s[at]=='{')-(s[at]=='}');at+=1
 return s[m.start():at]
txsrc=src('consensus/core/src/hashing/tx.rs','b89996b5393a526dd4e1b8b7aeaee4f4dbad515252d9e12b6e2d288a7d8f6d4d')
txcore=src('consensus/core/src/tx.rs','23a2a831a1670505927bf660ac12d8bd76d240903bce5605fb0dc8454237c695')
seq=src('consensus/seq-commit/src/hashing.rs','e69eb032711b40df1f4524c3a2d165c821beedf92a689a4762e2c80ce192c46b')
merkle=src('crypto/merkle/src/lib.rs','b426e604708756a1077c0bbfe24a5f3e985dec0d897335eee06de5f28ad6ae7c')
hashers=src('crypto/hashes/src/hashers.rs','752f6e6353b1316732e3141c8ac8a92094be70314e47ea83bb6dd68d5ca951c5')
ext=src('consensus/core/src/hashing/mod.rs','06753f6981ab9b0d2a26598ca43e6599886a70fed75f767cb559b66b7bbcf213')
mass=src('consensus/core/src/mass/mod.rs','044a6922ac8b3638ef720e90228323c578cad3a7236537513da8a9a423452718')
units=src('consensus/core/src/mass/units.rs','5880e8edea9d193989cad7bb6d1497f05f504b8748713b2aefb78fc327e31098')
body=src('consensus/src/pipeline/body_processor/body_validation_in_isolation.rs','d8278a4e88859717eb369dc77eda66018ccb40d7530793db779e9745ca5ca218')
virt=src('consensus/src/pipeline/virtual_processor/utxo_validation.rs','dc018541a13ddf7f06eaae96d6f427eff57d3ab63302cfab3fc5bbbcd8bcd2a0')
assert 'activity_leaf(&accepted_tx.transaction_id, tx.version, global_merge_idx)' in virt and 'let lane_id: [u8; 20] = *tx.subnetwork_id.as_bytes();' in virt
# Hash primitive adapters in the oracle use independent Python hashlib and
# previously pinned one-chunk BLAKE3, not the Blood implementation under test.
primitive=pin(B/'transaction-codec/fixtures/blake3_fixture.py','5e3decca19ed68fad817c1ebcaeef67910b4949ee800b6e3d3ee9b5d2e1a58c6').decode()
rust='''#![allow(dead_code,private_interfaces,private_bounds,unused_mut)]
use std::{io::Write,process::{Command,Stdio},ops::BitOr,collections::{HashMap,HashSet,hash_map::Entry},sync::Arc};
#[derive(Clone,Copy,Debug,Eq,PartialEq,Hash)]struct Hash([u8;32]);impl AsRef<[u8]> for Hash{fn as_ref(&self)->&[u8]{&self.0}}
impl Hash{const fn from_bytes(b:[u8;32])->Self{Self(b)}}
const ZERO_HASH:Hash=Hash([0;32]);const HASH_SIZE:usize=32;const SUBNETWORK_ID_SIZE:usize=20;const TRANSIENT_BYTE_TO_MASS_FACTOR:u64=4;
type BlueWorkType=u64;type TransactionId=Hash;type LaneId=[u8;20];type SubnetworkId=[u8;20];
fn hex(b:&[u8])->String{b.iter().map(|x|format!("{x:02x}")).collect()}
fn unhex(s:&str)->Vec<u8>{s.as_bytes().chunks(2).map(|x|u8::from_str_radix(std::str::from_utf8(x).unwrap(),16).unwrap()).collect()}
fn digest(domain:&str,b:&[u8],kind:&str)->Hash{
 let mut c=Command::new("python3").args(["crypt.py",kind,domain]).stdin(Stdio::piped()).stdout(Stdio::piped()).spawn().unwrap();c.stdin.take().unwrap().write_all(b).unwrap();let out=c.wait_with_output().unwrap();assert!(out.status.success());Hash(out.stdout.try_into().unwrap())
}
trait HasherBase{fn update<A:AsRef<[u8]>>(&mut self,d:A)->&mut Self;}
trait Hasher:HasherBase+Clone+Default{fn finalize(self)->Hash;fn hash<A:AsRef<[u8]>>(d:A)->Hash{let mut h=Self::default();h.update(d);h.finalize()}}
macro_rules! hashers{($($name:ident,$kind:literal,$domain:literal);*)=>{$(
#[derive(Clone,Default)]struct $name(Vec<u8>);impl $name{fn new()->Self{Self::default()}}
impl HasherBase for $name{fn update<A:AsRef<[u8]>>(&mut self,d:A)->&mut Self{self.0.extend_from_slice(d.as_ref());self}}
impl Hasher for $name{fn finalize(self)->Hash{digest($domain,&self.0,$kind)}}
)*}}
hashers!(TransactionHash,"b2","TransactionHash";TransactionID,"b2","TransactionID";MerkleBranchHash,"b2","MerkleBranchHash";PayloadDigest,"b3","PayloadDigest";TransactionRest,"b3","TransactionRest";TransactionV1Id,"b3","TransactionV1Id";SeqCommitLaneKey,"b3","SeqCommitLaneKey";SeqCommitActivityLeaf,"b3","SeqCommitActivityLeaf";SeqCommitMerkleBranch,"b3","SeqCommitmentMerkleBranchHash");
mod kaspa_hashes{pub(super) use super::{TransactionHash,TransactionID,TransactionRest,TransactionV1Id};}
#[derive(Clone,Copy)]struct TxEncodingFlags(u8);
impl TxEncodingFlags{const FULL:Self=Self(0);const EXCLUDE_SIGNATURE_SCRIPT:Self=Self(1);const EXCLUDE_MASS_COMMIT:Self=Self(2);const EXCLUDE_PAYLOAD:Self=Self(4);fn contains(self,b:Self)->bool{self.0&b.0==b.0}}
impl BitOr for TxEncodingFlags{type Output=Self;fn bitor(self,b:Self)->Self{Self(self.0|b.0)}}
struct PreimageHasher{buff:Vec<u8>}impl HasherBase for PreimageHasher{fn update<A:AsRef<[u8]>>(&mut self,d:A)->&mut Self{self.buff.extend_from_slice(d.as_ref());self}}
#[derive(Clone,Copy)]enum ComputeCommit{SigopCount(u8),ComputeBudget(u16)}
impl ComputeCommit{COMMIT_METHODS}
#[derive(Clone,Copy)]struct ScriptUnits(u64);impl ScriptUnits{fn saturating_add(self,x:Self)->Self{Self(self.0.saturating_add(x.0))}}
impl From<ComputeCommit> for ScriptUnits{fn from(c:ComputeCommit)->Self{Self(match c{ComputeCommit::SigopCount(n)=>n as u64*SCRIPT_UNITS_PER_SIGOP_COUNT_UNIT,ComputeCommit::ComputeBudget(n)=>n as u64*SCRIPT_UNITS_PER_COMPUTE_BUDGET_UNIT})}}
#[derive(Clone,Copy,Debug,Eq,PartialEq,Hash)]struct TransactionOutpoint{transaction_id:Hash,index:u32}
struct TransactionInput{previous_outpoint:TransactionOutpoint,signature_script:Vec<u8>,sequence:u64,compute_commit:ComputeCommit}
struct ScriptPublicKey(u16,Vec<u8>);impl ScriptPublicKey{fn version(&self)->u16{self.0}fn script(&self)->&[u8]{&self.1}}
struct Covenant{authorizing_input:u16,covenant_id:Hash}
struct TransactionOutput{value:u64,script_public_key:ScriptPublicKey,covenant:Option<Covenant>}
struct Transaction{version:u16,inputs:Vec<TransactionInput>,outputs:Vec<TransactionOutput>,lock_time:u64,subnetwork_id:SubnetworkId,gas:u64,payload:Vec<u8>,storage_mass:u64}
impl Transaction{fn storage_mass(&self)->u64{self.storage_mass}fn id(&self)->Hash{id(self)}fn is_coinbase(&self)->bool{self.subnetwork_id[0]==1&&self.subnetwork_id[1..].iter().all(|x|*x==0)}}
struct NonContextualMasses{compute_mass:u64,transient_mass:u64}impl NonContextualMasses{fn new(compute_mass:u64,transient_mass:u64)->Self{Self{compute_mass,transient_mass}}}
struct ContextualMasses(u64);impl ContextualMasses{fn new(x:u64)->Self{Self(x)}}
struct Mass(NonContextualMasses,ContextualMasses);impl Mass{fn new(n:NonContextualMasses,c:ContextualMasses)->Self{Self(n,c)}}
struct MassCalculator{mass_per_tx_byte:u64,mass_per_script_pub_key_byte:u64}
struct Block{transactions:Vec<Transaction>}
#[derive(Copy,Clone)]struct BlockMassLimits{compute:u64,transient:u64,storage:u64}
struct BlockLaneLimits{lanes_per_block:usize,gas_per_lane:u64}
struct BlockBodyProcessor{block_mass_limits:BlockMassLimits,block_lane_limits:BlockLaneLimits,mass_calculator:MassCalculator}
#[derive(Debug)]enum RuleError{ExceedsComputeMassLimit(u64,u64),ExceedsTransientMassLimit(u64,u64),ExceedsStorageMassLimit(u64,u64),ExceedsLanesPerBlockLimit(usize,usize),ExceedsGasPerLaneLimit(SubnetworkId,u64,u64),DuplicateTransactions(Hash),DoubleSpendInSameBlock(TransactionOutpoint),ChainedTransaction(TransactionOutpoint)}
type BlockProcessResult<T>=Result<T,RuleError>;
'''
for n,t in [('TransactionHash','TransactionHash'),('TransactionID','TransactionID'),('MerkleBranchHash','MerkleBranchHash'),('PayloadDigest','PayloadDigest'),('TransactionRest','TransactionRest'),('TransactionV1Id','TransactionV1Id'),('SeqCommitLaneKey','SeqCommitLaneKey'),('SeqCommitActivityLeaf','SeqCommitActivityLeaf'),('SeqCommitMerkleBranch','SeqCommitmentMerkleBranchHash')]:assert f'struct {n} => b"{t}"' in hashers
rust=rust.replace('COMMIT_METHODS','\n'.join(meth(txcore,n)for n in ['sig_op_count','compute_budget','version_expects_compute_budget_field','version_expects_sig_op_count_field','allowed_script_units']))
rust+=ext[ext.index('pub trait HasherExtensions'):]+'\n'
rust+='\n'.join(x for x in units.splitlines()if x.startswith('pub const ')and 'fn 'not in x)+'\n'+meth(units,'free_script_units_per_input')+'\n'
rust+=re.search(r'const ZERO_PAYLOAD_DIGEST: Hash = Hash::from_bytes\(\[.*?\]\);',txsrc,re.S)[0]+'\n'
rust+='\n'.join(meth(txsrc,n)for n in ('hash','id','id_v0','write_transaction_v0_for_transaction_id','write_transaction','write_input','write_outpoint','write_output','v1_rest_digest','id_v1','payload_digest','write_rest_preimage'))+'\n'
rust+='\n'.join(meth(seq,n)for n in ['lane_key','activity_leaf','activity_digest_lane'])+'\n'
rust+='\n'.join(meth(merkle,n)for n in ['calc_merkle_root','merkle_hash_with_hasher','calc_merkle_root_with_hasher','cold_path_empty'])+'\n'
rust+='\n'.join(meth(mass,n)for n in ['transaction_estimated_serialized_size','transaction_input_estimated_serialized_size','outpoint_estimated_serialized_size','transaction_output_estimated_serialized_size'])+'\nimpl MassCalculator{'+meth(mass,'calc_non_contextual_masses')+'}\n'
rust+='impl BlockBodyProcessor{'+''.join(meth(body,n)for n in ['check_block_mass','check_duplicate_transactions','check_block_double_spends','check_no_chained_transactions'])+'}\n'
# Convert public canonical captures into typed oracle fixtures, independently
# parsing their bytes rather than treating the existing codec as an oracle.
def decode(b):
 p=0
 def take(n):
  nonlocal p
  assert 0<=n<=len(b)-p;v=b[p:p+n];p+=n;return v
 def n(w=8):return int.from_bytes(take(w),'little')
 def var():return take(n())
 v=n(2);assert v in (0,1);ins=[]
 for i in range(n()):
  id=take(32);ix=n(4);s=var();k=n(1)if v==0 else 0;seq=n();k=n(2)if v==1 else k
  ins.append([id,ix,s,seq,k])
 outs=[]
 for i in range(n()):
  val=n();ver=n(2);s=var();c=None
  if v==1:
   mark=n(1);assert mark in (0,1)
   if mark:c=[n(2),take(32)]
  outs.append([val,ver,s,c])
 lock=n();lane=take(20);gas=n();payload=var();m=n()if v==1 or p<len(b)else 0
 assert p==len(b)
 return dict(v=v,ins=ins,outs=outs,lock=lock,lane=lane,gas=gas,payload=payload,m=m)
def rs(t):
 ins=','.join(f'TransactionInput{{previous_outpoint:TransactionOutpoint{{transaction_id:Hash({arr(id)}),index:{i}}},signature_script:vec!{arr(s)},sequence:{q},compute_commit:ComputeCommit::{"SigopCount"if t["v"]==0 else"ComputeBudget"}({k})}}'for id,i,s,q,k in t['ins'])
 outs=','.join('TransactionOutput{value:'+str(val)+',script_public_key:ScriptPublicKey('+str(v)+',vec!'+arr(s)+'),covenant:'+('None'if c is None else f'Some(Covenant{{authorizing_input:{c[0]},covenant_id:Hash({arr(c[1])})}})')+'}'for val,v,s,c in t['outs'])
 return f'Transaction{{version:{t["v"]},inputs:vec![{ins}],outputs:vec![{outs}],lock_time:{t["lock"]},subnetwork_id:{arr(t["lane"])},gas:{t["gas"]},payload:vec!{arr(t["payload"])},storage_mass:{t["m"]}}}'
def txb(t):
 ins=','.join(f'kaspa.validation.Input{{transaction_id:{arr(id)},index:{i},signature_script:{arr(s)},sequence:{q},commit:.{"Sigops"if t["v"]==0 else"Budget"}({k})}}'for id,i,s,q,k in t['ins'])
 outs=','.join('kaspa.validation.Output{value:'+str(val)+',script_version:'+str(v)+',script:'+arr(s)+',covenant:'+('.None'if c is None else f'.Some(kaspa.validation.Covenant{{authorizing_input:{c[0]},id:{arr(c[1])}}})')+'}'for val,v,s,c in t['outs'])
 return f'kaspa.validation.Tx{{version:{t["v"]},inputs:[{ins}],outputs:[{outs}],lock_time:{t["lock"]},subnet:{arr(t["lane"])},gas:{t["gas"]},payload:{arr(t["payload"])},storage_mass:{t["m"]}}}'
import copy
G=bytes([42])+bytes(31);lane=bytes([0,13])+bytes(18);other=bytes([1,7])+bytes(18);P=bytes([9,8,7])
def mk(start,payload=P,gas=123,subnet=lane):
 return dict(v=1,ins=[[bytes([i])*32,0,b'',0,3]for i in range(start,start+2)],outs=[[80000000,0,b'\x51',[i,G]]for i in range(2)],lock=0,lane=subnet,gas=gas,payload=payload,m=0)
base=mk(81);second=mk(83);changed=copy.deepcopy(base);changed['ins'][1][4]=4
witness=copy.deepcopy(base);witness['ins'][0][2]=b'\x51';wrongmass=copy.deepcopy(base);wrongmass['m']=1
payload=copy.deepcopy(base);payload['payload']=b'\x09\x07\x07'
gas=copy.deepcopy(base);gas['gas']=124
wronglane=copy.deepcopy(base);wronglane['lane']=other
auth=copy.deepcopy(base);auth['outs'][1][3][0]=0
gid=copy.deepcopy(base);gid['outs'][1][3][1]=bytes([43])+bytes(31)
nocov=copy.deepcopy(base);nocov['outs'][1][3]=None
huge=mk(81,gas=1000000001);agg0=mk(81,gas=600000000);agg1=mk(83,gas=600000000)
cur=json.loads(pin(B/'cli-replay/public-tn10-same-block/vectors.json','4aeef040618301b3c9c16afab79e003a67cd3f7403d900cb94beed3f09bf2f49'))[0]
orig=[hexbytes(x)for x in cur['tx_preimages']];actual=[decode(x)for x in orig];assert actual[0]['v']==1 and all(t['v']==0 for t in actual[1:])
cases=[base,second,changed,witness,wrongmass,payload,gas,wronglane,auth,gid,nocov,huge,agg0,agg1]+actual
bodycases=[[14,0,1],[14,2,1],[14,11],[14,12,13],[14,0,2],[14,4,1],list(range(14,14+len(actual)))]
# The duplicate-id body hits duplicate-id check first, before duplicate
# outpoints; the original source header is never constructed for synthetic data.
runs=['fn main(){let v=Arc::new(BlockBodyProcessor{block_mass_limits:BlockMassLimits{compute:500000,transient:1000000,storage:500000},block_lane_limits:BlockLaneLimits{lanes_per_block:50,gas_per_lane:1000000000},mass_calculator:MassCalculator{mass_per_tx_byte:1,mass_per_script_pub_key_byte:10}});']
for i,t in enumerate(cases):
 runs+=[f'let tx{i}={rs(t)};let t=&tx{i};let mut h=PreimageHasher{{buff:vec![]}};write_transaction(&mut h,t,TxEncodingFlags::FULL);let mut rest=PreimageHasher{{buff:vec![]}};if t.version==1{{write_rest_preimage(&mut rest,t)}}else{{write_transaction_v0_for_transaction_id(&mut rest,t)}};let pd=if t.version==1{{hex(&payload_digest(&t.payload).0)}}else{{"-".to_string()}};let rd=if t.version==1{{hex(&v1_rest_digest(t).0)}}else{{"-".to_string()}};println!("T {i} {{}} {{}} {{}} {{}} {{}} {{}} {{}} {{}} {{}}",hex(&h.buff),hex(&id(t).0),hex(&hash(t).0),hex(&rest.buff),hex(&lane_key(&t.subnetwork_id).0),hex(&activity_leaf(&id(t),t.version,1).0),hex(&activity_leaf(&id(t),t.version,2).0),pd,rd);']
for i,ls in enumerate(bodycases):
 runs+=[f'let b=Block{{transactions:vec![{",".join(rs(cases[x])for x in ls)}]}};let r=calc_merkle_root(b.transactions.iter().map(hash));let m=v.check_block_mass(&b);let result=match m{{Err(RuleError::ExceedsGasPerLaneLimit(..))=>"Gas".to_string(),Err(e)=>format!("{{e:?}}"),Ok(m)=>match v.check_duplicate_transactions(&b).and_then(|_|v.check_block_double_spends(&b)).and_then(|_|v.check_no_chained_transactions(&b)){{Ok(())=>format!("OK:{{}}:{{}}:{{}}",m.0.compute_mass,m.0.transient_mass,m.1.0),Err(RuleError::DuplicateTransactions(..))=>"Duplicate".into(),Err(e)=>format!("{{e:?}}")}}}};println!("B {i} {{}} {{}}",hex(&r.0),result);']
runs+=['println!("L {}",hex(&activity_digest_lane([activity_leaf(&id(&tx0),1,1),activity_leaf(&id(&tx1),1,2)].into_iter()).0));','}']
rust+='\n'.join(runs)
# Generate unchanged source overlays for prior contextual executor and body.
prev=B/'next-tn10-v1-covenant-continuation-context'
assert H((prev/'overlay.py').read_bytes())=='8848c84f76eff6801c698bbc055ddfada0caa5e1cc4ca1b5d038d805064833bf'
csrc,ssrc=runpy.run_path(str(prev/'overlay.py'),run_name='lane_overlay')['apply'](pin(B/'covenant-context/covenant.blood','2d3df527e258b85b8819e90aabdca3a3531e15e23e6c336b1881fe53f4539f7d'),pin(B/'general-script-execution/general.blood','46604bdb2d86a38a4868a7de4497eae3d9aaad603ff2de35d1309c0731a6e9cf'),B/'next-tn10-covenant-script-context/overlay.py')
assert H(csrc.encode())=='b6b97a70d963e38e0950252aa53a80a2a25101a1b8d71ffb8be680d9cf678f40' and H(ssrc.encode())=='4b8278ca1707542b2aadbde2169726b2feae89d4f888ed12b737d06d39b195b2'
bsrc=runpy.run_path(str(D/'body_overlay.py'))['apply'](pin(B/'block-body-validation/body_isolation.blood','2fd647279aa5bd6a57407e3cc6036756b1b38d9885123fc9f10d2b80f18b22fc'))
assert H(bsrc.encode())=='b1c22d738aeb318c4d8145afbcbbfb154c5bee0a57aaf4a21c51cd1633813b63'
sv=pin(B/'next-tn10-covenant-script-context/verify.py','248563828e438716fd8b17bfda953ad9f8a2362f41d6d62a125ed9727dc25304').decode()
modsmap={};exec(sv[sv.index('mods={'):sv.index('with tempfile.TemporaryDirectory')],modsmap);mods=modsmap['mods'];ps=modsmap['ps'];mods.pop('cov')
mods['seq']=('sequence-commit','primitive short_hash tags');ps.update(dict(primitive='209aa3f75f490c74ad910fc20fae0041a7ee5fd2b8e5e2005c6564246be8b9c6',short_hash='3bceb8a343b9c4ea6605fa8b1215f3ba91f807bc8a86f7ad745f7c42054458dd',tags='fbf08d512d9aaf8b03c1d78ae7f0be4ffa65d52cf21938bd84c95f1f28de513c'))
def view(t):
 # Scoped unsigned synthetic scripts; exact lane, gas, payload length and
 # own continuation-output count checked. No real signer or private keys.
 g=t['gas'];s=bytes([0xb6,20])+t['lane']+b'\x88\xb7'+bytes([1,g])+b'\x88\xc4'+bytes([80+len(t['payload'])])+b'\x88\xb9\xcb\x51\x88\x51'
 return '['+','.join(f'kaspa.context_validation.UtxoEntry{{transaction_id:{arr(id)},index:{ix},unspent:true,amount:100000000,script_version:0,script:{arr(s)},block_daa_score:5,is_coinbase:false,covenant_id:.Some({arr(G)})}}'for id,ix,_,_,_ in reversed(t['ins']))+']'
with tempfile.TemporaryDirectory(prefix='tn10-lane-admission-')as td:
 w=Path(td);(w/'crypt.py').write_text(primitive+'\nimport hashlib,sys\nb=sys.stdin.buffer.read();kind,domain=sys.argv[1:];k=domain.encode();sys.stdout.buffer.write(hashlib.blake2b(b,key=k,digest_size=32).digest() if kind=="b2" else keyed(b,k))\n')
 (w/'oracle.rs').write_text(rust);subprocess.run([os.environ.get('RUSTC','rustc'),'--edition','2024','-Awarnings',str(w/'oracle.rs'),'-o',str(w/'oracle')],check=True)
 values=subprocess.check_output([str(w/'oracle')],cwd=w,text=True).splitlines();txs=[];bodies=[];lane_root=None
 for line in values:
  p=line.split()
  if p[0]=='T':assert int(p[1])==len(txs);txs.append([hexbytes(x)if x!="-"else b"" for x in p[2:]])
  elif p[0]=='B':assert int(p[1])==len(bodies);bodies.append((hexbytes(p[2]),p[3]))
  else:assert p[0]=='L';lane_root=hexbytes(p[1])
 assert len(txs)==len(cases) and len(bodies)==len(bodycases) and lane_root
 assert [t[0]for t in txs[14:]]==orig and bodies[-1][0].hex()==cur['root']
 for j in [2,3,4]:assert txs[j][1]==txs[0][1] and txs[j][2]!=txs[0][2] and txs[j][5]==txs[0][5]
 for j in [5,6,7,8,9,10]:assert txs[j][1]!=txs[0][1]
 assert bodies[2][1]==bodies[3][1]=='Gas' and bodies[4][1]=='Duplicate'
 lines=['namespace kaspa.tn10_user_lane_admission','priv fn ctx()->kaspa.v1_context.V1Context{kaspa.v1_context.V1Context{header:kaspa.context_validation.HeaderContext{header_daa_score:100,pov_daa_score:100,past_median_time_ms:1000000},post_toccata:true}}']
 for j,(t,value)in enumerate(zip(cases,txs)):
  raw,tid,h,rest,k,leaf1,leaf2,pd,rd=value;mode=2 if t['v']==1 else 1
  lines+=[f'priv fn raw{j}()->Vec<u8>{{{arr(raw)}}}',f'test "compiled Rust full and ID preimages {j}"{{let .Some(c)=kaspa.tn10_covenant_codec.decode(raw{j}()) else{{assert false;return}};let .Some(f)=kaspa.tn10_covenant_codec.preimage(kaspa.tn10_covenant_codec.transaction(c),0) else{{assert false;return}};let .Some(r)=kaspa.tn10_covenant_codec.preimage(kaspa.tn10_covenant_codec.transaction(c),{mode}) else{{assert false;return}};let .Some(typed)=kaspa.tn10_covenant_codec.preimage({txb(t)},0) else{{assert false;return}};assert f==raw{j}()&&typed==raw{j}()&&r=={arr(rest)}&&kaspa.tn10_covenant_codec.id(c)=={arr(tid)}&&kaspa.tn10_covenant_codec.full_hash(c)=={arr(h)}&&kaspa.tn10_covenant_codec.payload_digest(c)=={arr(pd)}&&kaspa.tn10_covenant_codec.rest_digest(c)=={arr(rd)}}}']
 for j,ls in enumerate(bodycases):
  root,out=bodies[j];lines+=[f'priv fn body{j}()->Vec<Vec<u8>>{{['+','.join(f'raw{i}()'for i in ls)+']}',f'priv fn root{j}()->Vec<u8>{{{arr(root)}}}']
  call=f'kaspa.tn10_covenant_body.validate_body(body{j}(),root{j}(),kaspa.tn10_covenant_body.default_limits())'
  if out.startswith('OK:'):
   _,co,tr,st=out.split(':');lines +=[f'test "actual compiled Rust body totals {j}"{{let .Accepted(t)={call} else{{assert false;return}};assert t.compute=={co}&&t.transient=={tr}&&t.storage_commitment=={st}}}']
  elif out=='Gas':lines+=[f'test "actual compiled Rust per-lane gas rejection {j}"{{assert {call} is .Rejected(.ExceedsGasPerLaneLimit(_,_,1000000000))}}']
  elif out=='Duplicate':lines+=[f'test "actual compiled Rust duplicate same v1 id despite changed budget"{{assert {call} is .Rejected(.DuplicateTransactions(_))}}']
  else:raise ValueError(out)
 lines +=[f'priv fn v0()->Vec<kaspa.context_validation.UtxoEntry>{{{view(base)}}}',f'priv fn v1()->Vec<kaspa.context_validation.UtxoEntry>{{{view(second)}}}',
 f'test "body-bound lane activity receipt and two exact global index proposals"{{let .Ok(a)=review_content(body0(),root0(),1,1,v0(),ctx()) else{{assert false;return}};let .Ok(b)=review_content(body0(),root0(),2,2,v1(),ctx()) else{{assert false;return}};let x=report(a);let y=report(b);assert x.id=={arr(txs[0][1])}&&x.full_hash=={arr(txs[0][2])}&&x.activity_leaf=={arr(txs[0][5])}&&y.activity_leaf=={arr(txs[1][6])}&&x.lane_key=={arr(txs[0][4])}&&x.payload_digest=={arr(txs[0][7])}&&x.rest_digest=={arr(txs[0][8])}&&x.gas==123&&x.budgets==[3,3]&&x.fee==40000000&&x.content_only&&!x.live_admission&&!x.accepted_roster_authenticated;let .Ok(p)=proposed_lane([a.clone(),b.clone()]) else{{assert false;return}};assert p.root=={arr(lane_root)}&&p.count==2&&p.content_only&&!p.live_admission&&!p.accepted_roster_authenticated;assert proposed_lane([b,a]) is .Err(.Order)}}',
 'test "same v1 ID and activity leaf cannot substitute different committed budget under original body root"{assert review_content(body1(),root0(),1,1,v0(),ctx()) is .Err(.Body(.BadMerkleRoot(_,_)));let .Ok(a)=review_content(body0(),root0(),1,1,v0(),ctx()) else{assert false;return};let .Ok(b)=review_content(body1(),root1(),1,2,v0(),ctx()) else{assert false;return};let x=report(a);let y=report(b);assert x.id==y.id&&x.full_hash!=y.full_hash&&x.budgets==[3,3]&&y.budgets==[3,4]&&x.source_merkle_root!=y.source_merkle_root;assert proposed_lane([a,b]) is .Err(.Identity)}',
 'test "unresolved prior state and wrong mass cannot produce activity receipt"{assert review_content(body0(),root0(),1,1,[],ctx()) is .Err(.Context(.Covenant(.MissingOutpoint(0))));assert review_content(body5(),root5(),1,1,v0(),ctx()) is .Err(.Context(.Covenant(.WrongMass(0,1))));assert review_content(body0(),root0(),1,0,v0(),ctx()) is .Err(.MergeIndex);assert review_content(body0(),root0(),0,1,v0(),ctx()) is .Err(.Ordinal)}',
 f'test "captured current TN10 header and seven real source body hashes, no accepted roster"{{let .Ok(r)=inspect_current({arr(hexbytes(cur["header_hex"]))},{arr(hexbytes(cur["hash"]))},body6(),1) else{{assert false;return}};assert r.id=={arr(txs[15][1])}&&r.full_hash=={arr(txs[15][2])}&&r.version==0&&r.canonical_body_bound&&!r.accepted_roster_authenticated&&!r.selected_state_authenticated&&!r.live_admission}}']
 # Canonical marker: corrupt first v1 covenant marker (offset independently
 # fixed by preceding full encoded fields); truncate/append and reject.
 offset=2+8+sum(32+4+8+len(x[2])+8+2 for x in base['ins'])+8+8+2+8+len(base['outs'][0][2])
 assert txs[0][0][offset]==1
 lines +=[f'test "reject malformed cov marker and trailing bytes"{{let r=raw0();r[{offset}]=2;assert kaspa.tn10_covenant_codec.decode(r).is_none();let t=raw0();let _=try t.pop();assert kaspa.tn10_covenant_codec.decode(t).is_none();let z=raw0();z.push(0);assert kaspa.tn10_covenant_codec.decode(z).is_none()}}']
 print(f'{len(txs)} actual compiled Rust canonical full/ID preimages and digests ({len(actual)} captured), {len(bodies)} compiled body roots and mass/lane/duplicate results; actual lane key/activity leaf/fold; no accepted roster authority',flush=True)
 for alias,(basepath,files)in mods.items():
  folder=w/alias;folder.mkdir();source=B/basepath;manifest=(source/'package.blood').read_text()
  if alias=='auth':manifest=manifest.replace('kaspa_context_validation','kaspa_transaction_context_validation')
  if alias=='seq':manifest=re.sub(r'\s*toolchain:\s*"0.0.22"','',manifest)
  (folder/'package.blood').write_text(manifest)
  for f in files.split():(folder/(f+'.blood')).write_bytes(pin(source/(f+'.blood'),ps[alias+'/'+f if f=='parse'or(f=='context'and alias in ['sigcontext','prior'])else f]))
 cov=w/'lane';cov.mkdir();shutil.copyfile(prev/'package.blood',cov/'package.blood');(cov/'covenant.blood').write_text(csrc)
 script=w/'lane_script';script.mkdir();shutil.copyfile(prev/'interpreter.package.blood.source',script/'package.blood');(script/'general.blood').write_text(ssrc)
 lab=w/'lab';lab.mkdir()
 for f in ['package.blood','codec.blood','review.blood']:shutil.copyfile(D/f,lab/f)
 (lab/'body_isolation.blood').write_text(bsrc);(lab/'tests.blood').write_text('\n'.join(lines)+'\n')
 (w/'workspace.blood').write_text('Workspace {members:'+json.dumps(list(mods)+['lane','lane_script','lab'])+',toolchain:"0.0.22"}\n')
 env={**os.environ,'BLOOD_OFFLINE':'1','BLOOD_TOOLCHAIN_AUTO':'0','BLOOD_NO_VERDICT_CACHE':'1'}
 for engine in ['vm']+(['native']if a.native else []):
  for cmd in [['blood','check','lab'],['blood','test','lab','--engine',engine,'--timeout','180']+(['--release']if engine=='native'else []),['blood','lint','lab']]:subprocess.run(cmd,cwd=w,env=env,check=True)
