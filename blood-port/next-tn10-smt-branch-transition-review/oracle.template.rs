extern crate alloc;
use std::{collections::{BTreeMap,BTreeSet},cell::RefCell,sync::Mutex,ops::RangeInclusive,io::{self,BufRead},mem::size_of};
#[derive(Clone,Copy,Default,PartialEq,Eq,PartialOrd,Ord,Hash,Debug)]struct Hash([u8;32]);
impl Hash{fn from_bytes(b:[u8;32])->Self{Self(b)}fn as_bytes(self)->[u8;32]{self.0}fn as_slice(&self)->&[u8]{&self.0}}
mod kaspa_hashes{pub(super) const ZERO_HASH:super::Hash=super::ZERO_HASH;}
const ZERO_HASH:Hash=Hash([0;32]);const DEPTH:usize=256;
/*BLAKE*/
trait Hasher:Default{fn update(&mut self,h:Hash)->&mut Self;fn finalize(self)->Hash;}
#[derive(Default)]struct H(Vec<u8>);impl Hasher for H{fn update(&mut self,h:Hash)->&mut Self{self.0.extend(h.0);self}fn finalize(self)->Hash{Hash(keyed(b"SeqCommitActiveNode",&self.0))}}
#[derive(Default)]struct CH(Vec<u8>);impl Hasher for CH{fn update(&mut self,h:Hash)->&mut Self{self.0.extend(h.0);self}fn finalize(self)->Hash{Hash(keyed(b"SeqCommitActiveCollapsedNode",&self.0))}}
/*HASH_NODE*/
/*BIT_AT*/
/*HASH_TRAIT*/
impl SmtHasher for H{type CollapsedHasher=CH;const EMPTY_HASHES:[Hash;257]=/*EMPTY*/;}
mod store{use super::*;use std::convert::Infallible;/*STORE*/}
use store::*;
/*TREE*/
type LaneKey=Hash;type LaneTipHash=Hash;type BlockHash=Hash;type StoreResult<T>=Result<T,()>;
#[derive(Clone,Copy,PartialEq,Eq)]enum ScoreIndexKind{LeafUpdate,Structural}
mod keys{pub(super) use super::ScoreIndexKind;}
#[derive(Clone)]struct Mark{score:u64,block:Hash,kind:ScoreIndexKind,keys:Vec<Hash>,max_depth:u8}
struct ScoreValue{lane_keys:Vec<Hash>,max_depth:u8}
struct ScoreEntry{score:u64,block:Hash,value:ScoreValue}
impl ScoreEntry{fn blue_score(&self)->u64{self.score}fn block_hash(&self)->Hash{self.block}fn data(&self)->&ScoreValue{&self.value}}
fn hx(h:Hash)->String{h.0.iter().map(|b|format!("{b:02x}")).collect()}
fn hex(b:&[u8])->String{b.iter().map(|b|format!("{b:02x}")).collect()}
fn unhex(s:&str)->Hash{Hash(std::array::from_fn(|i|u8::from_str_radix(&s[i*2..i*2+2],16).unwrap()))}
fn lf(tip:Hash,score:u64)->Hash{let mut d=tip.0.to_vec();d.extend(score.to_le_bytes());Hash(keyed(b"SeqCommitActiveLeaf",&d))}
struct WriteBatch{ops:Vec<String>,marks:Vec<Mark>}
impl Default for WriteBatch{fn default()->Self{Self{ops:vec![],marks:vec![]}}}
struct BatchDbWriter<'a>(&'a mut WriteBatch);impl<'a> BatchDbWriter<'a>{fn new(b:&'a mut WriteBatch)->Self{Self(b)}}
struct DirectDbWriter<'a>(&'a DB);impl<'a> DirectDbWriter<'a>{fn new(db:&'a DB)->Self{Self(db)}}
#[derive(Default)]struct DB{ops:RefCell<Vec<String>>}
impl DB{fn write(&self,b:WriteBatch)->StoreResult<()>{self.ops.borrow_mut().extend(b.ops);self.ops.borrow_mut().push("BATCH".into());Ok(())}}
struct BranchStore;
impl BranchStore{
 fn put(&self,b:BatchDbWriter,depth:u8,key:Hash,score:u64,block:Hash,value:Option<Node>)->StoreResult<()>{b.0.ops.push(format!("BP:{depth}:{}:{score}:{}:{}",hx(key),hx(block),value.map(|n|hex(&n.to_bytes())).unwrap_or_default()));Ok(())}
 fn delete(&self,b:BatchDbWriter,d:u8,k:Hash,s:u64,bh:Hash)->StoreResult<()>{b.0.ops.push(format!("BD:{d}:{}:{s}:{}",hx(k),hx(bh)));Ok(())}
}
struct LaneStore;
impl LaneStore{
 fn put(&self,b:BatchDbWriter,l:Hash,s:u64,bh:Hash,tip:&Hash)->StoreResult<()>{b.0.ops.push(format!("LP:{}:{s}:{}:{}",hx(l),hx(bh),hx(*tip)));Ok(())}
 fn delete(&self,b:BatchDbWriter,l:Hash,s:u64,bh:Hash)->StoreResult<()>{b.0.ops.push(format!("LD:{}:{s}:{}",hx(l),hx(bh)));Ok(())}
}
struct ScoreIndex{marks:Vec<Mark>}
impl ScoreIndex{
 fn put(&self,b:BatchDbWriter,s:u64,k:ScoreIndexKind,bh:Hash,keys:&[Hash],md:u8)->StoreResult<()>{b.0.ops.push(format!("M:{s}:{}:{}:{md}:{}",if k==ScoreIndexKind::LeafUpdate{0}else{1},hx(bh),keys.iter().map(|x|hx(*x)).collect::<Vec<_>>().join(",")));b.0.marks.push(Mark{score:s,block:bh,kind:k,keys:keys.to_vec(),max_depth:md});Ok(())}
 fn get_all(&self,r:RangeInclusive<u64>)->impl Iterator<Item=StoreResult<ScoreEntry>>+'_ {self.marks.iter().filter(move|m|r.contains(&m.score)).map(|m|Ok(ScoreEntry{score:m.score,block:m.block,value:ScoreValue{lane_keys:m.keys.clone(),max_depth:m.max_depth}}))}
 fn delete_range(&self,w:DirectDbWriter,cutoff:u64)->StoreResult<()>{w.0.ops.borrow_mut().push(format!("RANGE:{cutoff}"));Ok(())}
}
struct Cache;impl Cache{fn insert<K,V>(&mut self,_:K,_:u64,_:Hash,_:V){}}
struct Lock(Mutex<Cache>);impl Lock{fn lock(&self)->std::sync::MutexGuard<'_,Cache>{self.0.lock().unwrap()}}
struct BranchEntity{depth:u8,node_key:Hash}
struct SmtStores{branch_version:BranchStore,lane_version:LaneStore,score_index:ScoreIndex,branch_cache:Lock,lane_cache:Lock,evict:RefCell<Vec<u64>>}
struct PruneEntry{lane_key:Hash,blue_score:u64,block_hash:Hash,max_depth:u8}
#[macro_export]macro_rules! noop{($($x:tt)*)=>{}}
mod log{pub(crate) use crate::noop as info;}
impl SmtStores{
 fn evict_caches_below_score(&self,s:u64){self.evict.borrow_mut().push(s);}
 /*PRUNE*/
 /*CHUNK*/
}
struct BlockLaneChanges{blue_score:u64,changes:BTreeMap<LaneKey,Option<LaneTipHash>>}
impl BlockLaneChanges{/*LANECHANGES*/}
struct SmtBuild{root:Hash,node_changes:SmtNodeChanges,lane_changes:BlockLaneChanges,payload_and_ctx_digest:Hash,active_lanes_count:u64,inactivity_shortcut_block:Hash}
impl SmtBuild{/*FLUSH*/}
fn read_case(line:&str)->(u64,Hash,Vec<LeafUpdate>,Vec<(Hash,Option<Hash>)>,Hash,Hash,SmtNodeChanges){
 let x:Vec<_>=line.split_whitespace().collect();let mut i=0;let score=x[i].parse().unwrap();i+=1;let block=unhex(x[i]);i+=1;let n:usize=x[i].parse().unwrap();i+=1;let mut old=vec![];for _ in 0..n{old.push(LeafUpdate{key:unhex(x[i]),leaf_hash:unhex(x[i+1])});i+=2}
 let n:usize=x[i].parse().unwrap();i+=1;let mut touches=vec![];for _ in 0..n{touches.push((unhex(x[i]),if x[i+1]=="-"{None}else{Some(unhex(x[i+1]))}));i+=2}
 let mut st=BTreeSmtStore::new();
 let (before,changes)=compute_root_update::<H,_>(&st,H::empty_root(),SortedLeafUpdates::from_unsorted(old.clone())).unwrap();
 for (k,n) in changes{st.insert_node(k,n)}
 let up=touches.iter().map(|(key,tip)|LeafUpdate{key:*key,leaf_hash:tip.map(|h|lf(h,score)).unwrap_or(ZERO_HASH)}).collect::<Vec<_>>();
 let (after,delta)=compute_root_update::<H,_>(&st,before,SortedLeafUpdates::from_unsorted(up.clone())).unwrap();
 let mut full=old.iter().map(|x|(x.key,x.leaf_hash)).collect::<BTreeMap<_,_>>();
 for x in up{if x.leaf_hash==ZERO_HASH{full.remove(&x.key);}else{full.insert(x.key,x.leaf_hash);}}
 let (expected,_)=compute_root_update::<H,_>(&BTreeSmtStore::new(),H::empty_root(),SortedLeafUpdates::from_unsorted(full.into_iter().map(|(key,leaf_hash)|LeafUpdate{key,leaf_hash}))).unwrap();
 (score,block,old,touches,after,expected,delta)
}
fn main(){
 let stdin=io::stdin();let mut l=stdin.lock().lines();let cutoff:u64=l.next().unwrap().unwrap().parse().unwrap();
 let mut stores=SmtStores{branch_version:BranchStore,lane_version:LaneStore,score_index:ScoreIndex{marks:vec![]},branch_cache:Lock(Mutex::new(Cache)),lane_cache:Lock(Mutex::new(Cache)),evict:RefCell::new(vec![])};
 for line in l{
  let (score,block,old,touches,after,expected,delta)=read_case(&line.unwrap());
  let before=compute_root_update::<H,_>(&BTreeSmtStore::new(),H::empty_root(),SortedLeafUpdates::from_unsorted(old)).unwrap().0;
  if after!=expected{println!("ROOT_MISMATCH:{}:{}:{}",hx(before),hx(after),hx(expected));continue}
  let mut lc=BlockLaneChanges::new(score);for (k,t) in touches{if let Some(t)=t{lc.update(k,t)}else{lc.expire(k)}}
  let b=SmtBuild{root:after,node_changes:delta,lane_changes:lc,payload_and_ctx_digest:ZERO_HASH,active_lanes_count:0,inactivity_shortcut_block:ZERO_HASH};
  let mut batch=WriteBatch::default();let root=b.flush(&stores,&mut batch,score,block).unwrap();assert_eq!(root,after);
  println!("{}|{}|{}",hx(before),hx(after),batch.ops.join(";"));stores.score_index.marks.extend(batch.marks);
 }
 stores.score_index.marks.sort_by_key(|m|(std::cmp::Reverse(m.score),if m.kind==ScoreIndexKind::LeafUpdate{0}else{1},m.block));
 let db=DB::default();stores.prune(&db,cutoff);println!("PRUNE|{}|{}",db.ops.borrow().join(";"),stores.evict.borrow().iter().map(|n|n.to_string()).collect::<Vec<_>>().join(","));
}
