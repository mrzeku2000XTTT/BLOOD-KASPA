use std::{collections::HashMap,ops::Deref,sync::{Arc,atomic::{AtomicU64,Ordering}},cell::RefCell,io::{self,BufRead},fmt};
type Hash=[u8;32];
type TransactionOutpoint=(Hash,u32);
#[derive(Clone,Debug,Eq,PartialEq)]struct UtxoEntry{amount:u64,block_daa_score:u64}
#[derive(Clone,Debug)]enum UtxoAlgebraError{DuplicateRemovePoint(TransactionOutpoint),DuplicateAddPoint(TransactionOutpoint)}
type UtxoResult<T>=Result<T,UtxoAlgebraError>;
/*COLLECTION*/
pub trait ImmutableUtxoDiff{fn added(&self)->&UtxoCollection;fn removed(&self)->&UtxoCollection;}
#[derive(Clone,Default,Debug,PartialEq,Eq)]struct UtxoDiff{add:UtxoCollection,remove:UtxoCollection}
impl ImmutableUtxoDiff for UtxoDiff{fn added(&self)->&UtxoCollection{&self.add}fn removed(&self)->&UtxoCollection{&self.remove}}
/*REVERSE_STRUCT*/
impl UtxoDiff{
/*REVERSE*/
/*COMPOSE*/
}
/*STATUS*/
use BlockStatus::{StatusDisqualifiedFromChain,StatusUTXOValid};
fn hash(s:&str)->Hash{let mut h=[0;32];for i in 0..32{h[i]=u8::from_str_radix(&s[i*2..i*2+2],16).unwrap()}h}
fn hx(h:&Hash)->String{h.iter().map(|b|format!("{b:02x}")).collect()}
fn read_side(f:&mut std::str::SplitWhitespace<'_>)->UtxoCollection{
 let count:usize=f.next().unwrap().parse().unwrap();let mut map=HashMap::new();
 for _ in 0..count{let h=hash(f.next().unwrap());let i=f.next().unwrap().parse().unwrap();let daa=f.next().unwrap().parse().unwrap();let amount=f.next().unwrap().parse().unwrap();
 assert!(map.insert((h,i),UtxoEntry{amount,block_daa_score:daa}).is_none());}map
}
fn read_diff(f:&mut std::str::SplitWhitespace<'_>)->UtxoDiff{UtxoDiff{add:read_side(f),remove:read_side(f)}}
fn out_side(s:&UtxoCollection)->String{let mut rows=s.iter().collect::<Vec<_>>();rows.sort_by_key(|(k,_)|**k);rows.into_iter().map(|((h,i),v)|format!("{}:{}:{}:{}",hx(h),i,v.block_daa_score,v.amount)).collect::<Vec<_>>().join(",")}
fn out_diff(d:&UtxoDiff)->String{format!("{}|{}",out_side(&d.add),out_side(&d.remove))}
macro_rules! debug {($($t:tt)*)=>{{}}}
macro_rules! info {($($t:tt)*)=>{{}}}
#[derive(Debug)]enum StoreError{KeyNotFound(Hash)}
impl fmt::Display for StoreError{fn fmt(&self,f:&mut fmt::Formatter<'_>)->fmt::Result{write!(f,"missing")}}
struct StatusCell{rows:RefCell<HashMap<Hash,BlockStatus>>}
impl StatusCell{fn get(&self,id:Hash)->Result<BlockStatus,()>{self.rows.borrow().get(&id).copied().ok_or(())}fn read(&self)->&Self{self}fn write(&self)->&Self{self}fn upgradable_read(&self)->&Self{self}fn set(&self,id:Hash,s:BlockStatus)->Result<(),()>{self.rows.borrow_mut().insert(id,s);Ok(())}}
struct RwLockUpgradableReadGuard;impl RwLockUpgradableReadGuard{fn upgrade(s:&StatusCell)->&StatusCell{s}}
struct DiffStore{map:HashMap<Hash,Arc<UtxoDiff>>,reads:RefCell<Vec<Hash>>}
impl DiffStore{fn get(&self,h:Hash)->Result<Arc<UtxoDiff>,StoreError>{let d=self.map.get(&h).cloned().ok_or(StoreError::KeyNotFound(h))?;self.reads.borrow_mut().push(h);Ok(d)}}
struct Reach{common:Hash,old:Hash,new:Hash}
impl Reach{
fn default_backward_chain_iterator(&self,from:Hash)->std::vec::IntoIter<Hash>{assert_eq!(from,self.old);vec![from,self.common].into_iter()}
fn is_chain_ancestor_of(&self,a:Hash,b:Hash)->bool{a==b||(a==self.common&&(b==self.old||b==self.new))}
fn forward_chain_iterator(&self,from:Hash,to:Hash,_:bool)->std::vec::IntoIter<Hash>{assert_eq!(from,self.common);assert_eq!(to,self.new);vec![from,to].into_iter()}}
trait Windows:Iterator<Item=Hash>+Sized{fn tuple_windows(self)->std::vec::IntoIter<(Hash,Hash)>{let a:Vec<_>=self.collect();a.windows(2).map(|w|(w[0],w[1])).collect::<Vec<_>>().into_iter()}}
impl<T:Iterator<Item=Hash>> Windows for T{}
struct Header{hash:Hash,daa_score:u64,blue_score:u64}
struct HeadersStore;impl HeadersStore{fn get_header(&self,h:Hash)->Result<Header,()>{Ok(Header{hash:h,daa_score:0,blue_score:0})}}
struct GhostdagStore;impl GhostdagStore{fn get_data(&self,h:Hash)->Result<Hash,()>{Ok(h)}}
struct MultiStore;impl MultiStore{fn get(&self,_:Hash)->Result<u8,()>{Ok(0)}}
struct UtxoSet;impl UtxoSet{fn compose(&self,_:&UtxoDiff)->u8{0}}
struct VirtualStores{utxo_set:UtxoSet}
struct UtxoProcessingContext{mergeset_diff:UtxoDiff,multiset_hash:u8,mergeset_acceptance_data:u8,pruning_sample_from_pov:Option<Hash>}
impl UtxoProcessingContext{fn new(_:Hash,m:u8)->Self{Self{mergeset_diff:UtxoDiff::default(),multiset_hash:m,mergeset_acceptance_data:0,pruning_sample_from_pov:None}}}
struct SmtBuild;impl SmtBuild{fn lane_update_count(&self)->u64{0}}
#[derive(Default)]struct Counters{chain_block_counts:AtomicU64,lane_update_counts:AtomicU64,chain_disqualified_counts:AtomicU64}
struct VirtualProcessor{statuses_store:StatusCell,reachability_service:Reach,utxo_diffs_store:DiffStore,headers_store:HeadersStore,ghostdag_store:GhostdagStore,utxo_multisets_store:MultiStore,counters:Counters}
impl VirtualProcessor{
fn calculate_utxo_state(&self,_:&mut UtxoProcessingContext,_:&u8,_:u64){panic!("cached path only")}
fn verify_expected_utxo_state(&self,_:&mut UtxoProcessingContext,_:&u8,_:&Header)->Result<Option<SmtBuild>,UtxoAlgebraError>{panic!("cached path only")}
fn commit_utxo_state(&self,_:Hash,_:UtxoDiff,_:u8,_:u8,_:Hash,_:Option<SmtBuild>,_:u64){panic!("no commit")}
/*RELATIVE*/
}
pub fn main(){
 for l in io::stdin().lock().lines(){let l=l.unwrap();let mut f=l.split_whitespace();let op=f.next().unwrap();
 if op=="D"{let mut a=read_diff(&mut f);let b=read_diff(&mut f);match a.with_diff_in_place(&b){Ok(())=>println!("OK {}",out_diff(&a)),Err(UtxoAlgebraError::DuplicateRemovePoint(_))=>println!("R"),Err(UtxoAlgebraError::DuplicateAddPoint(_))=>println!("A")}}
 else{
 let old=hash(f.next().unwrap());let common=hash(f.next().unwrap());let new=hash(f.next().unwrap());let a=read_diff(&mut f);let b=read_diff(&mut f);
 let statuses_store=StatusCell{rows:RefCell::new(HashMap::from([(old,StatusUTXOValid),(common,StatusUTXOValid),(new,StatusUTXOValid)]))};
 let vp=VirtualProcessor{statuses_store,reachability_service:Reach{common,old,new},utxo_diffs_store:DiffStore{map:HashMap::from([(old,Arc::new(a)),(new,Arc::new(b))]),reads:RefCell::new(vec![])},headers_store:HeadersStore,ghostdag_store:GhostdagStore,utxo_multisets_store:MultiStore,counters:Counters::default()};
 let mut d=UtxoDiff::default();let to=vp.calculate_utxo_state_relatively(&VirtualStores{utxo_set:UtxoSet},&mut d,old,new);
 println!("REORG {} {} {}",hx(&to),vp.utxo_diffs_store.reads.borrow().iter().map(hx).collect::<Vec<_>>().join(","),out_diff(&d));
 }
 }
}
