#![feature(let_chains)]
#![allow(private_interfaces,dead_code)]
// Std-only synthetic in-memory backend + codec tags. The original
// singleton methods execute unchanged from the pinned extracted source.
use std::{collections::BTreeMap,fmt,marker::PhantomData,sync::{Arc,Mutex},io::{self,BufRead}};
struct RwLock<T>(std::sync::RwLock<T>);
impl<T> RwLock<T>{
 fn new(x:T)->Self{Self(std::sync::RwLock::new(x))}
 fn read(&self)->std::sync::RwLockReadGuard<'_,T>{self.0.read().unwrap()}
 fn write(&self)->std::sync::RwLockWriteGuard<'_,T>{self.0.write().unwrap()}
}
trait Array{type Item;} impl Array for [u8;36]{type Item=u8;} type SmallVec<T>=Vec<<T as Array>::Item>;
include!("dbkey.rs");
include!("registry.rs");
include!("version.rs");
impl fmt::Display for DbKey{fn fmt(&self,f:&mut fmt::Formatter<'_>)->fmt::Result{write!(f,"{}",hx(self.as_ref()))}}
impl fmt::Debug for DbKey{fn fmt(&self,f:&mut fmt::Formatter<'_>)->fmt::Result{fmt::Display::fmt(self,f)}}
#[derive(Debug)] enum StoreError{KeyNotFound(DbKey),Decode,Io}
mod rocksdb{pub type Error=super::StoreError;}
#[derive(Clone)] struct Data(u8);struct Legacy(u8);
trait Serialize{fn encode(&self)->Vec<u8>;}
trait DeserializeOwned:Sized{fn decode(b:&[u8])->Result<Self,StoreError>;}
impl Serialize for Data{fn encode(&self)->Vec<u8>{vec![0xbb,self.0]}}
impl DeserializeOwned for Data{fn decode(b:&[u8])->Result<Self,StoreError>{if b.len()==2&&b[0]==0xbb{Ok(Self(b[1]))}else{Err(StoreError::Decode)}}}
impl DeserializeOwned for Legacy{fn decode(b:&[u8])->Result<Self,StoreError>{if b.len()==2&&b[0]==0xaa{Ok(Self(b[1]))}else{Err(StoreError::Decode)}}}
impl Into<Data> for Legacy{fn into(self)->Data{Data(self.0.wrapping_add(10))}}
mod bincode{
 pub fn serialize<T:super::Serialize>(x:&T)->Result<Vec<u8>,super::StoreError>{Ok(x.encode())}
 pub fn deserialize<T:super::DeserializeOwned>(b:&[u8])->Result<T,super::StoreError>{T::decode(b)}
}
struct Inner{rows:BTreeMap<Vec<u8>,Vec<u8>>,reads:Vec<Vec<u8>>,ops:Vec<String>,writes:u64,fail:u64}
struct DB(Mutex<Inner>);
impl DB{
 fn get_pinned<K:AsRef<[u8]>>(&self,k:K)->Result<Option<Vec<u8>>,StoreError>{let mut d=self.0.lock().unwrap();d.reads.push(k.as_ref().to_vec());Ok(d.rows.get(k.as_ref()).cloned())}
 fn put<K:AsRef<[u8]>,V:AsRef<[u8]>>(&self,k:K,v:V)->Result<(),StoreError>{
  let mut d=self.0.lock().unwrap();d.ops.push(format!("p:{}:{}",hx(k.as_ref()),hx(v.as_ref())));d.writes+=1;
  if d.writes==d.fail{return Err(StoreError::Io)}d.rows.insert(k.as_ref().to_vec(),v.as_ref().to_vec());Ok(())
 }
 fn delete<K:AsRef<[u8]>>(&self,k:K)->Result<(),StoreError>{let mut d=self.0.lock().unwrap();d.ops.push(format!("d:{}",hx(k.as_ref())));d.writes+=1;if d.writes==d.fail{return Err(StoreError::Io)}d.rows.remove(k.as_ref());Ok(())}
}
include!("writer_trait.rs");
struct Writer(Arc<DB>);
impl DbWriter for Writer{
 fn put<K:AsRef<[u8]>,V:AsRef<[u8]>>(&mut self,k:K,v:V)->Result<(),StoreError>{self.0.put(k,v)}
 fn delete<K:AsRef<[u8]>>(&mut self,k:K)->Result<(),StoreError>{self.0.delete(k)}
 fn delete_range<K:AsRef<[u8]>>(&mut self,_:K,_:K)->Result<(),StoreError>{unreachable!()}
}
include!("item.rs");
fn unhex(s:&str)->Vec<u8>{if s=="-"{return vec![]};(0..s.len()).step_by(2).map(|i|u8::from_str_radix(&s[i..i+2],16).unwrap()).collect()}
fn hx(b:&[u8])->String{if b.is_empty(){return "-".into()}b.iter().map(|v|format!("{v:02x}")).collect()}
fn join(v:Vec<String>)->String{if v.is_empty(){"-".into()}else{v.join(",")}}
fn main(){
 assert_eq!(DatabaseStorePrefixes::VirtualState as u8,28);assert_eq!(POST_TOCCATA_VIRTUAL_STATE_VERSION,1);
 for l in io::stdin().lock().lines(){
  let l=l.unwrap();let v:Vec<_>=l.split_whitespace().collect();let mut rows=BTreeMap::new();
  for x in &v[8..]{let (k,b)=x.split_once(':').unwrap();assert!(rows.insert(unhex(k),unhex(b)).is_none())}
  let db=Arc::new(DB(Mutex::new(Inner{rows,reads:vec![],ops:vec![],writes:0,fail:v[5].parse().unwrap()})));
  let prefix=unhex(v[1]);
  let mut a:CachedDbItem<Data,Legacy>=if v[2]=="-"{CachedDbItem::new(db.clone(),prefix)}else{CachedDbItem::new_with_version_suffix(db.clone(),prefix,v[2].parse().unwrap(),if v[3]=="-"{None}else{Some(v[3].parse().unwrap())})};
  if v[4]!="-"{*a.cached_item.write()=Some(Data(v[4].parse().unwrap()))}
  let w=Writer(db.clone());let result=match v[6]{"read"=>a.read().map(Some),"write"=>a.write(w,&Data(v[7].parse().unwrap())).map(|_|None),"remove"=>a.remove(w).map(|_|None),"update"=>a.update(w,|x|Data(x.0.wrapping_add(v[7].parse::<u8>().unwrap()))).map(Some),_=>unreachable!()};
  let outcome=match result{Ok(Some(d))=>format!("ok:{}",hx(&d.encode())),Ok(None)=>"ok:-".into(),Err(StoreError::KeyNotFound(_))=>"missing".into(),Err(StoreError::Decode)=>"decode".into(),Err(StoreError::Io)=>"io".into()};
  let c=a.cached_item.read().as_ref().map_or("-".into(),|d|hx(&d.encode()));let d=db.0.lock().unwrap();
  println!("{} {} {} {} {} {} {}",hx(&a.live_key),a.legacy_key.as_ref().map_or("-".into(),|x|hx(x)),outcome,c,join(d.reads.iter().map(|x|hx(x)).collect()),join(d.ops.clone()),join(d.rows.iter().map(|(k,v)|format!("{}:{}",hx(k),hx(v))).collect()));
 }
}
