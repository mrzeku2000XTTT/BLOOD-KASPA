// Selected pinned upstream functions execute over a deterministic local
// semantic batch recorder. No real database, network, or state adoption.
#![feature(let_chains,slice_as_chunks,unsigned_is_multiple_of)]
#![allow(dead_code,unused_imports,unused_variables,macro_expanded_macro_exports_accessed_by_absolute_paths)]
extern crate alloc;
extern crate self as kaspa_hashes;
extern crate self as kaspa_consensus_core;
extern crate self as kaspa_smt_store;
extern crate self as kaspa_smt;
extern crate self as rocksdb;
use std::{collections::{BTreeMap,HashMap},sync::{Arc,RwLock as StdLock},cell::RefCell,fmt,ops::{MulAssign,DivAssign},path::Path};
#[derive(Clone,Copy,Default,Eq,PartialEq,Ord,PartialOrd,Hash,Debug)]pub struct Hash([u8;32]);
impl Hash{pub const fn from_bytes(b:[u8;32])->Self{Self(b)}pub const fn as_bytes(self)->[u8;32]{self.0}pub fn as_slice(&self)->&[u8]{&self.0}}
impl AsRef<[u8]> for Hash{fn as_ref(&self)->&[u8]{&self.0}}
impl fmt::Display for Hash{fn fmt(&self,f:&mut fmt::Formatter<'_>)->fmt::Result{for x in self.0{write!(f,"{x:02x}")?}Ok(())}}
pub const ZERO_HASH:Hash=Hash([0;32]);

// Independent bounded portable BLAKE3 single-chunk dependency adapter.
// Actual original domain macros are compiled below, and the selected
// original hash functions use them unchanged. No arbitrary large input.
const IV:[u32;8]=[0x6A09E667,0xBB67AE85,0x3C6EF372,0xA54FF53A,0x510E527F,0x9B05688C,0x1F83D9AB,0x5BE0CD19];
const PERM:[usize;16]=[2,6,3,10,7,0,4,13,1,11,12,5,9,14,15,8];
const fn g(v:&mut [u32;16],a:usize,b:usize,c:usize,d:usize,x:u32,y:u32){
 v[a]=v[a].wrapping_add(v[b]).wrapping_add(x);v[d]=(v[d]^v[a]).rotate_right(16);v[c]=v[c].wrapping_add(v[d]);v[b]=(v[b]^v[c]).rotate_right(12);
 v[a]=v[a].wrapping_add(v[b]).wrapping_add(y);v[d]=(v[d]^v[a]).rotate_right(8);v[c]=v[c].wrapping_add(v[d]);v[b]=(v[b]^v[c]).rotate_right(7);
}
const fn compress(cv:[u32;8],mut m:[u32;16],n:u32,flags:u32)->[u32;16]{
 let mut v=[0u32;16];let mut i=0;while i<8{v[i]=cv[i];i+=1}i=0;while i<4{v[8+i]=IV[i];i+=1}v[14]=n;v[15]=flags;
 let mut r=0;while r<7{
  g(&mut v,0,4,8,12,m[0],m[1]);g(&mut v,1,5,9,13,m[2],m[3]);g(&mut v,2,6,10,14,m[4],m[5]);g(&mut v,3,7,11,15,m[6],m[7]);
  g(&mut v,0,5,10,15,m[8],m[9]);g(&mut v,1,6,11,12,m[10],m[11]);g(&mut v,2,7,8,13,m[12],m[13]);g(&mut v,3,4,9,14,m[14],m[15]);
  let old=m;i=0;while i<16{m[i]=old[PERM[i]];i+=1}r+=1;
 }i=0;while i<8{v[i]^=v[i+8];v[i+8]^=cv[i];i+=1}v
}
const fn key_domain(tag:&[u8])->[u8;32]{assert!(tag.len()<=32);let mut v=[0u8;32];let mut i=0;while i<tag.len(){v[i]=tag[i];i+=1}v}
const fn b3(key:[u8;32],data:&[u8])->[u8;32]{
 assert!(data.len()<=1024);let mut cv=[0u32;8];let mut i=0;while i<32{cv[i/4]|=(key[i]as u32)<<((i%4)*8);i+=1}
 let mut p=0;loop{let n=if data.len()-p>64{64}else{data.len()-p};let mut m=[0u32;16];i=0;while i<n{m[i/4]|=(data[p+i]as u32)<<((i%4)*8);i+=1}
 let end=p+n==data.len();let f=16|if p==0{1}else{0}|if end{2|8}else{0};let z=compress(cv,m,n as u32,f);
 if end{let mut b=[0u8;32];i=0;while i<32{b[i]=(z[i/4]>>((i%4)*8))as u8;i+=1}return b}
 i=0;while i<8{cv[i]=z[i];i+=1}p+=n;
 }
}
pub mod blake3{
 pub const KEY_LEN:usize=32;
 #[derive(Clone)]pub struct Hasher{key:[u8;32],data:Vec<u8>}
 pub struct Output([u8;32]);impl Output{pub fn as_bytes(&self)->&[u8;32]{&self.0}}
 impl Hasher{pub fn new_keyed(key:&[u8;32])->Self{Self{key:*key,data:vec![]}}pub fn update(&mut self,data:&[u8]){assert!(self.data.len()+data.len()<=1024);self.data.extend_from_slice(data)}pub fn finalize(self)->Output{Output(crate::b3(self.key,&self.data))}}
}
#[link(name="libsodium.so.23",kind="dylib",modifiers="+verbatim")]
unsafe extern "C"{
 fn crypto_generichash_blake2b(out:*mut u8,outlen:usize,input:*const u8,inlen:u64,key:*const u8,keylen:usize)->i32;
 fn crypto_stream_chacha20(out:*mut u8,n:u64,nonce:*const u8,key:*const u8)->i32;
}
pub mod blake2b_simd{
 #[derive(Clone)]pub struct State{key:Vec<u8>,bytes:Vec<u8>}
 pub struct Params{key:Vec<u8>,size:usize}
 pub struct Output([u8;32]);impl Output{pub fn as_bytes(&self)->&[u8]{&self.0}}
 impl Params{pub fn new()->Self{Self{key:vec![],size:32}}pub fn hash_length(mut self,n:usize)->Self{self.size=n;self}pub fn key(mut self,k:&[u8])->Self{self.key=k.to_vec();self}pub fn to_state(self)->State{assert_eq!(self.size,32);State{key:self.key,bytes:vec![]}}}
 impl State{pub fn update(&mut self,x:&[u8]){self.bytes.extend_from_slice(x)}pub fn finalize(self)->Output{let mut a=[0u8;32];let r=unsafe{crate::crypto_generichash_blake2b(a.as_mut_ptr(),32,self.bytes.as_ptr(),self.bytes.len()as u64,self.key.as_ptr(),self.key.len())};assert_eq!(r,0);Output(a)}}
}
pub struct ChaCha20Rng([u8;32]);impl ChaCha20Rng{fn from_seed(seed:[u8;32])->Self{Self(seed)}fn fill_bytes(&mut self,b:&mut[u8]){let nonce=[0u8;8];assert_eq!(unsafe{crypto_stream_chacha20(b.as_mut_ptr(),b.len()as u64,nonce.as_ptr(),self.0.as_ptr())},0)}}
include!("hashers.rs");
include!("hash_vectors.rs");
pub mod types{include!("types.rs");}
pub mod hashing{use crate::types::*;include!("hashing.rs");}
pub mod verify{include!("verify.rs");}
pub mod store{include!("store.rs");}
use store::{BranchKey,CollapsedLeaf,Node};
pub const DEPTH:usize=256;
include!("smt_lib.rs");
const fn empty_table()->[Hash;257]{let mut a=[ZERO_HASH;257];let mut i=1;while i<257{let mut v=[0u8;64];let mut j=0;while j<32{v[j]=a[i-1].0[j];v[j+32]=a[i-1].0[j];j+=1}a[i]=Hash(b3(key_domain(b"SeqCommitActiveNode"),&v));i+=1}a}
impl SmtHasher for SeqCommitActiveNode{type CollapsedHasher=SeqCommitActiveCollapsedNode;const EMPTY_HASHES:[Hash;257]=empty_table();}
pub mod proof{include!("proof.rs");}
impl fmt::Display for proof::SmtProofError{fn fmt(&self,f:&mut fmt::Formatter<'_>)->fmt::Result{write!(f,"{self:?}")}}
pub mod streaming{include!("streaming.rs");}
use streaming::{StreamError,StreamingSmtBuilder,MergeSink,ChildInfo};
use proof::OwnedSmtProof;
use types::SmtLeafInput;
use hashing::smt_leaf_hash;

// Only inverse of denominator=1 is used for inserted-only snapshot
// products. Original U3072 multiplication/reduction and serialization
// execute verbatim d=3072, prime 2^3072-1103717. No general inverse claim.
pub const ELEMENT_BYTE_SIZE:usize=384;
#[derive(Clone,Copy)]pub struct Uint3072([u64;48]);
impl Uint3072{const MAX:Self=Self([u64::MAX;48]);fn mod_inverse(self,_:Self)->Option<Self>{let mut one=[0u64;48];one[0]=1;assert_eq!(self.0,one,"snapshot-only denominator-one adapter");Some(self)}}
pub mod u3072{include!("u3072.rs");}
pub mod muhash{include!("muhash.rs");}
use muhash::MuHash;
#[derive(Clone,Debug)]struct TransactionOutpoint{transaction_id:Hash,index:u32}
#[derive(Clone,Debug)]struct ScriptPublicKey{version:u16,script:Vec<u8>}
impl ScriptPublicKey{fn version(&self)->u16{self.version}fn script(&self)->&[u8]{&self.script}}
#[derive(Clone,Debug)]struct UtxoEntry{amount:u64,block_daa_score:u64,is_coinbase:bool,script_public_key:ScriptPublicKey,covenant_id:Option<Hash>}
trait HasherExtensions:HasherBase{fn write_len(&mut self,len:usize)->&mut Self;fn write_bool(&mut self,element:bool)->&mut Self;fn write_var_bytes(&mut self,bytes:&[u8])->&mut Self;}
include!("hash_ext.rs");
trait MuHashExtensions{fn add_utxo(&mut self,outpoint:&TransactionOutpoint,entry:&UtxoEntry);fn from_utxo(outpoint:&TransactionOutpoint,entry:&UtxoEntry)->Self;}
include!("utxo_hash.rs");
#[derive(Default)]struct Bytes(Vec<u8>);impl HasherBase for Bytes{fn update<A:AsRef<[u8]>>(&mut self,data:A)->&mut Self{self.0.extend_from_slice(data.as_ref());self}}
type BlockHash=Hash;
#[derive(Clone,Debug)]pub struct ImportLane{pub lane_key:Hash,pub lane_tip:Hash,pub blue_score:u64,pub proof:Option<OwnedSmtProof>}
#[derive(Clone,Copy,Debug)]pub struct SmtExportMetadata{pub lanes_root:Hash,pub payload_and_ctx_digest:Hash,pub parent_seq_commit:Hash,pub active_lanes_count:u64}
pub mod api{pub use crate::{SmtExportMetadata,ImportLane};}
type ImportLaneBatchIterator<'a>=&'a mut(dyn Iterator<Item=Vec<ImportLane>>+Send);
#[derive(Clone,Debug,PartialEq,Eq)]pub struct SmtBlockMetadata{payload:Hash,shortcut:Hash,count:u64}
impl SmtBlockMetadata{fn new(payload:Hash,shortcut:Hash,count:u64)->Self{Self{payload,shortcut,count}}}
pub mod model{pub mod stores{pub mod smt_metadata{pub use crate::SmtBlockMetadata;}}}
#[derive(Clone,Debug,PartialEq,Eq)]enum Action{Lane(Hash,u64,Hash,Hash),Branch(u8,Hash,u64,Hash,Node),Score(u64,Hash,u32,u8,Vec<Hash>),Meta(Hash,SmtBlockMetadata)}
#[derive(Default)]pub struct WriteBatch(Vec<Action>);
struct BatchDbWriter<'a>(&'a mut WriteBatch);impl<'a> BatchDbWriter<'a>{fn new(b:&'a mut WriteBatch)->Self{Self(b)}}
#[derive(Clone,Copy,Debug)]enum StoreError{Conflict,DbError(())}
type StoreResult<T>=Result<T,StoreError>;
struct DB{writes:RefCell<Vec<Action>>}
impl DB{fn new()->Self{Self{writes:RefCell::new(vec![])}}fn write(&self,b:WriteBatch)->Result<(),()>{self.writes.borrow_mut().extend(b.0);Ok(())}}
struct LaneVersion;impl LaneVersion{fn put(&self,b:BatchDbWriter,k:Hash,s:u64,h:Hash,t:&Hash)->StoreResult<()>{b.0.0.push(Action::Lane(k,s,h,*t));Ok(())}}
struct BranchVersion;impl BranchVersion{fn put(&self,b:BatchDbWriter,d:u8,k:Hash,s:u64,h:Hash,v:Option<Node>)->StoreResult<()>{b.0.0.push(Action::Branch(d,k,s,h,v.ok_or(StoreError::Conflict)?));Ok(())}}
enum ScoreIndexKind{LeafUpdate}
struct ScoreVersion;impl ScoreVersion{fn put_batched(&self,b:BatchDbWriter,s:u64,_:ScoreIndexKind,h:Hash,keys:&[Hash],id:u32,depth:u8)->StoreResult<()>{b.0.0.push(Action::Score(s,h,id,depth,keys.to_vec()));Ok(())}}
struct MetadataStore;impl MetadataStore{fn insert_batch(&self,b:&mut WriteBatch,h:Hash,m:SmtBlockMetadata)->StoreResult<()>{b.0.push(Action::Meta(h,m));Ok(())}}
struct SmtStores{lane_version:LaneVersion,branch_version:BranchVersion,score_index:ScoreVersion}
struct Storage{smt_stores:SmtStores,smt_metadata_store:MetadataStore}
trait CollectVec:Iterator+Sized{fn collect_into_vec(self,out:&mut Vec<Self::Item>){out.clear();out.extend(self)}}
impl<I:Iterator> CollectVec for I{}
trait ParIter<T>{fn par_iter(&self)->std::slice::Iter<'_,T>;}impl<T> ParIter<T> for Vec<T>{fn par_iter(&self)->std::slice::Iter<'_,T>{self.iter()}}
macro_rules! info{($($arg:tt)*)=>{}}
pub mod streaming_import{
 use super::*;
 mod db_sink{include!("db_sink.rs");}
 use db_sink::DbSink;
 include!("importer.rs");
}
#[derive(Clone,Debug)]struct Header{hash:Hash,utxo_commitment:Hash,blue_score:u64}
struct HeaderStore(BTreeMap<Hash,Header>);impl HeaderStore{fn get_header(&self,h:Hash)->StoreResult<Header>{self.0.get(&h).cloned().ok_or(StoreError::Conflict)}fn get_blue_score(&self,h:Hash)->StoreResult<u64>{Ok(self.get_header(h)?.blue_score)}}
struct PointStore(Hash);impl PointStore{fn pruning_point(&self)->StoreResult<Hash>{Ok(self.0)}}
struct VirtualProcessor;impl VirtualProcessor{fn install<R>(&self,f:impl FnOnce()->R)->R{f()}}
#[derive(Debug,Eq,PartialEq)]enum PruningImportError{UnexpectedPruningPoint{expected:Hash,actual:Hash},SmtStoreError(String),SmtRootMismatch{expected:Hash,computed:Hash},ImportedMultisetHashMismatch(Hash,Hash)}
type PruningImportResult<T>=Result<T,PruningImportError>;
struct ConsensusImport{pruning_point_store:RwLock<PointStore>,headers_store:HeaderStore,db:DB,storage:Storage,virtual_processor:VirtualProcessor}
impl ConsensusImport{fn new(point:Hash,root:Hash,score:u64)->Self{Self{pruning_point_store:RwLock::new(PointStore(point)),headers_store:HeaderStore(BTreeMap::from([(point,Header{hash:point,utxo_commitment:root,blue_score:score})])),db:DB::new(),storage:Storage{smt_stores:SmtStores{lane_version:LaneVersion,branch_version:BranchVersion,score_index:ScoreVersion},smt_metadata_store:MetadataStore},virtual_processor:VirtualProcessor}}}
include!("outer.rs");
include!("utxo_gate.rs");
struct RwLock<T>(StdLock<T>);impl<T> RwLock<T>{fn new(x:T)->Self{Self(StdLock::new(x))}fn read(&self)->std::sync::RwLockReadGuard<'_,T>{self.0.read().unwrap()}}
#[derive(Debug)]pub enum ConsensusError{GeneralOwned(String)}
pub mod errors{pub mod consensus{pub use crate::ConsensusError;pub type ConsensusResult<T>=Result<T,ConsensusError>;}}
struct Genesis{hash:Hash}
struct Chain(Vec<Hash>);impl Chain{fn default_backward_chain_iterator(&self,p:Hash)->impl Iterator<Item=Hash>+'_ {assert_eq!(p,self.0[0]);self.0.iter().copied()}}
struct HeaderContext{headers_store:HeaderStore,genesis:Genesis,finality_depth:u64,reachability_service:Chain}
include!("shortcut.rs");
#[derive(Clone)]struct Fixture{row:u64,point:Hash,parent:Hash,shortcut:Hash,utxo:Hash,seq:Hash,parent_seq:Hash,shortcut_seq:Hash,score:u64,daa:u64,meta:SmtExportMetadata,chain:Vec<(Hash,u64)>,genesis:Hash,lanes:Vec<ImportLane>,proof_bytes:Vec<Vec<u8>>,utxos:Vec<(TransactionOutpoint,UtxoEntry)>}
fn hex(s:&str)->Vec<u8>{if s=="-"{return vec![]}assert_eq!(s.len()%2,0);(0..s.len()/2).map(|i|u8::from_str_radix(&s[2*i..2*i+2],16).unwrap()).collect()}
fn next<'a>(i:&mut impl Iterator<Item=&'a str>)->&'a str{i.next().unwrap()}
fn num<'a>(i:&mut impl Iterator<Item=&'a str>)->u64{next(i).parse().unwrap()}
fn hash<'a>(i:&mut impl Iterator<Item=&'a str>)->Hash{Hash(hex(next(i)).try_into().unwrap())}
fn read_case<'a>(i:&mut impl Iterator<Item=&'a str>)->Fixture{
 let row=num(i);let point=hash(i);let parent=hash(i);let shortcut=hash(i);let utxo=hash(i);let seq=hash(i);let parent_seq=hash(i);let shortcut_seq=hash(i);let score=num(i);let daa=num(i);
 let lanes_root=hash(i);let payload_and_ctx_digest=hash(i);let parent_seq_commit=hash(i);let active_lanes_count=num(i);let un=num(i);let cn=num(i);let genesis=hash(i);
 assert!(active_lanes_count<=4096&&un<=2048&&cn<=201);
 let chain=(0..cn).map(|_|(hash(i),num(i))).collect();let mut lanes=vec![];let mut proofs=vec![];
 for j in 0..active_lanes_count{let lane_key=hash(i);let lane_tip=hash(i);let blue_score=num(i);let proof=hex(next(i));let p=if j%1048576==0{let q=OwnedSmtProof::from_bytes(&proof).unwrap();assert_eq!(q.to_bytes(),proof);Some(q)}else{assert!(proof.is_empty());None};proofs.push(proof);lanes.push(ImportLane{lane_key,lane_tip,blue_score,proof:p})}
 let mut utxos=vec![];for _ in 0..un{let transaction_id=hash(i);let index=num(i)as u32;let amount=num(i);let block_daa_score=num(i);let is_coinbase=num(i)!=0;let version=num(i)as u16;let script=hex(next(i));let cv=hex(next(i));let covenant_id=if cv.is_empty(){None}else{Some(Hash(cv.try_into().unwrap()))};utxos.push((TransactionOutpoint{transaction_id,index},UtxoEntry{amount,block_daa_score,is_coinbase,script_public_key:ScriptPublicKey{version,script},covenant_id}))}
 Fixture{row,point,parent,shortcut,utxo,seq,parent_seq,shortcut_seq,score,daa,meta:SmtExportMetadata{lanes_root,payload_and_ctx_digest,parent_seq_commit,active_lanes_count},chain,genesis,lanes,proof_bytes:proofs,utxos}
}
fn metadata(f:&Fixture,m:&SmtExportMetadata,shortcut:Hash)->Result<(),verify::SmtVerifyError>{verify::verify_smt_metadata(&verify::SmtMetadata{lanes_root:&m.lanes_root,payload_and_ctx_digest:&m.payload_and_ctx_digest,parent_seq_commit:&m.parent_seq_commit},shortcut,f.seq,f.parent_seq)}
fn import(f:&Fixture,m:SmtExportMetadata,lanes:Vec<ImportLane>,point:Hash)->(PruningImportResult<()>,Vec<Action>){
 let c=ConsensusImport::new(f.point,f.utxo,f.score);let mut batch=std::iter::once(lanes);let r=c.import_pruning_point_smt(point,m,f.shortcut,&mut batch);
 let writes=c.db.writes.into_inner();(r,writes)
}
fn le(b:&mut Vec<u8>,x:u64){b.extend(x.to_le_bytes())}
fn put(b:&mut Vec<u8>,h:Hash){b.extend(h.0)}
fn blob(b:&mut Vec<u8>,x:&[u8]){le(b,x.len()as u64);b.extend_from_slice(x)}
fn no_metadata(a:&[Action])->bool{!a.iter().any(|x|matches!(x,Action::Meta(..)))}
fn normalized_plan(w:&mut Vec<u8>,writes:&[Action],f:&Fixture){
 let mut l=vec![];let mut br=vec![];let mut sc=vec![];let mut md=vec![];
 for a in writes{match a{Action::Lane(k,s,h,t)=>{assert_eq!(*h,ZERO_HASH);l.push((*k,*s,*t))},Action::Branch(d,k,s,h,n)=>{assert_eq!(*h,ZERO_HASH);br.push((*d,*k,*s,*n))},Action::Score(s,h,b,d,keys)=>{assert_eq!(*h,ZERO_HASH);sc.push((*s,*b,*d,keys.clone()))},Action::Meta(h,m)=>md.push((*h,m.clone()))}}
 l.sort_by_key(|x|x.0);br.sort_by_key(|x|(x.0,x.1));sc.sort_by_key(|x|(x.0,x.1));assert_eq!(md,vec![(f.point,SmtBlockMetadata::new(f.meta.payload_and_ctx_digest,f.shortcut,f.meta.active_lanes_count))]);
 assert_eq!(l.len(),f.lanes.len());assert_eq!(l.iter().map(|x|x.0).collect::<Vec<_>>(),f.lanes.iter().map(|x|x.lane_key).collect::<Vec<_>>());
 le(w,l.len()as u64);for(k,s,t)in l{put(w,k);le(w,s);put(w,t)}
 le(w,br.len()as u64);for(d,k,s,n)in br{w.push(d);put(w,k);le(w,s);match n{Node::Internal(h)=>{w.push(0);put(w,h)},Node::Collapsed(z)=>{w.push(1);put(w,z.lane_key);put(w,z.leaf_hash)}}}
 le(w,sc.len()as u64);for(s,b,d,keys)in sc{le(w,s);le(w,b as u64);w.push(d);le(w,keys.len()as u64);for k in keys{put(w,k)}}
 le(w,md.len()as u64);for(h,m)in md{put(w,h);put(w,m.payload);put(w,m.shortcut);le(w,m.count)}
}
const SMT_CHUNK_SIZE:usize=4096;
const SMT_PROOF_INTERVAL:usize=1<<20;
#[derive(Debug)]enum ProtocolError{Other(&'static str),OtherOwned(String)}
#[derive(Clone)]struct WireLane{data:Vec<u8>,blue_score:u64,proof:Vec<u8>}
#[derive(Clone)]struct WireLaneChunk{entries:Vec<WireLane>}
struct LaneParsing{expected_count:u64,lane_count:u64}
include!("wire_shape.rs");
fn wire_fixture(f:&Fixture)->WireLaneChunk{
 WireLaneChunk{entries:f.lanes.iter().zip(f.proof_bytes.iter()).map(|(x,p)|WireLane{data:[x.lane_key.0,x.lane_tip.0].concat(),blue_score:x.blue_score,proof:p.clone()}).collect()}
}
fn parse_wire(f:&Fixture,v:WireLaneChunk)->Result<Vec<ImportLane>,ProtocolError>{LaneParsing{expected_count:f.meta.active_lanes_count,lane_count:0}.parse(v)}
fn actual(f:&Fixture,out:&mut Vec<u8>){
 // Exact original shortcut selection using actual canonical supplied
 // chain. Complete known source ancestry was independently verified.
 let hdr=HeaderStore(f.chain.iter().map(|(h,s)|(*h,Header{hash:*h,blue_score:*s,utxo_commitment:ZERO_HASH})).collect());
 let hc=HeaderContext{headers_store:hdr,genesis:Genesis{hash:f.genesis},finality_depth:200,reachability_service:Chain(f.chain.iter().map(|x|x.0).collect())};
 assert_eq!(hc.inactivity_shortcut_block_for_pov(f.point).unwrap(),f.shortcut);assert_eq!(f.chain[1].0,f.parent);
 assert!(metadata(f,&f.meta,f.shortcut_seq).is_ok());
 for x in &f.lanes{assert!(x.blue_score>=f.score.saturating_sub(200)&&x.blue_score<=f.score);if let Some(p)=&x.proof{assert!(p.verify::<SeqCommitActiveNode>(&x.lane_key,Some(smt_leaf_hash(&SmtLeafInput{lane_tip:&x.lane_tip,blue_score:x.blue_score})),f.meta.lanes_root).unwrap())}}
 let (ok,writes)=import(f,f.meta,f.lanes.clone(),f.point);ok.unwrap();
 let mut mu=MuHash::new();let mut all=vec![];
 // Same original from_utxo and combine reduction as original public
 // append_imported_pruning_point_utxos; dependency parallelism modeled sequentially.
 for(op,e)in &f.utxos{let one=MuHash::from_utxo(op,e);mu.combine(&one);let mut b=Bytes::default();write_utxo(&mut b,e,op);all.push((op.transaction_id,op.index.to_le_bytes(),b.0))}
 assert_eq!(mu.finalize(),f.utxo);let c=ConsensusImport::new(f.point,f.utxo,f.score);assert!(c.import_pruning_point_utxo_set(f.point,mu.clone()).is_ok());assert!(c.db.writes.borrow().is_empty());
 let ser=mu.serialize();le(out,f.row);put(out,f.utxo);put(out,f.meta.lanes_root);put(out,f.seq);put(out,f.shortcut);blob(out,&ser);
 all.sort_by_key(|x|(x.0,x.1));le(out,all.len()as u64);for(_,_,b)in all{blob(out,&b)}normalized_plan(out,&writes,f);
 // Controlled original preflight and crypto errors. Metadata is checked
 // before low-level import, which assumes that caller contract.
 let wrong=Hash([0xab;32]);let bad=ConsensusImport::new(f.point,f.utxo,f.score);assert!(matches!(bad.import_pruning_point_utxo_set(wrong,mu.clone()),Err(PruningImportError::UnexpectedPruningPoint{..})));out.push(1);
 assert!(matches!(bad.import_pruning_point_utxo_set(f.point,MuHash::new()),Err(PruningImportError::ImportedMultisetHashMismatch(..))));out.push(1);assert!(bad.db.writes.borrow().is_empty());
 let mut md=f.meta;md.parent_seq_commit=wrong;assert!(matches!(metadata(f,&md,f.shortcut_seq),Err(verify::SmtVerifyError::ParentSeqCommitMismatch{..})));out.push(1);
 assert!(matches!(metadata(f,&f.meta,wrong),Err(verify::SmtVerifyError::SeqCommitMismatch{..})));out.push(1);
 md=f.meta;md.payload_and_ctx_digest=wrong;assert!(metadata(f,&md,f.shortcut_seq).is_err());out.push(1);
 let(res,a)=import(f,f.meta,f.lanes.clone(),wrong);assert!(matches!(res,Err(PruningImportError::UnexpectedPruningPoint{..}))&&a.is_empty());out.push(1);
 let mut bad_lanes=f.lanes.clone();bad_lanes[0].lane_tip=wrong;
 let(res,a)=import(f,f.meta,bad_lanes,f.point);assert!(matches!(res,Err(PruningImportError::SmtStoreError(_)))&&a.is_empty());out.push(1);
 md=f.meta;md.active_lanes_count+=1;let(res,a)=import(f,md,f.lanes.clone(),f.point);assert!(matches!(res,Err(PruningImportError::SmtStoreError(_)))&&no_metadata(&a));out.push(1);
 let mut extra=f.lanes.clone();extra.push(f.lanes[0].clone());let(res,a)=import(f,f.meta,extra,f.point);assert!(matches!(res,Err(PruningImportError::SmtStoreError(_)))&&no_metadata(&a));out.push(1);
 // Actual inclusion proof can be retagged as CollapsedOther in Rust
 // and still root-bind queried leaf. The stricter Blood receiver refuses
 // this noncanonical inclusion form (no ability to change committed leaf).
 let mut alt=f.proof_bytes[0].clone();assert_eq!(alt[32],1);alt[32]=2;alt.splice(34..34,[0xab;64]);let proof=OwnedSmtProof::from_bytes(&alt).unwrap();let x=&f.lanes[0];assert!(proof.verify::<SeqCommitActiveNode>(&x.lane_key,Some(smt_leaf_hash(&SmtLeafInput{lane_tip:&x.lane_tip,blue_score:x.blue_score})),f.meta.lanes_root).unwrap());out.push(1);
 // Exact original synchronous receive-side fragment: mandatory first
 // proof parses, non-sampled data is discarded without parsing.
 let wire=wire_fixture(f);let parsed=parse_wire(f,wire.clone()).unwrap();assert_eq!(parsed.len(),f.lanes.len());assert_eq!(parsed[0].proof.as_ref().unwrap().to_bytes(),f.proof_bytes[0]);out.push(1);
 let mut w=wire.clone();w.entries[0].proof.clear();assert!(parse_wire(f,w).is_err());out.push(1);
 if f.lanes.len()==2{let mut w=wire.clone();w.entries[1].proof=vec![0xff,0x00];let p=parse_wire(f,w).unwrap();assert!(p[1].proof.is_none());out.push(1)}else{out.push(0)}
 // Low-level import never independently verifies parent/payload metadata;
 // exact original caller above rejects this mutation before invocation.
 md=f.meta;md.payload_and_ctx_digest=wrong;let(res,a)=import(f,md,f.lanes.clone(),f.point);assert!(res.is_ok()&&!no_metadata(&a));out.push(1);
 if f.lanes.len()==2{
  let mut rows=f.lanes.clone();rows[1].lane_tip=wrong;let(res,a)=import(f,f.meta,rows,f.point);assert!(matches!(res,Err(PruningImportError::SmtRootMismatch{..}))&&no_metadata(&a)&&!a.is_empty());out.push(1);
  let mut rows=f.lanes.clone();rows.swap(0,1);let(res,a)=import(f,f.meta,rows,f.point);assert!(res.is_err()&&no_metadata(&a));out.push(1);
  let mut rows=f.lanes.clone();rows[1]=rows[0].clone();let(res,a)=import(f,f.meta,rows,f.point);assert!(res.is_err()&&no_metadata(&a));out.push(1);
 }else{out.extend([0u8;3])}
 println!("original row{} UTXO{} SMT{} model writes{} metadata-only-on-match; actual conditional snapshot roots checked",f.row,f.utxos.len(),f.lanes.len(),writes.len());
}
// Synthetic storage-layout controls only; no canonical fixture or
// authority. Last-bit twins exercise deepest valid collapsed level;
// different scores and chunk groups cover max-version propagation.
fn synthetic(out:&mut Vec<u8>){
 let mut keys=vec![[0u8;32];6];keys[1][31]=1;keys[2][0]=0x20;keys[3][0]=0x80;keys[4][0]=0x80;keys[4][31]=1;keys[5][0]=0xf0;
 let sc=[12u64,9,17,5,19,12];let lanes:Vec<_>=keys.into_iter().enumerate().map(|(i,k)|ImportLane{lane_key:Hash(k),lane_tip:Hash([7+i as u8;32]),blue_score:sc[i],proof:None}).collect();
 let c=ConsensusImport::new(Hash([4;32]),ZERO_HASH,22);let chunks=||vec![lanes[..2].to_vec(),lanes[2..3].to_vec(),lanes[3..].to_vec()].into_iter();
 let root=streaming_import::streaming_import(&c.db,&c.storage.smt_stores,ZERO_HASH,6,ZERO_HASH,chunks(),3).unwrap().root;
 let f=Fixture{row:0,point:Hash([4;32]),parent:ZERO_HASH,shortcut:Hash([5;32]),utxo:ZERO_HASH,seq:ZERO_HASH,parent_seq:ZERO_HASH,shortcut_seq:ZERO_HASH,score:22,daa:0,meta:SmtExportMetadata{lanes_root:root,payload_and_ctx_digest:Hash([6;32]),parent_seq_commit:ZERO_HASH,active_lanes_count:6},chain:vec![],genesis:ZERO_HASH,lanes:lanes.clone(),proof_bytes:vec![],utxos:vec![]};
 let a=ConsensusImport::new(f.point,ZERO_HASH,22);let mut i=chunks();a.import_pruning_point_smt(f.point,f.meta,f.shortcut,&mut i).unwrap();let w=a.db.writes.into_inner();
 // Deliberate raw low-level layout only. No authentic header or metadata.
 out.extend(b"KBSMTSYN");put(out,root);normalized_plan(out,&w,&f);
 println!("synthetic six lanes varied scores/3 chunks/depth255 model writes{}; no archive authority",w.len());
}
fn main(){
 let args:Vec<_>=std::env::args().collect();assert_eq!(args.len(),3);let x=std::fs::read_to_string(&args[1]).unwrap();let mut it=x.split_whitespace();assert_eq!(next(&mut it),"KBSMTR01");assert_eq!(num(&mut it),2);
 // Independent original golden, empty-table runtime exact, original
 // MuHash empty commitment. The adapter never receives private data.
 test_blake3_vectors();assert_eq!(hashing::lane_key(&[0x42;20]).to_string(),"57c7e52c7602b366b3f662addc36129677d4844b840468ccaa9631106bea8897");
 assert_eq!(compute_empty_hashes(b"SeqCommitActiveNode").into_iter().map(Hash).collect::<Vec<_>>(),SeqCommitActiveNode::EMPTY_HASHES.to_vec());
 assert_eq!(MuHash::new().finalize().to_string(),"544eb3142c000f0ad2c76ac41f4222abbababed830eeafee4b6dc56b52d5cac0");
 let mut result=b"KBSMTP01".to_vec();le(&mut result,2);
 for _ in 0..2{actual(&read_case(&mut it),&mut result)}assert!(it.next().is_none());synthetic(&mut result);std::fs::write(&args[2],result).unwrap();
}
