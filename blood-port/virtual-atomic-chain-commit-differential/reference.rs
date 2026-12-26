// Original selected chain store/physical UTXO and virtual commit methods
// over explicit in-memory byte DB and cache adapters. Not RocksDB.
#![allow(dead_code,unused_imports,unused_variables)]
extern crate self as kaspa_hashes;
use std::{collections::{BTreeMap,HashMap},cell::{Cell,RefCell},rc::Rc,sync::Arc,fmt,ops::Deref};
#[derive(Clone,Copy,Eq,PartialEq,Ord,PartialOrd,Debug,Hash)]
struct Hash([u8;32]);
impl Hash{fn as_bytes(self)->[u8;32]{self.0}}
impl AsRef<[u8]> for Hash{fn as_ref(&self)->&[u8]{&self.0}}
impl fmt::Display for Hash{fn fmt(&self,f:&mut fmt::Formatter<'_>)->fmt::Result{for b in self.0{write!(f,"{b:02x}")?}Ok(())}}
const HASH_SIZE:usize=32;const UTXO_KEY_SIZE:usize=36;
#[derive(Clone,Copy,Eq,PartialEq,Ord,PartialOrd,Debug,Hash)]
struct TransactionOutpoint{transaction_id:Hash,index:u32}
include!("key.rs");include!("utxo_key.rs");
#[derive(Clone,Debug,Eq,PartialEq)]struct UtxoEntry{amount:u64,daa:u64,coinbase:bool,version:u16,script:Vec<u8>}
type Rows=BTreeMap<TransactionOutpoint,UtxoEntry>;
#[derive(Clone,Debug,Eq,PartialEq)]struct UtxoDiff{add:Rows,remove:Rows}
trait ImmutableUtxoDiff{fn added(&self)->&Rows;fn removed(&self)->&Rows;}
impl ImmutableUtxoDiff for UtxoDiff{fn added(&self)->&Rows{&self.add}fn removed(&self)->&Rows{&self.remove}}
#[derive(Clone,Debug,Eq,PartialEq)]struct ChainPath{added:Vec<Hash>,removed:Vec<Hash>}
#[derive(Clone,Debug,Eq,PartialEq)]struct VirtualState{selected:Hash,daa:u64,bits:u32,pmt:u64,blue:u64,root:Hash,seq:Hash,state_pin:Hash}
trait Serialize{fn bytes(&self)->Vec<u8>;}
impl Serialize for Hash{fn bytes(&self)->Vec<u8>{self.0.to_vec()}}
impl Serialize for u64{fn bytes(&self)->Vec<u8>{self.to_le_bytes().to_vec()}}
impl Serialize for Arc<UtxoEntry>{fn bytes(&self)->Vec<u8>{let mut b=self.amount.to_le_bytes().to_vec();b.extend(self.version.to_le_bytes());blob(&mut b,&self.script);le(&mut b,self.daa);b.push(self.coinbase as u8);b.push(0);b}}
impl Serialize for Arc<VirtualState>{fn bytes(&self)->Vec<u8>{
 // Explicit semantic projection, NOT full original VirtualState bincode.
 let mut b=b"KBVSTM01".to_vec();b.extend(self.selected.0);le(&mut b,self.daa);b.extend(self.bits.to_le_bytes());le(&mut b,self.pmt);le(&mut b,self.blue);b.extend(self.root.0);
 // Original SeqCommit is one sequence element, not raw Hash.
 le(&mut b,1);b.extend(self.seq.0);b.extend(self.state_pin.0);b
}}
mod bincode{use super::*;pub fn serialize<T:Serialize>(v:&T)->StoreResult<Vec<u8>>{Ok(v.bytes())}}
fn le(b:&mut Vec<u8>,n:u64){b.extend(n.to_le_bytes())}fn blob(b:&mut Vec<u8>,x:&[u8]){le(b,x.len()as u64);b.extend(x)}
#[derive(Debug,Clone)]struct DbError;
#[derive(Debug,Clone)]struct StoreError;impl From<DbError> for StoreError{fn from(_:DbError)->Self{Self}}
type StoreResult<T>=Result<T,StoreError>;
#[derive(Clone,Debug)]enum Op{Put(Vec<u8>,Vec<u8>),Delete(Vec<u8>),Range(Vec<u8>,Vec<u8>)}
#[derive(Default)]struct WriteBatch(Vec<Op>);
impl WriteBatch{
 fn put<K:AsRef<[u8]>,V:AsRef<[u8]>>(&mut self,k:K,v:V){self.0.push(Op::Put(k.as_ref().to_vec(),v.as_ref().to_vec()))}
 fn delete<K:AsRef<[u8]>>(&mut self,k:K){self.0.push(Op::Delete(k.as_ref().to_vec()))}
 fn delete_range<K:AsRef<[u8]>>(&mut self,a:K,b:K){self.0.push(Op::Range(a.as_ref().to_vec(),b.as_ref().to_vec()))}
}
trait DbWriter{fn put<K:AsRef<[u8]>,V:AsRef<[u8]>>(&mut self,k:K,v:V)->Result<(),DbError>;fn delete<K:AsRef<[u8]>>(&mut self,k:K)->Result<(),DbError>;fn delete_range<K:AsRef<[u8]>>(&mut self,a:K,b:K)->Result<(),DbError>;}
include!("writer.rs");
struct DbKey(Vec<u8>);
impl DbKey{
 fn new<K:AsRef<[u8]>>(p:&[u8],k:K)->Self{Self([p,k.as_ref()].concat())}
 fn add_suffix<const N:usize>(&mut self,s:[u8;N]){self.0.extend(s)}
}
impl AsRef<[u8]> for DbKey{fn as_ref(&self)->&[u8]{&self.0}}
#[derive(Clone)]struct Cache<K,V>(Rc<RefCell<HashMap<K,V>>>);
impl<K:Eq+std::hash::Hash+Clone,V:Clone> Cache<K,V>{
 fn new()->Self{Self(Rc::new(RefCell::new(HashMap::new())))}
 fn insert(&self,k:K,v:V){self.0.borrow_mut().insert(k,v);}
 fn insert_many(&self,it:&mut impl Iterator<Item=(K,V)>){for(k,v)in it{self.insert(k,v)}}
 fn remove(&self,k:&K){self.0.borrow_mut().remove(k);}
 fn remove_many(&self,it:&mut impl Iterator<Item=K>){for k in it{self.remove(&k)}}
 fn get(&self,k:&K)->StoreResult<V>{self.0.borrow().get(k).cloned().ok_or(StoreError)}
}
#[derive(Clone)]struct CachedDbAccess<TKey,TData>{cache:Cache<TKey,TData>,prefix:Vec<u8>,version_suffix:Option<u8>}
impl<K:Eq+std::hash::Hash+Clone,V:Clone> CachedDbAccess<K,V>{
 fn new(prefix:u8)->Self{Self{cache:Cache::new(),prefix:vec![prefix],version_suffix:None}}
 fn read(&self,k:K)->StoreResult<V>{self.cache.get(&k)}
}
include!("access.rs");
struct RwLock<T>(RefCell<T>);impl<T> RwLock<T>{fn write(&self)->std::cell::RefMut<'_,T>{self.0.borrow_mut()}}
#[derive(Clone)]struct CachedDbItem<T>{live_key:Vec<u8>,cached_item:Rc<RwLock<Option<T>>>}
impl<T:Clone> CachedDbItem<T>{fn new(key:Vec<u8>,v:T)->Self{Self{live_key:key,cached_item:Rc::new(RwLock(RefCell::new(Some(v))))}}fn read(&self)->StoreResult<T>{self.cached_item.0.borrow().clone().ok_or(StoreError)}}
include!("item.rs");
#[derive(Clone)]struct DbUtxoSetStore{access:CachedDbAccess<UtxoKey,Arc<UtxoEntry>>}
include!("utxo_store.rs");
#[derive(Clone)]struct Lkg(Rc<RefCell<Arc<VirtualState>>>);impl Lkg{fn store(&self,v:Arc<VirtualState>){*self.0.borrow_mut()=v;}}
#[derive(Clone)]struct DbVirtualStateStore{lkg_virtual_state:Lkg,access:CachedDbItem<Arc<VirtualState>>}
include!("virtual_store.rs");
#[derive(Clone)]struct DbSelectedChainStore{access_hash_by_index:CachedDbAccess<U64Key,Hash>,access_index_by_hash:CachedDbAccess<Hash,u64>,access_highest_index:CachedDbItem<u64>}
include!("chain.rs");
#[derive(Clone)]struct VirtualStores{utxo_set:DbUtxoSetStore,state:DbVirtualStateStore}
struct RwLockUpgradableReadGuard<'a,T>(&'a T);impl<T:Clone> RwLockUpgradableReadGuard<'_,T>{fn upgrade(g:Self)->T{g.0.clone()}}
struct SelectedLock(DbSelectedChainStore);impl SelectedLock{fn write(&self)->DbSelectedChainStore{self.0.clone()}}
type Physical=BTreeMap<Vec<u8>,Vec<u8>>;
struct Db{rows:RefCell<Physical>,fail:Cell<bool>,attempt:RefCell<Vec<Op>>,commits:Cell<usize>}
impl Db{
 fn write(&self,b:WriteBatch)->Result<(),DbError>{*self.attempt.borrow_mut()=b.0.clone();if self.fail.get(){return Err(DbError)}
  let mut copy=self.rows.borrow().clone();for op in b.0{match op{Op::Put(k,v)=>{copy.insert(k,v);},Op::Delete(k)=>{copy.remove(&k);},Op::Range(a,b)=>{copy.retain(|k,_|!(k>=&a&&k<&b));}}}*self.rows.borrow_mut()=copy;self.commits.set(self.commits.get()+1);Ok(())}
}
struct Processor{db:Db,selected_chain_store:SelectedLock}
include!("commit.rs");
struct Reach{parents:HashMap<Hash,Hash>,genesis:Hash}
impl Reach{
 fn path(&self,from:Hash,to:Hash,inclusive:bool)->Vec<Hash>{let mut p=vec![];let mut n=from;while n!=to{p.push(n);n=self.parents[&n]}if inclusive{p.push(to)}p}
 fn default_backward_chain_iterator(&self,from:Hash)->std::vec::IntoIter<Hash>{self.path(from,self.genesis,true).into_iter()}
 fn is_chain_ancestor_of(&self,p:Hash,c:Hash)->bool{self.path(c,self.genesis,true).contains(&p)}
 fn backward_chain_iterator(&self,to:Hash,c:Hash,b:bool)->std::vec::IntoIter<Hash>{self.path(to,c,b).into_iter()}
 fn forward_chain_iterator(&self,c:Hash,to:Hash,b:bool)->std::vec::IntoIter<Hash>{let mut a=self.path(to,c,b);a.reverse();a.into_iter()}
}
trait CollectVec:Iterator+Sized{fn collect_vec(self)->Vec<Self::Item>{self.collect()}}impl<T:Iterator> CollectVec for T{}
struct Traversal{reachability_service:Reach}
include!("traversal.rs");
#[link(name="crypto")]unsafe extern "C"{fn SHA256(p:*const u8,n:usize,d:*mut u8)->*mut u8;}
fn sha(b:&[u8])->Hash{let mut h=[0;32];assert!(!unsafe{SHA256(b.as_ptr(),b.len(),h.as_mut_ptr())}.is_null());Hash(h)}
fn raw(p:&TransactionOutpoint,r:&UtxoEntry)->Vec<u8>{let mut b=p.transaction_id.0.to_vec();b.extend(p.index.to_le_bytes());le(&mut b,r.daa);le(&mut b,r.amount);b.push(r.coinbase as u8);b.extend(r.version.to_le_bytes());blob(&mut b,&r.script);b}
fn records(rows:&Rows)->Vec<u8>{let mut v:Vec<_>=rows.iter().map(|(p,r)|raw(p,r)).collect();v.sort_by(|a,b|a[..36].cmp(&b[..36]));let mut b=vec![];le(&mut b,v.len()as u64);for r in v{blob(&mut b,&r)}b}
fn diff(a:&Rows,b:&Rows)->UtxoDiff{UtxoDiff{add:b.iter().filter(|(k,v)|a.get(*k)!=Some(*v)).map(|(k,v)|(*k,v.clone())).collect(),remove:a.iter().filter(|(k,v)|b.get(*k)!=Some(*v)).map(|(k,v)|(*k,v.clone())).collect()}}
fn dpin(d:&UtxoDiff)->Hash{let mut b=records(&d.add);b.extend(records(&d.remove));sha(&b)}
fn physical(rows:&Rows,chain:&[Hash])->Physical{
 let mut p=Physical::new();for(k,v)in rows{let key=UtxoKey::from(*k);p.insert([&[27],key.as_ref()].concat(),Arc::new(v.clone()).bytes());}
 for(i,h)in chain.iter().enumerate(){p.insert([&[20],&(i as u64).to_le_bytes()[..]].concat(),h.bytes());p.insert([&[21],h.as_ref()].concat(),(i as u64).bytes());}
 p.insert(vec![22],((chain.len()-1)as u64).bytes());p
}
fn physical_pin(p:&Physical)->Hash{let mut b=vec![];le(&mut b,p.len()as u64);for(k,v)in p{blob(&mut b,k);blob(&mut b,v)}sha(&b)}
struct Point{v:Arc<VirtualState>,chain:Vec<Hash>,rows:Rows}
fn build(old:&Point,fail:bool)->(Processor,VirtualStores){
 let mut ph=physical(&old.rows,&old.chain);ph.insert(vec![28,1],old.v.bytes());
 let ux=DbUtxoSetStore{access:CachedDbAccess::new(27)};for(k,r)in &old.rows{ux.access.cache.insert((*k).into(),Arc::new(r.clone()))}
 let vs=DbVirtualStateStore{lkg_virtual_state:Lkg(Rc::new(RefCell::new(old.v.clone()))),access:CachedDbItem::new(vec![28,1],old.v.clone())};
 let sc=DbSelectedChainStore{access_hash_by_index:CachedDbAccess::new(20),access_index_by_hash:CachedDbAccess::new(21),access_highest_index:CachedDbItem::new(vec![22],(old.chain.len()-1)as u64)};
 for(i,h)in old.chain.iter().enumerate(){sc.access_hash_by_index.cache.insert((i as u64).into(),*h);sc.access_index_by_hash.cache.insert(*h,i as u64);}
 (Processor{db:Db{rows:RefCell::new(ph),fail:Cell::new(fail),attempt:RefCell::new(vec![]),commits:Cell::new(0)},selected_chain_store:SelectedLock(sc)},VirtualStores{utxo_set:ux,state:vs})
}
fn cache_check(p:&Processor,v:&VirtualStores,new:&Point){
 let sc=&p.selected_chain_store.0;assert_eq!(sc.get_tip().unwrap(),((new.chain.len()-1)as u64,*new.chain.last().unwrap()));
 assert_eq!(sc.access_index_by_hash.cache.0.borrow().len(),new.chain.len());assert_eq!(sc.access_hash_by_index.cache.0.borrow().len(),new.chain.len());
 for(i,h)in new.chain.iter().enumerate(){assert_eq!(sc.get_by_hash(*h).unwrap(),i as u64);assert_eq!(sc.get_by_index(i as u64).unwrap(),*h)}
 assert_eq!(v.utxo_set.access.cache.0.borrow().len(),new.rows.len());for(k,r)in &new.rows{assert_eq!(&*v.utxo_set.access.read((*k).into()).unwrap(),r)}
 assert_eq!(*v.state.lkg_virtual_state.0.borrow(),new.v);assert_eq!(v.state.access.read().unwrap(),new.v);
}
fn next<'a>(i:&mut std::str::SplitWhitespace<'a>)->&'a str{i.next().unwrap()}
fn num(i:&mut std::str::SplitWhitespace<'_>)->usize{next(i).parse().unwrap()}
fn hx(s:&str)->Vec<u8>{assert_eq!(s.len()%2,0);(0..s.len()/2).map(|i|u8::from_str_radix(&s[2*i..2*i+2],16).unwrap()).collect()}
fn hash(i:&mut std::str::SplitWhitespace<'_>)->Hash{Hash(hx(next(i)).try_into().unwrap())}
fn u(b:&[u8])->u64{let mut v=[0;8];v[..b.len()].copy_from_slice(b);u64::from_le_bytes(v)}
fn decode(b:&[u8])->(TransactionOutpoint,UtxoEntry){
 assert!(b.len()>=63&&u(&b[55..63])as usize==b.len()-63);(TransactionOutpoint{transaction_id:Hash(b[..32].try_into().unwrap()),index:u(&b[32..36])as u32},UtxoEntry{daa:u(&b[36..44]),amount:u(&b[44..52]),coinbase:b[52]!=0,version:u(&b[53..55])as u16,script:b[63..].to_vec()})
}
fn main(){
 let args:Vec<_>=std::env::args().collect();assert_eq!(args.len(),2);let text=std::fs::read_to_string(&args[1]).unwrap();let mut it=text.split_whitespace();assert_eq!(next(&mut it),"KBVCREF1");
 let n=num(&mut it);let mut ids=vec![];let mut parents=HashMap::new();for j in 0..n{let h=hash(&mut it);let p=num(&mut it);if j>0{parents.insert(h,ids[p]);}ids.push(h)}
 let tr=Traversal{reachability_service:Reach{parents,genesis:ids[0]}};let count=num(&mut it);let mut points=HashMap::new();
 for _ in 0..count{let row=num(&mut it);let root=hash(&mut it);let seq=hash(&mut it);let daa=num(&mut it)as u64;let bits=num(&mut it)as u32;let pmt=num(&mut it)as u64;let blue=num(&mut it)as u64;let state_pin=hash(&mut it);let len=num(&mut it);let chain=(0..len).map(|_|ids[num(&mut it)]).collect::<Vec<_>>();let n=num(&mut it);let rows:Rows=(0..n).map(|_|decode(&hx(next(&mut it)))).collect();assert_eq!(rows.len(),n);assert_eq!(sha(&records(&rows)),state_pin);points.insert(row,Point{v:Arc::new(VirtualState{selected:ids[row],daa,bits,pmt,blue,root,seq,state_pin}),chain,rows});}
 let routes=num(&mut it);
 for _ in 0..routes{
  let x=num(&mut it);let y=num(&mut it);let split=num(&mut it);let r=num(&mut it);let rem=(0..r).map(|_|ids[num(&mut it)]).collect::<Vec<_>>();let a=num(&mut it);let add=(0..a).map(|_|ids[num(&mut it)]).collect::<Vec<_>>();let da=num(&mut it);let dr=num(&mut it);let expected_diff=hash(&mut it);let before=hash(&mut it);let after=hash(&mut it);let ops=num(&mut it);
  let old=&points[&x];let new=&points[&y];let path=tr.calculate_chain_path(ids[x],ids[y],None);assert_eq!(path.removed,rem);assert_eq!(path.added,add);assert_eq!(old.chain[old.chain.len()-r-1],ids[split]);
  let d=diff(&old.rows,&new.rows);assert_eq!((d.add.len(),d.remove.len()),(da,dr));assert_eq!(dpin(&d),expected_diff);
  let oldph=physical(&old.rows,&old.chain);let newph=physical(&new.rows,&new.chain);assert_eq!(physical_pin(&oldph),before);assert_eq!(physical_pin(&newph),after);
  let(p,v)=build(old,false);p.commit_virtual_state(RwLockUpgradableReadGuard(&v),new.v.clone(),&d,&path);
  assert_eq!(p.db.commits.get(),1);assert_eq!(p.db.attempt.borrow().len(),ops);let mut afterfull=newph.clone();afterfull.insert(vec![28,1],new.v.bytes());assert_eq!(*p.db.rows.borrow(),afterfull);cache_check(&p,&v,new);
  println!("ACTUAL {} -> {} split {} remove_path {} add_path {} remove_utxo {} add_utxo {} operations {} physical {}",x,y,split,r,a,dr,da,ops,after);
  let(p,v)=build(old,true);let mut beforefull=oldph.clone();beforefull.insert(vec![28,1],old.v.bytes());let orig=std::panic::take_hook();std::panic::set_hook(Box::new(|_|{}));let fail=std::panic::catch_unwind(std::panic::AssertUnwindSafe(||p.commit_virtual_state(RwLockUpgradableReadGuard(&v),new.v.clone(),&d,&path)));std::panic::set_hook(orig);assert!(fail.is_err());assert_eq!(p.db.commits.get(),0);assert_eq!(*p.db.rows.borrow(),beforefull);assert_eq!(p.db.attempt.borrow().len(),ops);cache_check(&p,&v,new);
  println!("CONTROL {} -> {} failed atomic model DB old; cache and LKG attempted new",x,y);
 }
 assert!(it.next().is_none());
 // The low-level selected chain writer trusts caller suffix/path.
 // Wrongly remove common row602 instead of tip603. Original method
 // writes without validating path; resulting map contradicts actual chain.
 let old=&points[&603];let (p,_)=build(old,false);let wrong=ChainPath{removed:vec![ids[602]],added:vec![ids[604]]};
 let mut sc=p.selected_chain_store.write();let mut b=WriteBatch::default();assert!(sc.apply_changes(&mut b,&wrong).is_ok());p.db.write(b).unwrap();
 assert!(sc.get_by_index(0).is_err());assert_eq!(sc.get_by_index(1).unwrap(),ids[604]);assert_eq!(sc.get_by_hash(ids[603]).unwrap(),1);println!("CONTROL original low-level incorrect non-tip suffix creates inconsistent inverse; caller authority mandatory");
}
