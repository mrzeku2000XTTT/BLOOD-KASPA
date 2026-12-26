// Pinned original tree, SmtProcessor::build and SmtBuild::flush run on a
// deterministic in-memory reader and exact format write recorder, not RocksDB.
#![feature(let_chains)]
#![allow(dead_code,unused_imports,unused_variables,macro_expanded_macro_exports_accessed_by_absolute_paths)]
extern crate alloc;
extern crate self as kaspa_hashes;
extern crate self as kaspa_smt;
use std::{collections::{BTreeMap,BTreeSet},cell::RefCell,fmt,convert::Infallible};
include!("hash_adapter.rs");
include!("hashers.rs");
include!("hash_vectors.rs");
pub const DEPTH:usize=256;
include!("smt_lib.rs");
const fn empty_table()->[Hash;257]{let mut a=[ZERO_HASH;257];let mut i=1;while i<257{let mut v=[0u8;64];let mut j=0;while j<32{v[j]=a[i-1].0[j];v[j+32]=a[i-1].0[j];j+=1}a[i]=Hash(b3(key_domain(b"SeqCommitActiveNode"),&v));i+=1}a}
impl SmtHasher for SeqCommitActiveNode{type CollapsedHasher=SeqCommitActiveCollapsedNode;const EMPTY_HASHES:[Hash;257]=empty_table();}
pub mod store{include!("store.rs");}
pub mod tree{use std::{collections::BTreeMap,vec::Vec};use crate::*;use crate::store::*;include!("tree.rs");}
use store::{BranchKey,CollapsedLeaf,Node,SmtStore,SortedLeafUpdates,LeafUpdate,BTreeSmtStore};
use tree::{SmtNodeChanges,compute_root_update};
pub struct SmtLeafInput<'a>{pub lane_tip:&'a Hash,pub blue_score:u64}
include!("leaf_hash.rs");
use keys::ScoreIndexKind;
mod keys{#[derive(Clone,Copy,Debug)]pub enum ScoreIndexKind{LeafUpdate=0,Structural=1}}
type BlockHash=Hash;type LaneKey=Hash;type LaneTipHash=Hash;
type StoreError=Infallible;type StoreResult<T>=Result<T,StoreError>;
type Row=(Vec<u8>,Vec<u8>);
#[derive(Default)]struct WriteBatch(Vec<Row>);
struct BatchDbWriter<'a>(&'a mut WriteBatch);impl<'a> BatchDbWriter<'a>{fn new(b:&'a mut WriteBatch)->Self{Self(b)}}
fn append_rev(k:&mut Vec<u8>,s:u64){k.extend_from_slice(&(u64::MAX-s).to_be_bytes())}
struct BranchVersion;impl BranchVersion{fn put(&self,b:BatchDbWriter,d:u8,k:Hash,s:u64,h:Hash,v:Option<Node>)->StoreResult<()>{let mut key=vec![71,d];key.extend_from_slice(&k.0);append_rev(&mut key,s);key.extend_from_slice(&h.0);b.0.0.push((key,v.map(|n|n.to_bytes()).unwrap_or_default()));Ok(())}}
struct LaneVersion;impl LaneVersion{fn put(&self,b:BatchDbWriter,k:Hash,s:u64,h:Hash,t:&Hash)->StoreResult<()>{let mut key=vec![73];key.extend_from_slice(&k.0);append_rev(&mut key,s);key.extend_from_slice(&h.0);b.0.0.push((key,t.0.to_vec()));Ok(())}}
struct ScoreVersion;impl ScoreVersion{fn put(&self,b:BatchDbWriter,s:u64,kind:ScoreIndexKind,h:Hash,keys:&[Hash],depth:u8)->StoreResult<()>{let mut key=vec![74];append_rev(&mut key,s);key.push(kind as u8);key.extend_from_slice(&h.0);let mut val=vec![depth];for k in keys{val.extend_from_slice(&k.0)}b.0.0.push((key,val));Ok(())}}
#[derive(Clone,Copy,Eq,PartialEq)]struct BranchEntity{depth:u8,node_key:Hash}
struct BranchCache;impl BranchCache{fn lock(&self)->&Self{self}fn insert(&self,_:BranchEntity,_:u64,_:Hash,_:Option<Node>){}}
struct LaneCache;impl LaneCache{fn lock(&self)->&Self{self}fn insert(&self,_:Hash,_:u64,_:Hash,_:Hash){}}
struct Verified<T>(T);impl<T> Verified<T>{fn data(&self)->&T{&self.0}}
struct SmtStores{nodes:RefCell<BTreeSmtStore>,branch_version:BranchVersion,lane_version:LaneVersion,score_index:ScoreVersion,branch_cache:BranchCache,lane_cache:LaneCache}
impl SmtStores{
 fn new()->Self{Self{nodes:RefCell::new(BTreeSmtStore::new()),branch_version:BranchVersion,lane_version:LaneVersion,score_index:ScoreVersion,branch_cache:BranchCache,lane_cache:LaneCache}}
 fn get_node(&self,e:BranchEntity,_:SmtReadBounds,_:impl Fn(Hash)->bool)->Option<Verified<Option<Node>>>{Some(Verified(self.nodes.borrow().get_node(&BranchKey{depth:e.depth,node_key:e.node_key}).unwrap()))}
 fn apply(&self,c:&SmtNodeChanges){for(k,v)in c{self.nodes.borrow_mut().insert_node(*k,*v)}}
}
include!("processor.rs");
fn hex(s:&str)->Vec<u8>{if s=="-"{return vec![]}assert_eq!(s.len()%2,0);(0..s.len()/2).map(|i|u8::from_str_radix(&s[2*i..2*i+2],16).unwrap()).collect()}
fn hx(v:&[u8])->String{if v.is_empty(){return "-".into()};v.iter().map(|x|format!("{x:02x}")).collect()}
fn next<'a>(i:&mut impl Iterator<Item=&'a str>)->&'a str{i.next().unwrap()}
fn num<'a>(i:&mut impl Iterator<Item=&'a str>)->u64{next(i).parse().unwrap()}
fn hash<'a>(i:&mut impl Iterator<Item=&'a str>)->Hash{Hash(hex(next(i)).try_into().unwrap())}
fn main(){
 test_blake3_vectors();
 let args:Vec<String>=std::env::args().collect();let s=std::fs::read_to_string(&args[1]).unwrap();let mut i=s.split_whitespace();assert_eq!(next(&mut i),"KBSMTV01");let count=num(&mut i);
 for _ in 0..count {
  let name=next(&mut i);let mut score=num(&mut i);let n=num(&mut i);let m=num(&mut i);let store=SmtStores::new();let mut pre:BTreeMap<Hash,Hash>=BTreeMap::new();
  for _ in 0..n{let k=hash(&mut i);let tip=hash(&mut i);let bs=num(&mut i);assert!(bs<=score);assert!(pre.insert(k,smt_leaf_hash(&SmtLeafInput{lane_tip:&tip,blue_score:bs})).is_none())}
  let (mut root,d)=compute_root_update::<SeqCommitActiveNode,_>(&*store.nodes.borrow(),SeqCommitActiveNode::empty_root(),SortedLeafUpdates::from_sorted_map(&pre,|_,v|*v)).unwrap();store.apply(&d);println!("CASE {name} {root} {}",d.len());
  for step in 0..m{
   let blue=num(&mut i);let block=hash(&mut i);let en=num(&mut i);let meta=num(&mut i);
   let mut p=SmtProcessor::new(&store,blue,SmtReadBounds::new(score,0),root);for _ in 0..en{let key=hash(&mut i);let val=next(&mut i);if val=="-"{p.expire_lane(key)}else{p.update_lane(key,Hash(hex(val).try_into().unwrap()))}}
   let z=p.build(|_|true).unwrap();let d=z.node_changes.clone();let n=z.lane_update_count();let mut b=WriteBatch::default();root=z.flush(&store,&mut b,blue,block).unwrap();store.apply(&d);
   if meta!=0{let payload=hash(&mut i);let count=num(&mut i);let shortcut=hash(&mut i);let mut k=vec![76];k.extend_from_slice(&block.0);let mut v=payload.0.to_vec();v.extend_from_slice(&count.to_le_bytes());v.extend_from_slice(&shortcut.0);b.0.push((k,v))}
   let max=d.keys().map(|k|k.depth).max().unwrap_or(0);println!("STEP {step} {root} {n} {} {max} {}",d.len(),b.0.len());for (k,v) in b.0{println!("{} {}",hx(&k),hx(&v))}
   score=blue;
  }
 }
 assert!(i.next().is_none());
}
