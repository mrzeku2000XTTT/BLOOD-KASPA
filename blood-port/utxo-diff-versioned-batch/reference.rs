#![allow(private_interfaces,private_bounds,dead_code)]
// Original high-level batch methods and physical BatchDbWriter run
// unchanged against a synthetic in-memory DB, cache and operation log.
// Value serializer adapter returns previously independently encoded
// fixture bytes; not real bincode or RocksDB.
use std::{collections::BTreeMap,cell::RefCell,fmt,sync::Arc,io::{self,BufRead}};
trait Array{type Item;}impl Array for [u8;36]{type Item=u8;}type SmallVec<T>=Vec<<T as Array>::Item>;
include!("dbkey.rs");
include!("registry.rs");
include!("version.rs");
impl fmt::Display for DbKey{fn fmt(&self,f:&mut fmt::Formatter<'_>)->fmt::Result{write!(f,"{}",hx(self.as_ref()))}}
impl fmt::Debug for DbKey{fn fmt(&self,f:&mut fmt::Formatter<'_>)->fmt::Result{fmt::Display::fmt(self,f)}}
#[derive(Debug)]enum StoreError{HashAlreadyExists(Hash),Unexpected}
#[derive(Clone,Copy,PartialEq,Eq,PartialOrd,Ord,Debug)]struct Hash([u8;32]);impl AsRef<[u8]> for Hash{fn as_ref(&self)->&[u8]{&self.0}}
struct UtxoDiff(Vec<u8>);trait Serialize{fn bytes(&self)->Vec<u8>;}impl Serialize for Arc<UtxoDiff>{fn bytes(&self)->Vec<u8>{self.0.clone()}}
mod bincode{pub fn serialize<T:super::Serialize>(x:&T)->Result<Vec<u8>,super::StoreError>{Ok(x.bytes())}}
mod rocksdb{pub struct PrefixRange<'a>(pub &'a [u8]);pub type Error=super::StoreError;}
enum Direction{Forward}enum IteratorMode<'a>{From(&'a [u8],Direction)}
#[derive(Default)]struct ReadOptions{prefix:Vec<u8>}
impl ReadOptions{fn set_iterate_range(&mut self,x:rocksdb::PrefixRange<'_>){self.prefix=x.0.to_vec()}}
struct DB(BTreeMap<Vec<u8>,Vec<u8>>);
impl DB{
 fn get_pinned<K:AsRef<[u8]>>(&self,k:K)->Result<Option<Vec<u8>>,StoreError>{Ok(self.0.get(k.as_ref()).cloned())}
 fn iterator_opt(&self,m:IteratorMode<'_>,o:ReadOptions)->impl Iterator<Item=Result<(Vec<u8>,Vec<u8>),StoreError>>+'_{
  let IteratorMode::From(start,_)=m;let start=start.to_vec();self.0.iter().filter(move |(k,_)|k.as_slice()>=start.as_slice()&&k.starts_with(&o.prefix)).map(|(k,v)|Ok((k.clone(),v.clone())))
 }
}
struct Cache<K,V>(RefCell<BTreeMap<K,V>>);
impl<K:Ord,V> Cache<K,V>{
 fn contains_key(&self,k:&K)->bool{self.0.borrow().contains_key(k)}
 fn insert(&self,k:K,v:V){self.0.borrow_mut().insert(k,v);}
 fn remove(&self,k:&K){self.0.borrow_mut().remove(k);}
}
struct CachedDbAccess<TKey,TData>{db:DB,cache:Cache<TKey,TData>,prefix:Vec<u8>,version_suffix:Option<u8>}
include!("access.rs");
#[derive(Default)]struct WriteBatch{ops:Vec<(Vec<u8>,Option<Vec<u8>>)>}
impl WriteBatch{
 fn put<K:AsRef<[u8]>,V:AsRef<[u8]>>(&mut self,k:K,v:V){self.ops.push((k.as_ref().to_vec(),Some(v.as_ref().to_vec())))}
 fn delete<K:AsRef<[u8]>>(&mut self,k:K){self.ops.push((k.as_ref().to_vec(),None))}
 fn delete_range<K:AsRef<[u8]>>(&mut self,_:K,_:K){unreachable!()}
}
include!("writer.rs");
struct DbUtxoDiffsStore{access:CachedDbAccess<Hash,Arc<UtxoDiff>>}
include!("store.rs");
fn unhex(s:&str)->Vec<u8>{if s=="-"{return vec![]};(0..s.len()).step_by(2).map(|i|u8::from_str_radix(&s[i..i+2],16).unwrap()).collect()}
fn hx(b:&[u8])->String{if b.is_empty(){return "-".into()}b.iter().map(|v|format!("{v:02x}")).collect()}
fn join(v:Vec<String>)->String{if v.is_empty(){"-".into()}else{v.join(",")}}
fn main(){
 assert_eq!(DatabaseStorePrefixes::UtxoDiffs as u8,25);assert_eq!(POST_TOCCATA_UTXO_DIFFS_VERSION,1);
 let mut it=io::stdin().lock().lines().map(|x|x.unwrap());while let Some(s)=it.next(){
  let v:Vec<&str>=s.split_whitespace().collect();let n:usize=v[0].parse().unwrap();let m:usize=v[1].parse().unwrap();
  let mut rows=BTreeMap::new();for _ in 0..n{let l=it.next().unwrap();let x:Vec<_>=l.split_whitespace().collect();assert!(rows.insert(unhex(x[0]),unhex(x[1])).is_none())}
  let a=DbUtxoDiffsStore{access:CachedDbAccess{db:DB(rows.clone()),cache:Cache(RefCell::new(BTreeMap::new())),prefix:vec![25],version_suffix:Some(1)}};
  let mut w=WriteBatch::default();let mut result=vec![];
  for _ in 0..m{let l=it.next().unwrap();let x:Vec<_>=l.split_whitespace().collect();let hash=Hash(unhex(x[1]).try_into().unwrap());
   let r=match x[0]{
    "I"=>a.insert_batch(&mut w,hash,Arc::new(UtxoDiff(unhex(x[2])))),
    "D"=>a.delete_batch(&mut w,hash),
    // Explicit lower-level order. Upstream has no automatic migration
    // for this store; this is direct original BatchDbWriter comparison.
    "M"=>(||{let mut b=BatchDbWriter::new(&mut w);let legacy=DbKey::new(&[25],hash);let live=DbKey::new_with_suffix(&[25],hash,[1]);b.delete(&live)?;b.delete(&legacy)?;b.put(&live,unhex(x[2]))})(),
    _=>unreachable!()
   };result.push(match r{Ok(())=>"ok".into(),Err(StoreError::HashAlreadyExists(_))=>"exists".into(),Err(_)=>"bad".into()});
  }
  let pre=join(a.access.db.0.iter().map(|(k,v)|format!("{}:{}",hx(k),hx(v))).collect());
  let cache=join(a.access.cache.0.borrow().keys().map(|k|hx(k.as_ref())).collect());
  // Synthetic only, optionally show exact queued byte operations applied.
  for (k,v)in &w.ops{if let Some(v)=v{rows.insert(k.clone(),v.clone());}else{rows.remove(k);}}
  let post=join(rows.iter().map(|(k,v)|format!("{}:{}",hx(k),hx(v))).collect());
  println!("{} {} {} {} {}",join(result),join(w.ops.iter().map(|(k,v)|v.as_ref().map_or_else(||format!("d:{}",hx(k)),|v|format!("p:{}:{}",hx(k),hx(v)))).collect()),pre,cache,post)
 }
}
