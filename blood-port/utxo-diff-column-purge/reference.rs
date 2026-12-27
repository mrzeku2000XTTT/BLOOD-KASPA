// Optional compile of unchanged pinned original method bodies with
// recording writer and mathematical PrefixRange adapters only.
use std::{marker::PhantomData,cell::Cell};
trait Array{type Item;}
impl Array for [u8;36]{type Item=u8;}
type SmallVec<T>=Vec<<T as Array>::Item>;
include!("dbkey.rs");
#[derive(Debug)] struct StoreError;
mod rocksdb{
 pub type Error=super::StoreError;
 pub struct PrefixRange<'a>(pub &'a [u8]);
 impl PrefixRange<'_>{pub fn into_bounds(self)->(Option<Vec<u8>>,Option<Vec<u8>>){
  let lower=self.0.to_vec();
  let mut upper=lower.clone();
  for i in (0..upper.len()).rev(){if upper[i]!=255{upper[i]+=1;upper.truncate(i+1);return (Some(lower),Some(upper))}}
  (Some(lower),None)
 }}
}
#[derive(Default)] struct WriteBatch{range:Option<(Vec<u8>,Vec<u8>)>}
impl WriteBatch{fn put<K,V>(&mut self,_:K,_:V){} fn delete<K>(&mut self,_:K){} fn delete_range<K:AsRef<[u8]>>(&mut self,a:K,b:K){self.range=Some((a.as_ref().to_vec(),b.as_ref().to_vec()))}}
include!("writer.rs");
struct Cache(Cell<u32>);
impl Cache {fn remove_all(&self){self.0.set(self.0.get()+1)}}
struct CachedDbAccess<TKey>{prefix:Vec<u8>,cache:Cache,ty:PhantomData<TKey>}
include!("delete.rs");
fn main(){
 let a:CachedDbAccess<Vec<u8>>=CachedDbAccess{prefix:vec![25],cache:Cache(Cell::new(0)),ty:PhantomData};
 let mut b=WriteBatch::default();a.delete_all(BatchDbWriter::new(&mut b)).unwrap();
 let (lo,hi)=b.range.unwrap();assert_eq!(lo,vec![25]);assert_eq!(hi,vec![26]);assert_eq!(a.cache.0.get(),1);
 println!("{:02x} {:02x} {}",lo[0],hi[0],a.cache.0.get())
}
