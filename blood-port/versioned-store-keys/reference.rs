// Test adapters only. Original DbKey, registry enum and selected
// CachedDbAccess methods are included verbatim by generate.py. No DB.
use std::{collections::BTreeMap,fmt,marker::PhantomData,io::{self,BufRead}};
trait Array { type Item; }
impl Array for [u8;36] { type Item=u8; }
type SmallVec<T>=Vec<<T as Array>::Item>;
include!("dbkey.rs");
include!("registry.rs");
include!("version.rs");
impl fmt::Display for DbKey { fn fmt(&self,f:&mut fmt::Formatter<'_>)->fmt::Result { write!(f,"{}",hx(self.as_ref())) } }
impl fmt::Debug for DbKey { fn fmt(&self,f:&mut fmt::Formatter<'_>)->fmt::Result { fmt::Display::fmt(self,f) } }
#[derive(Debug)] enum StoreError { KeyNotFound(DbKey), DataInconsistency(String), BadStubValue }
mod rocksdb {
 pub struct PrefixRange<'a>(pub &'a [u8]);
 pub type Error=super::StoreError;
}
enum Direction { Forward }
enum IteratorMode<'a>{ From(&'a [u8],Direction) }
#[derive(Default)] struct ReadOptions{ prefix:Vec<u8> }
impl ReadOptions{ fn set_iterate_range(&mut self,x:rocksdb::PrefixRange<'_>){ self.prefix=x.0.to_vec(); } }
#[derive(Clone)] struct Key(Vec<u8>);
impl AsRef<[u8]> for Key { fn as_ref(&self)->&[u8]{ &self.0 } }
impl fmt::Display for Key { fn fmt(&self,f:&mut fmt::Formatter<'_>)->fmt::Result {write!(f,"{}",hx(&self.0))} }
// Ordered, bounded, immutable in-memory substitute for the iterator
// contract, not the implementation of RocksDB.
struct Mini(BTreeMap<Vec<u8>,Vec<u8>>);
impl Mini {
 fn iterator_opt(&self,mode:IteratorMode<'_>,opts:ReadOptions)->impl Iterator<Item=Result<(Vec<u8>,Vec<u8>),StoreError>>+'_ {
  let IteratorMode::From(start,_)=mode;
  let start=start.to_vec();
  self.0.iter().filter(move |(k,_)|k.as_slice()>=start.as_slice()&&k.starts_with(&opts.prefix)).map(|(k,v)|Ok((k.clone(),v.clone())))
 }
 fn get_pinned<K:AsRef<[u8]>>(&self,key:K)->Result<Option<Vec<u8>>,StoreError>{Ok(self.0.get(key.as_ref()).cloned())}
}
// Decoder dispatch markers ONLY. No use of actual bincode, no claim of
// value codec parity; test shows which of old/current type is selected.
trait DeserializeOwned:Sized {fn decode(b:&[u8])->Result<Self,StoreError>;}
#[derive(Clone)] struct Data(u8);
struct Legacy;
impl DeserializeOwned for Legacy {fn decode(b:&[u8])->Result<Self,StoreError>{if b==[0xaa]{Ok(Self)}else{Err(StoreError::BadStubValue)}}}
impl Into<Data> for Legacy {fn into(self)->Data{Data(1)}}
impl DeserializeOwned for Data {fn decode(b:&[u8])->Result<Self,StoreError>{if b==[0xbb]{Ok(Self(2))}else{Err(StoreError::BadStubValue)}}}
mod bincode{pub fn deserialize<T:super::DeserializeOwned>(b:&[u8])->Result<T,super::StoreError>{T::decode(b)}}
struct EmptyCache<TKey,TData>(PhantomData<(TKey,TData)>);
impl<K,D> EmptyCache<K,D> {fn get(&self,_:&K)->Option<D>{None} fn contains_key(&self,_:&K)->bool{false} fn insert(&self,_:K,_:D){}}
struct CachedDbAccess<TKey,TData,TLegacy>{db:Mini,cache:EmptyCache<TKey,TData>,prefix:Vec<u8>,version_suffix:Option<u8>,_legacy:PhantomData<TLegacy>}
include!("access_methods.rs");
include!("writer_trait.rs");
struct DeleteLog(Vec<Vec<u8>>);
impl DbWriter for DeleteLog {
 fn put<K:AsRef<[u8]>,V:AsRef<[u8]>>(&mut self,_:K,_:V)->Result<(),rocksdb::Error>{unreachable!()}
 fn delete<K:AsRef<[u8]>>(&mut self,k:K)->Result<(),rocksdb::Error>{self.0.push(k.as_ref().to_vec());Ok(())}
 fn delete_range<K:AsRef<[u8]>>(&mut self,_:K,_:K)->Result<(),rocksdb::Error>{unreachable!()}
}
fn unhex(s:&str)->Vec<u8>{if s=="-"{return vec![]};(0..s.len()).step_by(2).map(|i|u8::from_str_radix(&s[i..i+2],16).unwrap()).collect()}
fn hx(b:&[u8])->String{if b.is_empty(){return "-".into()}b.iter().map(|i|format!("{i:02x}")).collect()}
fn main(){
 assert_eq!(DatabaseStorePrefixes::UtxoDiffs as u8,25);
 assert_eq!(POST_TOCCATA_UTXO_DIFFS_VERSION,1);
 for line in io::stdin().lock().lines(){
  let line=line.unwrap();let v:Vec<&str>=line.split_whitespace().collect();
  if v[0]=="B"{
   let mut k=DbKey::new(&unhex(v[1]),unhex(v[2]));let first=k.prefix_len();
   let bucket=unhex(v[3]);let n=bucket.len(); // use actual bucket method with one-byte arrays
   for b in bucket{k.add_bucket([b])}
   k.add_key(unhex(v[4]));let before=k.prefix_len();k.add_suffix(unhex(v[5]));
   let w=DbKey::new_with_suffix(&unhex(v[1]),unhex(v[2]),unhex(v[5]));
   let u=DbKey::new_with_bucket(&unhex(v[1]),[n as u8],unhex(v[2]));
   println!("B {} {} {} {} {} {} {} {}",hx(k.as_ref()),first,before,k.prefix_len(),hx(w.as_ref()),w.prefix_len(),hx(u.as_ref()),u.prefix_len());
  }else{
   let prefix=unhex(v[1]);let key=Key(unhex(v[2]));let suffix=if v[3]=="-"{None}else{Some(v[3].parse::<u8>().unwrap())};
   let mut rows=BTreeMap::new();for x in &v[4..]{let (k,b)=x.split_once(':').unwrap();assert!(rows.insert(unhex(k),unhex(b)).is_none())}
   let a:CachedDbAccess<Key,Data,Legacy>=CachedDbAccess{db:Mini(rows),cache:EmptyCache(PhantomData),prefix,version_suffix:suffix,_legacy:PhantomData};
   let has=a.has(key.clone()).unwrap();let outcome=match a.read(key.clone()){Ok(Data(1))=>"legacy",Ok(Data(2))=>"current",Ok(_)=>unreachable!(),Err(StoreError::KeyNotFound(_))=>"missing",Err(StoreError::DataInconsistency(s))=>if s.starts_with("unexpected version byte"){"version"}else{"length"},Err(StoreError::BadStubValue)=>"decode"};
   let w=a.build_write_key(key.clone());let mut d=DeleteLog(vec![]);a.delete_both_layouts(&mut d,key).unwrap();
   println!("V {} {} {} {} {}",if has{1}else{0},outcome,hx(w.as_ref()),w.prefix_len(),d.0.iter().map(|x|hx(x)).collect::<Vec<_>>().join(","));
  }
 }
}
