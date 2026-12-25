#!/usr/bin/env python3
"""Pinned Rust protobuf conversion methods + actual protoc normal form + Blood."""
import argparse,copy,hashlib,json,os,re,runpy,shutil,subprocess,tempfile,itertools
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--upstream',type=Path,required=True);p.add_argument('--native',action='store_true');a=p.parse_args()
D=Path(__file__).resolve().parent;B=D.parent;H=lambda b:hashlib.sha256(b).hexdigest();arr=lambda b:'['+','.join(map(str,b))+']';hx=bytes.fromhex
def pin(p,h):b=p.read_bytes();assert H(b)==h,(p,H(b));return b
def src(rel,h):
 f=a.upstream/rel;b=pin(f,h);assert subprocess.check_output(['git','-C',str(a.upstream),'show','2607c4629fe3eddad4e957247c6955358fc96e04:'+rel])==b;return b.decode()
proto=src('protocol/p2p/proto/p2p.proto','6d372d73c5b4148b6ff8bfce8967135e03807e660efe295815dee93397bfc4c4')
for f in ['uint32 authorizingInput = 1','Hash covenantId = 2','CovenantBinding covenant = 3','uint32 compute_commit = 4','uint64 storage_mass = 9','repeated TransactionMessage transactions = 1']:assert f in proto
txconv=src('protocol/p2p/src/convert/tx.rs','5be9aad0fae8df0702cc72425834ee189c5fadb15a3e460d033bb4e459f4423a')
hashconv=src('protocol/p2p/src/convert/hash.rs','8a2d816f2099525d4a01db76d55ab2dd760cf28675666f997413d4303c22281f')
subconv=src('protocol/p2p/src/convert/subnets.rs','2882c5e5b90519ad494bb1d146b3b290352d83cf0a24136ef047bf2fcb81827f')
blockconv=src('protocol/p2p/src/convert/block.rs','e9fa6068fa8921ec2b2312c9aab59a0389c6d5cc7a5835898ae04c4f4e27bbd3')
opt=src('protocol/p2p/src/convert/option.rs','454342af75d63f0d4baa453d334173e7329065aa780724933ce4a5cea5c9efe1')
err=src('protocol/p2p/src/convert/error.rs','034566fd1dca61a932c42e45645092706d069e7d60cf3e2793c1ae875527cffe')
assert 'output.covenant = None;' in txconv and 'test_transaction_message_ignores_v0_covenant' in txconv
def block(s,start):
 i=s.index(start);j=s.index('{',i)+1;d=1
 while d:d+=(s[j]=='{')-(s[j]=='}');j+=1
 return s[i:j]
def replace(s,a,b):assert s.count(a)==1,(a,s.count(a));return s.replace(a,b,1)
prev=B/'next-tn10-user-lane-admission-review'
vsrc=pin(prev/'verify.py','ad4e3fa0b7a4dfe5f15417f1e3645d8180eadbc1b93ec768045ab791e5ff4ae4').decode()
z={'__file__':str(prev/'verify.py'),'__name__':'reference_harness'}
exec(compile(vsrc[:vsrc.index('# Generate unchanged source overlays')],str(prev/'verify.py'),'exec'),z)
# Exact already tested original core transaction hash methods are reused in
# Rust for comparison; adapt fixture types for actual protobuf conversion.
rust=z['rust'];rust=rust[:rust.index('fn main(){let v=')]
rust=replace(rust,'type SubnetworkId=[u8;20];','#[derive(Clone,Copy,Debug,Eq,PartialEq,Hash)]struct SubnetworkId([u8;20]);impl AsRef<[u8]> for SubnetworkId{fn as_ref(&self)->&[u8]{&self.0}}impl TryFrom<&[u8]> for SubnetworkId{type Error=ConversionError;fn try_from(x:&[u8])->Result<Self,Self::Error>{Ok(Self(x.try_into()?))}}')
rust=replace(rust,'const fn from_bytes(b:[u8;32])->Self{Self(b)}','const fn from_bytes(b:[u8;32])->Self{Self(b)}fn as_bytes(&self)->[u8;32]{self.0}')
rust=replace(rust,'enum ComputeCommit{SigopCount(u8),ComputeBudget(u16)}','enum ComputeCommit{SigopCount(SigopCount),ComputeBudget(ComputeBudget)}')
rust=replace(rust,'n as u64*SCRIPT_UNITS_PER_SIGOP_COUNT_UNIT','n.0 as u64*SCRIPT_UNITS_PER_SIGOP_COUNT_UNIT')
rust=replace(rust,'n as u64*SCRIPT_UNITS_PER_COMPUTE_BUDGET_UNIT','n.0 as u64*SCRIPT_UNITS_PER_COMPUTE_BUDGET_UNIT')
rust=replace(rust,'struct Covenant{authorizing_input:u16,covenant_id:Hash}','struct CovenantBinding{authorizing_input:u16,covenant_id:Hash}')
rust=replace(rust,'covenant:Option<Covenant>','covenant:Option<CovenantBinding>')
rust=replace(rust,'payload:Vec<u8>,storage_mass:u64}','payload:Vec<u8>,storage_mass:std::cell::Cell<u64>}')
rust=replace(rust,'fn storage_mass(&self)->u64{self.storage_mass}','fn storage_mass(&self)->u64{self.storage_mass.get()}')
rust=replace(rust,'self.subnetwork_id[0]==1&&self.subnetwork_id[1..].iter().all(|x|*x==0)','self.subnetwork_id.0[0]==1&&self.subnetwork_id.0[1..].iter().all(|x|*x==0)')
# Minimal typed fixture methods, not a substitute for production Prost.
# Real protoc independently encodes/decodes every schema fixture and checks
# the roundtrip bytes from these compiled actual conversion method bodies.
rust+='''
#[derive(Debug)]enum ConversionError{NoneValue,Size,ArrayBytesSizeError(std::array::TryFromSliceError),IntCastingError(std::num::TryFromIntError)}
impl From<std::array::TryFromSliceError> for ConversionError{fn from(x:std::array::TryFromSliceError)->Self{Self::ArrayBytesSizeError(x)}}
impl From<std::num::TryFromIntError> for ConversionError{fn from(x:std::num::TryFromIntError)->Self{Self::IntCastingError(x)}}
#[derive(Clone,Copy)]struct SigopCount(u8);#[derive(Clone,Copy)]struct ComputeBudget(u16);
impl From<SigopCount> for u8{fn from(x:SigopCount)->Self{x.0}}impl From<ComputeBudget> for u16{fn from(x:ComputeBudget)->Self{x.0}}
impl From<SigopCount> for ComputeCommit{fn from(x:SigopCount)->Self{Self::SigopCount(x)}}impl From<ComputeBudget> for ComputeCommit{fn from(x:ComputeBudget)->Self{Self::ComputeBudget(x)}}
impl TransactionOutpoint{fn new(transaction_id:Hash,index:u32)->Self{Self{transaction_id,index}}}
impl ScriptPublicKey{fn from_vec(version:u16,script:Vec<u8>)->Self{Self(version,script)}}
impl TransactionOutput{fn with_covenant(value:u64,script_public_key:ScriptPublicKey,covenant:Option<CovenantBinding>)->Self{Self{value,script_public_key,covenant}}}
impl Transaction{fn new(version:u16,inputs:Vec<TransactionInput>,outputs:Vec<TransactionOutput>,lock_time:u64,subnetwork_id:SubnetworkId,gas:u64,payload:Vec<u8>)->Self{Self{version,inputs,outputs,lock_time,subnetwork_id,gas,payload,storage_mass:std::cell::Cell::new(0)}}fn set_storage_mass(&self,n:u64){self.storage_mass.set(n)}}
mod protowire{
 #[derive(Clone,Default)]pub struct Hash{pub bytes:Vec<u8>}
 #[derive(Clone,Default)]pub struct TransactionId{pub bytes:Vec<u8>}
 #[derive(Clone,Default)]pub struct SubnetworkId{pub bytes:Vec<u8>}
 #[derive(Clone,Default)]pub struct Outpoint{pub transaction_id:Option<TransactionId>,pub index:u32}
 #[derive(Clone,Default)]pub struct ScriptPublicKey{pub script:Vec<u8>,pub version:u32}
 #[derive(Clone,Default)]pub struct CovenantBinding{pub authorizing_input:u32,pub covenant_id:Option<Hash>}
 #[derive(Clone,Default)]pub struct TransactionInput{pub previous_outpoint:Option<Outpoint>,pub signature_script:Vec<u8>,pub sequence:u64,pub compute_commit:u32}
 #[derive(Clone,Default)]pub struct TransactionOutput{pub value:u64,pub script_public_key:Option<ScriptPublicKey>,pub covenant:Option<CovenantBinding>}
 #[derive(Clone,Default)]pub struct TransactionMessage{pub version:u32,pub inputs:Vec<TransactionInput>,pub outputs:Vec<TransactionOutput>,pub lock_time:u64,pub subnetwork_id:Option<SubnetworkId>,pub gas:u64,pub payload:Vec<u8>,pub storage_mass:u64}
 #[derive(Clone,Default)]pub struct BlockBodyMessage{pub transactions:Vec<TransactionMessage>}
 pub trait Wire{fn encode(&self)->Vec<u8>;fn encoded_len(&self)->usize{self.encode().len()}}
 fn var(b:&mut Vec<u8>,mut v:u64){while v>=128{b.push((v as u8&127)|128);v>>=7}b.push(v as u8)}
 fn scalar(b:&mut Vec<u8>,f:u8,v:u64){if v!=0{var(b,(f as u64)<<3);var(b,v)}}
 fn nest(b:&mut Vec<u8>,f:u8,v:&[u8]){var(b,((f as u64)<<3)|2);var(b,v.len()as u64);b.extend_from_slice(v)}
 fn bytes(b:&mut Vec<u8>,f:u8,v:&[u8]){if !v.is_empty(){nest(b,f,v)}}
 macro_rules! byte_struct{($($x:ident),*)=>{$(impl Wire for $x{fn encode(&self)->Vec<u8>{let mut b=vec![];bytes(&mut b,1,&self.bytes);b}})*}}
 byte_struct!(Hash,TransactionId,SubnetworkId);
 impl Wire for Outpoint{fn encode(&self)->Vec<u8>{let mut b=vec![];if let Some(x)=&self.transaction_id{nest(&mut b,1,&x.encode())}scalar(&mut b,2,self.index as u64);b}}
 impl Wire for ScriptPublicKey{fn encode(&self)->Vec<u8>{let mut b=vec![];bytes(&mut b,1,&self.script);scalar(&mut b,2,self.version as u64);b}}
 impl Wire for CovenantBinding{fn encode(&self)->Vec<u8>{let mut b=vec![];scalar(&mut b,1,self.authorizing_input as u64);if let Some(x)=&self.covenant_id{nest(&mut b,2,&x.encode())}b}}
 impl Wire for TransactionInput{fn encode(&self)->Vec<u8>{let mut b=vec![];if let Some(x)=&self.previous_outpoint{nest(&mut b,1,&x.encode())}bytes(&mut b,2,&self.signature_script);scalar(&mut b,3,self.sequence);scalar(&mut b,4,self.compute_commit as u64);b}}
 impl Wire for TransactionOutput{fn encode(&self)->Vec<u8>{let mut b=vec![];scalar(&mut b,1,self.value);if let Some(x)=&self.script_public_key{nest(&mut b,2,&x.encode())}if let Some(x)=&self.covenant{nest(&mut b,3,&x.encode())}b}}
 impl Wire for TransactionMessage{fn encode(&self)->Vec<u8>{let mut b=vec![];scalar(&mut b,1,self.version as u64);for x in &self.inputs{nest(&mut b,2,&x.encode())}for x in &self.outputs{nest(&mut b,3,&x.encode())}scalar(&mut b,4,self.lock_time);if let Some(x)=&self.subnetwork_id{nest(&mut b,5,&x.encode())}scalar(&mut b,6,self.gas);bytes(&mut b,8,&self.payload);scalar(&mut b,9,self.storage_mass);b}}
 impl Wire for BlockBodyMessage{fn encode(&self)->Vec<u8>{let mut b=vec![];for x in &self.transactions{nest(&mut b,1,&x.encode())}b}}
}
use protowire::Wire;
'''
# Compile actual incoming + outgoing reference impl blocks intact.
rust+=opt[opt.index('pub(crate) trait TryFromOptionEx'):]+'\n'
for text,sigs in [(txconv,[
 'impl From<Hash> for protowire::TransactionId','impl From<&Hash> for protowire::TransactionId','impl From<&SubnetworkId> for protowire::SubnetworkId',
 'impl From<&TransactionOutpoint> for protowire::Outpoint','impl From<&ScriptPublicKey> for protowire::ScriptPublicKey','impl From<&TransactionInput> for protowire::TransactionInput','impl From<&CovenantBinding> for protowire::CovenantBinding','impl From<&TransactionOutput> for protowire::TransactionOutput','impl From<&Transaction> for protowire::TransactionMessage',
 'impl TryFrom<protowire::TransactionId> for TransactionId','impl TryFrom<protowire::Outpoint> for TransactionOutpoint','impl TryFrom<protowire::ScriptPublicKey> for ScriptPublicKey','struct ProtoInputWithVersion','impl TryFrom<ProtoInputWithVersion> for TransactionInput','impl TryFrom<protowire::TransactionOutput> for TransactionOutput','impl TryFrom<protowire::CovenantBinding> for CovenantBinding','impl TryFrom<protowire::TransactionMessage> for Transaction']),
 (hashconv,['impl From<Hash> for protowire::Hash','impl From<&Hash> for protowire::Hash','impl TryFrom<protowire::Hash> for Hash']),
 (subconv,['impl From<SubnetworkId> for protowire::SubnetworkId','impl TryFrom<protowire::SubnetworkId> for SubnetworkId']),
 (blockconv,['impl From<&BlockBody> for protowire::BlockBodyMessage','impl TryFrom<protowire::BlockBodyMessage> for BlockBody'])]:
 for sig in sigs:rust+=block(text,sig)+'\n'
rust+=re.search(r'const MAX_TRANSACTION_SIZE: usize = [^;]+;',txconv)[0]+'\n'+re.search(r'const MAX_BLOCK_BODY_SIZE: usize = [^;]+;',blockconv)[0]+'\ntype BlockBody=Vec<Transaction>;\n'
def quote(b):return '"'+''.join(f'\\{x:03o}'for x in b)+'"'
# Independent input message semantic model as actually encoded by protoc.
def pt(t):
 return dict(v=t['v'],ins=[[id,ix,s,q,k]for id,ix,s,q,k in t['ins']],outs=[[val,v,s,c]for val,v,s,c in t['outs']],lock=t['lock'],lane=t['lane'],gas=t['gas'],payload=t['payload'],m=t['m'])
def text(t):
 s=f'version:{t["v"]} lockTime:{t["lock"]} gas:{t["gas"]} payload:{quote(t["payload"])} storage_mass:{t["m"]}'
 if t['lane']is not None:s+=' subnetworkId{bytes:'+quote(t['lane'])+'}'
 for id,ix,w,q,k in t['ins']:
  s+=' inputs{'
  if id is not None:s+='previousOutpoint{transactionId{bytes:'+quote(id)+'}index:'+str(ix)+'}'
  s+=f'signatureScript:{quote(w)} sequence:{q} compute_commit:{k}'+'}'
 for val,v,spk,c in t['outs']:
  s+=f' outputs{{value:{val}'
  if spk is not None:s+=f' scriptPublicKey{{version:{v} script:{quote(spk)}}}'
  if c is not None:
   s+=f' covenant{{authorizingInput:{c[0]}'
   if c[1]is not None:s+=' covenantId{bytes:'+quote(c[1])+'}'
   s+='}'
  s+='}'
 return s
def optbytes(typ,b):return 'None'if b is None else f'Some(protowire::{typ}{{bytes:vec!{arr(b)}}})'
def pr(t):
 ins=','.join(f'protowire::TransactionInput{{previous_outpoint:'+('None'if id is None else f'Some(protowire::Outpoint{{transaction_id:{optbytes("TransactionId",id)},index:{ix}}})')+f',signature_script:vec!{arr(w)},sequence:{q},compute_commit:{k}}}'for id,ix,w,q,k in t['ins'])
 outs=[]
 for val,v,s,c in t['outs']:
  key='None'if s is None else f'Some(protowire::ScriptPublicKey{{version:{v},script:vec!{arr(s)}}})'
  cov='None'if c is None else f'Some(protowire::CovenantBinding{{authorizing_input:{c[0]},covenant_id:{optbytes("Hash",c[1])}}})'
  outs.append(f'protowire::TransactionOutput{{value:{val},script_public_key:{key},covenant:{cov}}}')
 return f'protowire::TransactionMessage{{version:{t["v"]},inputs:vec![{ins}],outputs:vec![{",".join(outs)}],lock_time:{t["lock"]},subnetwork_id:{optbytes("SubnetworkId",t["lane"])},gas:{t["gas"]},payload:vec!{arr(t["payload"])},storage_mass:{t["m"]}}}'
base=pt(z['base']);second=pt(z['second']);changed=pt(z['changed']);orig=[pt(t)for t in z['actual']];cur=z['cur'];G=z['G']
def mutate(t,f):q=copy.deepcopy(t);f(q);return q
unit=dict(v=0,ins=[],outs=[[1000,0,b'', [0,bytes([7])*32]]],lock=0,lane=bytes(20),gas=0,payload=b'',m=0)
cases=[
 ('v1 continuation',base,True,0),('v1 second',second,True,0),('v1 budget change same id',changed,True,0),
 ('actual upstream v0 covenant ignored',unit,True,1),
 ('actual upstream v0 malformed covenant ignored',mutate(unit,lambda t:t['outs'][0].__setitem__(3,[2**32-1,None])),True,1),
 ('actual upstream v1 keeps binding',mutate(unit,lambda t:t.__setitem__('v',1)),True,0),
 ('v1 present zero hash and default authorizer',mutate(base,lambda t:t['outs'][0].__setitem__(3,[0,bytes(32)])),True,0),
 ('v1 maximum width auth and budget',mutate(base,lambda t:(t['outs'][0].__setitem__(3,[65535,G]),t['ins'][0].__setitem__(4,65535))),True,0),
 ('v1 missing hash',mutate(base,lambda t:t['outs'][0].__setitem__(3,[0,None])),False,0),
 ('v1 malformed hash width',mutate(base,lambda t:t['outs'][0].__setitem__(3,[0,bytes(31)])),False,0),
 ('v1 overflowing authorizer',mutate(base,lambda t:t['outs'][0].__setitem__(3,[65536,G])),False,0),
 ('v1 overflowing budget',mutate(base,lambda t:t['ins'][0].__setitem__(4,65536)),False,0),
 ('v0 malformed short hash discarded',mutate(unit,lambda t:t['outs'][0].__setitem__(3,[2**32-1,bytes(1)])),True,1),
 ('absent mandatory script key',mutate(base,lambda t:t['outs'][0].__setitem__(2,None)),False,0),
 ('absent mandatory lane',mutate(base,lambda t:t.__setitem__('lane',None)),False,0),
 ('v0 overflowing sigops',mutate(base,lambda t:(t.__setitem__('v',0),t['ins'][0].__setitem__(4,256))),False,0)
]+[(f'captured TN10 transaction {i}',t,True,0)for i,t in enumerate(orig)]
# Implement actual protoc text-to-binary and binary-to-text roundtrip for
# every fixture. Do not rely on a hand-rolled protobuf encoder as the oracle.
protoc=os.environ.get('PROTOC','protoc');schema=a.upstream/'protocol/p2p/proto'
def pack(typ,s):
 return subprocess.check_output([protoc,f'-I{schema}',f'--encode=protowire.{typ}','p2p.proto'],input=s.encode('ascii'))
def normalize(typ,b):
 txt=subprocess.check_output([protoc,f'-I{schema}',f'--decode=protowire.{typ}','p2p.proto'],input=b)
 return subprocess.check_output([protoc,f'-I{schema}',f'--encode=protowire.{typ}','p2p.proto'],input=txt)
wire=[pack('TransactionMessage',text(t))for _,t,_,_ in cases];assert all(normalize('TransactionMessage',b)==b for b in wire)
bodycases=[[16,0,1],[16,2,1],list(range(16,16+len(orig)))]
bodywire=[pack('BlockBodyMessage',' '.join('transactions{'+text(cases[i][1])+'}'for i in ls))for ls in bodycases]
assert all(normalize('BlockBodyMessage',b)==b for b in bodywire)
runs=['fn main(){']
for j,(_,t,ok,_)in enumerate(cases):
 runs +=[f'let p={pr(t)};assert_eq!(p.encode(),vec!{arr(wire[j])});match Transaction::try_from(p){{Err(e)=>println!("T {j} ERR {{e:?}}"),Ok(t)=>{{let p=protowire::TransactionMessage::from(&t);let mut h=PreimageHasher{{buff:vec![]}};write_transaction(&mut h,&t,TxEncodingFlags::FULL);println!("T {j} OK {{}} {{}} {{}} {{}}",hex(&p.encode()),hex(&h.buff),hex(&id(&t).0),hex(&hash(&t).0));}}}}']
for j,ls in enumerate(bodycases):
 runs +=[f'let p=protowire::BlockBodyMessage{{transactions:vec![{",".join(pr(cases[i][1])for i in ls)}]}};assert_eq!(p.encode(),vec!{arr(bodywire[j])});let b=BlockBody::try_from(p).unwrap();let normalized=protowire::BlockBodyMessage::from(&b);println!("B {j} {{}} {{}}",hex(&normalized.encode()),hex(&calc_merkle_root(b.iter().map(hash)).0));']
runs+=['}'];rust+='\n'.join(runs)
# Independently pinned header serializer converts exact captured canonical
# header levels to cumulative protobuf runs, not a fabricated live header.
hdr=pin(B/'peer-header-transport/verify_headers.py','8ed9a967957bf7700147c4219f845f12ff23664ebbcd4547b530ae8d8af851dc')
headfn=runpy.run_path(str(B/'peer-header-transport/verify_headers.py'),run_name='header_oracle')['header_text']
h=json.loads(pin(B/'cli-replay/public-tn10-same-block/source.json','cf9c03a44a9e29a57fb7cf2bbedcca0abac54f91c4c97736abc2aeea1d80cc7f'))['blocks'][0]['header']
header=dict(version=int(h['version']),timestamp=int(h['timestamp']),bits=int(h['bits']),nonce=int(h['nonce']),daa=int(h['daaScore']),blue=int(h['blueScore']),work=hx(h['blueWork'].zfill((len(h['blueWork'])+1)//2*2)),merkle=hx(h['hashMerkleRoot']),accepted=hx(h['acceptedIdMerkleRoot']),commitment=hx(h['utxoCommitment']),pruning=hx(h['pruningPoint']),levels=[[hx(x)for x in level['parentHashes']]for level in h['parents']])
headtext=headfn(header)
blockwire=pack('BlockMessage','header{'+headtext+'} '+' '.join('transactions{'+text(t)+'}'for t in orig))
assert normalize('BlockMessage',blockwire)==blockwire
# Reconstruct source-pinned dependency chain; no source from the old module
# is altered in place.
prev2=B/'next-tn10-v1-covenant-continuation-context'
csrc,ssrc=runpy.run_path(str(prev2/'overlay.py'),run_name='lane_overlay')['apply'](pin(B/'covenant-context/covenant.blood','2d3df527e258b85b8819e90aabdca3a3531e15e23e6c336b1881fe53f4539f7d'),pin(B/'general-script-execution/general.blood','46604bdb2d86a38a4868a7de4497eae3d9aaad603ff2de35d1309c0731a6e9cf'),B/'next-tn10-covenant-script-context/overlay.py')
assert H(csrc.encode())=='b6b97a70d963e38e0950252aa53a80a2a25101a1b8d71ffb8be680d9cf678f40' and H(ssrc.encode())=='4b8278ca1707542b2aadbde2169726b2feae89d4f888ed12b737d06d39b195b2'
bsrc=runpy.run_path(str(prev/'body_overlay.py'))['apply'](pin(B/'block-body-validation/body_isolation.blood','2fd647279aa5bd6a57407e3cc6036756b1b38d9885123fc9f10d2b80f18b22fc'))
assert H(bsrc.encode())=='b1c22d738aeb318c4d8145afbcbbfb154c5bee0a57aaf4a21c51cd1633813b63'
wsrc=runpy.run_path(str(D/'overlay.py'))['apply'](pin(B/'peer-block-body-transport/body/wire.blood','0a56827073f80b5202e08a9b1717df4c1fb4f9d277d3071c23ae6c57004b7ed5'))
assert H(wsrc.encode())=='75180309a9a8e5cf0a81ae6dfc6dd4254ce6a1d46c472e74de41ec5e1bcbd40b'
sv=pin(B/'next-tn10-covenant-script-context/verify.py','248563828e438716fd8b17bfda953ad9f8a2362f41d6d62a125ed9727dc25304').decode()
modsmap={};exec(sv[sv.index('mods={'):sv.index('with tempfile.TemporaryDirectory')],modsmap);mods=modsmap['mods'];ps=modsmap['ps'];mods.pop('cov');mods['seq']=('sequence-commit','primitive short_hash tags');mods['peerheader']=('peer-header-transport/transport','wire')
ps.update(dict(primitive='209aa3f75f490c74ad910fc20fae0041a7ee5fd2b8e5e2005c6564246be8b9c6',short_hash='3bceb8a343b9c4ea6605fa8b1215f3ba91f807bc8a86f7ad745f7c42054458dd',tags='fbf08d512d9aaf8b03c1d78ae7f0be4ffa65d52cf21938bd84c95f1f28de513c',wire='5cdfdff84c0e4b2c7a7e863ce6206f905cbfcc5a233be2a0520549b13e0aaf2c'))
def view(t):
 g=t['gas'];s=bytes([0xb6,20])+t['lane']+b'\x88\xb7'+bytes([1,g])+b'\x88\xc4'+bytes([80+len(t['payload'])])+b'\x88\xb9\xcb\x51\x88\x51'
 return '['+','.join(f'kaspa.context_validation.UtxoEntry{{transaction_id:{arr(id)},index:{ix},unspent:true,amount:100000000,script_version:0,script:{arr(s)},block_daa_score:5,is_coinbase:false,covenant_id:.Some({arr(G)})}}'for id,ix,_,_,_ in reversed(t['ins']))+']'
with tempfile.TemporaryDirectory(prefix='tn10-v1-covenant-wire-')as td:
 w=Path(td);(w/'crypt.py').write_text(z['primitive']+'\nimport hashlib,sys\nb=sys.stdin.buffer.read();kind,domain=sys.argv[1:];k=domain.encode();sys.stdout.buffer.write(hashlib.blake2b(b,key=k,digest_size=32).digest() if kind=="b2" else keyed(b,k))\n')
 (w/'oracle.rs').write_text(rust);subprocess.run([os.environ.get('RUSTC','rustc'),'--edition','2024','-Awarnings',str(w/'oracle.rs'),'-o',str(w/'oracle')],check=True)
 values=subprocess.check_output([str(w/'oracle')],cwd=w,text=True).splitlines();results=[];roots=[]
 for l in values:
  p=l.split()
  if p[0]=='T':assert int(p[1])==len(results);results.append((p[2],[hx(x)for x in p[3:]]if p[2]=='OK'else p[3:]))
  else:assert p[0]=='B'and int(p[1])==len(roots);roots.append((hx(p[2]),hx(p[3])))
 assert len(results)==len(cases)and len(roots)==len(bodycases)
 assert roots[-1][1].hex()==cur['root'];assert [x[1][1]for x in results[16:]]==[hx(x)for x in cur['tx_preimages']]
 for j,((name,t,ok,ignored),(status,v))in enumerate(zip(cases,results)):
  assert (status=='OK')==ok,(name,status,v)
  if ok:
   normalized=copy.deepcopy(t)
   if t['v']==0:
    for o in normalized['outs']:o[3]=None
   expected=pack('TransactionMessage',text(normalized));assert v[0]==expected and normalize('TransactionMessage',v[0])==v[0],name
 assert all(r[0]==b for r,b in zip(roots,bodywire))
 assert results[0][1][2]==results[2][1][2] and results[0][1][3]!=results[2][1][3]
 lines=['namespace kaspa.tn10_covenant_wire','priv fn ctx()->kaspa.v1_context.V1Context{kaspa.v1_context.V1Context{header:kaspa.context_validation.HeaderContext{header_daa_score:100,pov_daa_score:100,past_median_time_ms:1000000},post_toccata:true}}']
 for j,((name,t,ok,ignored),(status,v))in enumerate(zip(cases,results)):
  lines+=[f'priv fn wire{j}()->Vec<u8>{{{arr(wire[j])}}}',f'test "{name}"{{']
  if ok:
   normalized,canonical,tid,full=v
   lines+=[f'let .Some(x)=decode_transaction(wire{j}()) else{{assert false;return}};let r=report(x);let .Some(b)=encode_transaction(r.transaction) else{{assert false;return}};assert r.canonical=={arr(canonical)}&&r.id=={arr(tid)}&&r.full_hash=={arr(full)}&&r.ignored_v0_covenants=={ignored}&&b=={arr(normalized)}&&r.hash_preimage_only&&!r.live_admission']
  else:lines+=[f'assert decode_transaction(wire{j}()).is_none()']
  lines+=['}']
 for j,(normalized,root)in enumerate(roots):
  lines+=[f'priv fn body{j}()->Vec<u8>{{{arr(bodywire[j])}}}',f'priv fn root{j}()->Vec<u8>{{{arr(root)}}}',
   f'test "actual compiled Rust body protobuf roundtrip and root {j}"{{let .Some(w)=decode_body(body{j}()) else{{assert false;return}};let .Some(b)=normalized_body(w) else{{assert false;return}};assert b==body{j}()&&body_root(w)==root{j}()&&matches_body_root(body{j}(),root{j}())}}']
 # Reordered v1 version, plus legacy explicit version after outputs.
 # Protobuf accepts duplicate singular nested messages and non-minimal
 # keys, but the conservative bounded native receiver refuses ambiguity.
 assert wire[0][:2]==b'\x08\x01';late=wire[0][2:]+wire[0][:2];assert normalize('TransactionMessage',late)==wire[0]
 late0=wire[3]+b'\x08\x00';assert normalize('TransactionMessage',late0)==wire[3]
 nonminimal=b'\x88\x00'+wire[0][1:];assert normalize('TransactionMessage',nonminimal)==wire[0]
 def fields(raw):
  pos=0
  def var():
   nonlocal pos
   v=0
   for i in range(10):
    x=raw[pos];pos+=1;v|=(x&127)<<(7*i)
    if x<128:return v
   raise ValueError
  while pos<len(raw):
   start=pos;k=var()
   if k&7==0:var();data=None
   elif k&7==2:n=var();data=raw[pos:pos+n];pos+=n
   else:raise ValueError(k)
   yield k,raw[start:pos],data
 def vi(v):
  b=bytearray()
  while v>=128:b.append((v&127)|128);v>>=7
  b.append(v);return bytes(b)
 dups=[];added=False
 for k,raw,data in fields(wire[0]):
  if k==26 and not added:
   cov=next(field for tag,field,_ in fields(data) if tag==26);x=data+cov
   dups.append(vi(k)+vi(len(x))+x);added=True
  else:dups.append(raw)
 dup=b''.join(dups);assert added and normalize('TransactionMessage',dup)==wire[0]
 lines +=[f'test "late version field is not mistaken for legacy v0"{{let .Some(w)=decode_transaction({arr(late)}) else{{assert false;return}};let x=report(w);assert x.ignored_v0_covenants==0&&x.canonical=={arr(results[0][1][1])}&&x.transaction.outputs[0].covenant.is_some()}}',
 f'test "legacy version explicitly after malformed semantic output still ignored"{{let .Some(w)=decode_transaction({arr(late0)}) else{{assert false;return}};let r=report(w);assert r.ignored_v0_covenants==1&&r.transaction.outputs[0].covenant.is_none()&&r.canonical=={arr(results[3][1][1])}}}',
 f'test "strict nested duplicate and nonminimal key"{{assert decode_transaction({arr(dup)}).is_none();assert decode_transaction({arr(nonminimal)}).is_none()}}',
 'test "strict duplicate version, truncation and unsupported version fail closed"{let a=wire0();a.push(8);a.push(1);assert decode_transaction(a).is_none();let b=wire0();let _=try b.pop();assert decode_transaction(b).is_none();let z=wire0();z[1]=2;assert decode_transaction(z).is_none()}',
 f'test "wire-to-source covenant receipt and same ID budget substitution refusal"{{let .Ok(r)=review_lane_wire(body0(),root0(),1,1,{view(base)},ctx()) else{{assert false;return}};let x=kaspa.tn10_user_lane_admission.report(r);assert x.id=={arr(results[0][1][2])}&&x.full_hash=={arr(results[0][1][3])}&&x.budgets==[3,3]&&!x.live_admission&&!x.accepted_roster_authenticated;assert review_lane_wire(body1(),root0(),1,1,{view(base)},ctx()) is .Err(.Root)}}',
 f'test "actual TN10 full block wire source remains unresolved"{{let .Some(b)=decode_block({arr(blockwire)}) else{{assert false;return}};assert block_id(b)=={arr(hx(cur["hash"]))};let .Ok(r)=inspect_current_wire({arr(blockwire)},{arr(hx(cur["hash"]))},1) else{{assert false;return}};assert r.id=={arr(results[17][1][2])}&&r.full_hash=={arr(results[17][1][3])}&&r.canonical_body_bound&&!r.selected_state_authenticated&&!r.accepted_roster_authenticated&&!r.live_admission}}',
 f'test "current full wire refuses alternate envelope identity"{{assert inspect_current_wire({arr(blockwire)},[0u8;32],1) is .Err(.Header)}}']
 print(f'{len(cases)} actual compiled Rust incoming conversion outcomes / protoc fixture roundtrips ({len(orig)} captured), {len(bodycases)} compiled Rust body conversions and exact merkle roots, genuine captured block data re-encoded as exact protobuf fixture; v0 ignored-binding parity, no current authority',flush=True)
 for alias,(basepath,files)in mods.items():
  folder=w/alias;folder.mkdir();source=B/basepath;manifest=(source/'package.blood').read_text()
  if alias=='auth':manifest=manifest.replace('kaspa_context_validation','kaspa_transaction_context_validation')
  if alias=='seq':manifest=re.sub(r'\s*toolchain:\s*"0.0.22"','',manifest)
  if alias=='peerheader':manifest=manifest.replace(', source: .Path { path: "../deps/header-parser" }','')
  (folder/'package.blood').write_text(manifest)
  for f in files.split():(folder/(f+'.blood')).write_bytes(pin(source/(f+'.blood'),ps[alias+'/'+f if f=='parse'or(f=='context'and alias in ['sigcontext','prior'])else f]))
 cov=w/'lane';cov.mkdir();shutil.copyfile(prev2/'package.blood',cov/'package.blood');(cov/'covenant.blood').write_text(csrc)
 script=w/'lane_script';script.mkdir();shutil.copyfile(prev2/'interpreter.package.blood.source',script/'package.blood');(script/'general.blood').write_text(ssrc)
 review=w/'admission';review.mkdir()
 for f in ['package.blood','codec.blood','review.blood']:shutil.copyfile(prev/f,review/f)
 (review/'body_isolation.blood').write_text(bsrc)
 lab=w/'lab';lab.mkdir();shutil.copyfile(D/'package.blood',lab/'package.blood');shutil.copyfile(D/'bridge.blood',lab/'bridge.blood');(lab/'wire.blood').write_text(wsrc);(lab/'tests.blood').write_text('\n'.join(lines)+'\n')
 (w/'workspace.blood').write_text('Workspace {members:'+json.dumps(list(mods)+['lane','lane_script','admission','lab'])+',toolchain:"0.0.22"}\n')
 env={**os.environ,'BLOOD_OFFLINE':'1','BLOOD_TOOLCHAIN_AUTO':'0','BLOOD_NO_VERDICT_CACHE':'1'}
 for engine in ['vm']+(['native']if a.native else []):
  for cmd in [['blood','check','lab'],['blood','test','lab','--engine',engine,'--timeout','180']+(['--release']if engine=='native'else []),['blood','lint','lab']]:subprocess.run(cmd,cwd=w,env=env,check=True)
