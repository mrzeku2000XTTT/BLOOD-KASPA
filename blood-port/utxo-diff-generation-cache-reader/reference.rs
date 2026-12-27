// Exact extracted original methods below. Only the opaque std-only adapter
// substitutes cache inner implementation, value codec, iterator and batch.
#![allow(dead_code,private_interfaces)]
use std::{collections::BTreeMap,cell::{Cell,RefCell,Ref,RefMut},marker::PhantomData,fmt};
trait Array{type Item;}
impl Array for [u8;36]{type Item=u8;}
type SmallVec<T>=Vec<<T as Array>::Item>;
include!("dbkey.rs");
impl fmt::Display for DbKey{fn fmt(&self,f:&mut fmt::Formatter<'_>)->fmt::Result{write!(f,"{:x?}",self.as_ref())}}
impl fmt::Debug for DbKey{fn fmt(&self,f:&mut fmt::Formatter<'_>)->fmt::Result{fmt::Display::fmt(self,f)}}
#[derive(Debug)] enum StoreError{KeyNotFound(DbKey),DataInconsistency(String),BadValue}
mod rocksdb{
 pub type Error=super::StoreError;
 pub struct PrefixRange<'a>(pub &'a [u8]);
 impl PrefixRange<'_>{pub fn into_bounds(self)->(Option<Vec<u8>>,Option<Vec<u8>>){let lower=self.0.to_vec();let mut hi=lower.clone();for i in (0..hi.len()).rev(){if hi[i]!=255{hi[i]+=1;hi.truncate(i+1);return(Some(lower),Some(hi))}}(Some(lower),None)}}
}
enum Direction{Forward}
enum IteratorMode<'a>{From(&'a[u8],Direction)}
#[derive(Default)] struct ReadOptions{prefix:Vec<u8>}
impl ReadOptions{fn set_iterate_range(&mut self,x:rocksdb::PrefixRange<'_>){self.prefix=x.0.to_vec()}}
#[derive(Clone,Eq,Ord,PartialEq,PartialOrd)] struct Key(Vec<u8>);
impl AsRef<[u8]> for Key{fn as_ref(&self)->&[u8]{&self.0}}
impl fmt::Display for Key{fn fmt(&self,f:&mut fmt::Formatter<'_>)->fmt::Result{write!(f,"{:x?}",self.0)}}
trait DeserializeOwned:Sized{fn decode(b:&[u8])->Result<Self,StoreError>;}
trait Serialize{fn encode(&self)->Vec<u8>;}
#[derive(Clone,Copy,Debug,PartialEq,Eq)]struct Data(u8);
struct Legacy(u8);
impl DeserializeOwned for Data{fn decode(b:&[u8])->Result<Self,StoreError>{if b.len()==1{Ok(Data(b[0]))}else{Err(StoreError::BadValue)}}}
impl DeserializeOwned for Legacy{fn decode(b:&[u8])->Result<Self,StoreError>{if b.len()==1&&b[0]>=0xa0{Ok(Legacy(b[0]-0xa0))}else{Err(StoreError::BadValue)}}}
impl From<Legacy> for Data{fn from(x:Legacy)->Data{Data(x.0)}}
impl Serialize for Data{fn encode(&self)->Vec<u8>{vec![self.0]}}
mod bincode{pub fn deserialize<T:super::DeserializeOwned>(b:&[u8])->Result<T,super::StoreError>{T::decode(b)} pub fn serialize<T:super::Serialize>(d:&T)->Result<Vec<u8>,super::StoreError>{Ok(d.encode())}}
struct Mini{rows:RefCell<BTreeMap<Vec<u8>,Vec<u8>>>,scans:Cell<u64>}
impl Mini{
 fn iterator_opt(&self,mode:IteratorMode<'_>,opt:ReadOptions)->std::vec::IntoIter<Result<(Vec<u8>,Vec<u8>),StoreError>>{
  self.scans.set(self.scans.get()+1);let IteratorMode::From(from,_)=mode;
  let out=self.rows.borrow().iter().filter(|(k,_)|k.as_slice()>=from&&k.starts_with(&opt.prefix)).map(|(k,v)|Ok((k.clone(),v.clone()))).collect::<Vec<_>>();out.into_iter()
 }
 fn get_pinned<K:AsRef<[u8]>>(&self,k:K)->Result<Option<Vec<u8>>,StoreError>{Ok(self.rows.borrow().get(k.as_ref()).cloned())}
 fn physical_has(&self,k:&Key)->bool{let p=DbKey::new(&[25],k.clone());self.rows.borrow().keys().any(|k|k.starts_with(p.as_ref()))}
 fn apply(&self,b:WriteBatch){let mut r=self.rows.borrow_mut();for o in b.ops{match o{Op::Put(k,v)=>{r.insert(k,v);},Op::Del(k)=>{r.remove(&k);},Op::Range(lo,hi)=>{r.retain(|k,_|k<&lo||k>=&hi);}}}}
}
struct Lock<T>(RefCell<T>);impl<T> Lock<T>{fn read(&self)->Ref<'_,T>{self.0.borrow()}fn write(&self)->RefMut<'_,T>{self.0.borrow_mut()}}
struct Policy{max_size:usize,tracked:bool}
struct Inner<K,D>{map:BTreeMap<K,D>,tracked_size:u64}
impl<K:Ord,D> Inner<K,D>{fn insert(&mut self,_:&Policy,k:K,v:D){self.map.insert(k,v);self.tracked_size=self.map.len()as u64;}fn remove(&mut self,_:&Policy,k:&K)->Option<D>{let v=self.map.remove(k);self.tracked_size=self.map.len()as u64;v}}
struct Cache<TKey,TData>{inner:Lock<Inner<TKey,TData>>,policy:Policy}
include!("cache.rs");
struct CachedDbAccess<TKey,TData,TLegacy>{db:Mini,cache:Cache<TKey,TData>,prefix:Vec<u8>,version_suffix:Option<u8>,_legacy:PhantomData<TLegacy>}
include!("access.rs");
enum Op{Put(Vec<u8>,Vec<u8>),Del(Vec<u8>),Range(Vec<u8>,Vec<u8>)}
#[derive(Default)]struct WriteBatch{ops:Vec<Op>}
impl WriteBatch{
 fn put<K:AsRef<[u8]>,V:AsRef<[u8]>>(&mut self,k:K,v:V){self.ops.push(Op::Put(k.as_ref().to_vec(),v.as_ref().to_vec()))}
 fn delete<K:AsRef<[u8]>>(&mut self,k:K){self.ops.push(Op::Del(k.as_ref().to_vec()))}
 fn delete_range<K:AsRef<[u8]>>(&mut self,a:K,b:K){self.ops.push(Op::Range(a.as_ref().to_vec(),b.as_ref().to_vec()))}
}
include!("writer.rs");
fn new_store(max_size:usize)->CachedDbAccess<Key,Data,Legacy>{
 let k=|i|Key(vec![i;32]);let m=BTreeMap::from([(DbKey::new(&[25],k(1)).as_ref().to_vec(),vec![0xa7]),(DbKey::new_with_suffix(&[25],k(2),[1]).as_ref().to_vec(),vec![8]),(DbKey::new_with_suffix(&[25],k(4),[9]).as_ref().to_vec(),vec![4]),(vec![28,1],vec![99])]);
 CachedDbAccess{db:Mini{rows:RefCell::new(m),scans:Cell::new(0)},cache:Cache{inner:Lock(RefCell::new(Inner{map:BTreeMap::new(),tracked_size:0})),policy:Policy{max_size,tracked:true}},prefix:vec![25],version_suffix:Some(1),_legacy:PhantomData}
}
fn main(){
 let st=new_store(8);let k=|i|Key(vec![i;32]);let (a,b,c)=(k(1),k(2),k(3));
 assert_eq!(st.read(a.clone()).unwrap(),Data(7));assert_eq!(st.read(a.clone()).unwrap(),Data(7));assert_eq!(st.read(b.clone()).unwrap(),Data(8));
 println!("warm {} {} {}",st.db.scans.get(),st.cache.inner.read().map.len(),st.cache.inner.read().tracked_size);
 let mut q=WriteBatch::default();st.delete(BatchDbWriter::new(&mut q),a.clone()).unwrap();
 assert!(matches!(&q.ops[0],Op::Del(x)if x.len()==34&&x[33]==1));assert!(matches!(&q.ops[1],Op::Del(x)if x.len()==33));
 println!("delete {} {} {} {}",q.ops.len(),st.cache.inner.read().map.len(),st.cache.inner.read().tracked_size,st.db.physical_has(&a));
 // Uncommitted synthetic queue intentionally permits an interleaved
 // read; actual production invariants require caller write locking.
 assert_eq!(st.read(a.clone()).unwrap(),Data(7));st.db.apply(q);
 println!("queued-read {} {} {}",st.db.scans.get(),st.cache.inner.read().map.len(),st.read(a.clone()).is_ok());
 let mut q=WriteBatch::default();st.delete_all(BatchDbWriter::new(&mut q)).unwrap();
 assert!(matches!(&q.ops[0],Op::Range(a,b)if a==&[25u8]&&b==&[26u8]));
 println!("clear {} {} {} {}",q.ops.len(),st.cache.inner.read().map.len(),st.cache.inner.read().tracked_size,st.db.physical_has(&b));
 st.db.apply(q);assert!(st.read(b.clone()).is_err());assert_eq!(st.db.rows.borrow().get(&vec![28,1]),Some(&vec![99]));
 println!("after-clear {} {} {}",st.db.scans.get(),st.cache.inner.read().map.len(),st.db.physical_has(&b));
 let mut q=WriteBatch::default();st.write(BatchDbWriter::new(&mut q),c.clone(),Data(9)).unwrap();
 println!("queued-write {} {} {}",st.has(c.clone()).unwrap(),st.db.physical_has(&c),q.ops.len());st.db.apply(q);
 let disabled=new_store(0);disabled.read(a.clone()).unwrap();disabled.read(a).unwrap();println!("disabled {} {}",disabled.db.scans.get(),disabled.cache.inner.read().map.len());
 let unknown=new_store(8);assert!(unknown.read(k(4)).is_err());println!("unknown {} {}",unknown.db.scans.get(),unknown.cache.inner.read().map.len());
}
