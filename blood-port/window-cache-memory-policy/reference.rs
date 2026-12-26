// Exact original cache policy builder and cache method bodies, std-only
// semantic adapters for random draws, IndexMap and small memory values.
#![allow(dead_code,unused_imports)]
use std::{collections::hash_map::RandomState,hash::BuildHasher,sync::Arc,cell::{RefCell,Ref,RefMut},marker::PhantomData};
thread_local!{
 static DRAWS:RefCell<(Vec<usize>,usize,Vec<usize>)>=const{RefCell::new((vec![],0,vec![]))};
 static EVICT:RefCell<Vec<u64>>=const{RefCell::new(vec![])};
}
mod rand{
 pub trait Rng{fn gen_range(&mut self,r:std::ops::Range<usize>)->usize;}
 pub struct Fixed;pub fn thread_rng()->Fixed{Fixed}
 impl Rng for Fixed{fn gen_range(&mut self,r:std::ops::Range<usize>)->usize{
  assert_eq!(r.start,0);super::DRAWS.with(|d|{let mut d=d.borrow_mut();let q=d.0[d.1];assert!(q<r.end);d.1+=1;d.2.push(r.end);q})
 }}
}
use rand::Rng;
fn tape(v:Vec<usize>){DRAWS.with(|d|*d.borrow_mut()=(v,0,vec![]));EVICT.with(|d|d.borrow_mut().clear())}
fn ranges()->(usize,Vec<usize>){DRAWS.with(|d|{let d=d.borrow();(d.1,d.2.clone())})}
fn evicted()->Vec<u64>{EVICT.with(|d|d.borrow().clone())}
struct RwLock<T>(RefCell<T>);
impl<T> RwLock<T>{fn new(t:T)->Self{Self(RefCell::new(t))}fn read(&self)->Ref<'_,T>{self.0.borrow()}fn write(&self)->RefMut<'_,T>{self.0.borrow_mut()}}
struct IndexMap<K,V,S>{rows:Vec<(K,V)>,_s:PhantomData<S>}
impl<K:Eq+Clone+std::hash::Hash+'static,V,S> IndexMap<K,V,S>{
 fn with_capacity_and_hasher(_:usize,_:S)->Self{Self{rows:vec![],_s:PhantomData}}
 fn len(&self)->usize{self.rows.len()}
 fn get(&self,k:&K)->Option<&V>{self.rows.iter().find(|(q,_)|q==k).map(|(_,v)|v)}
 fn get_mut(&mut self,k:&K)->Option<&mut V>{self.rows.iter_mut().find(|(q,_)|q==k).map(|(_,v)|v)}
 fn contains_key(&self,k:&K)->bool{self.get(k).is_some()}
 fn insert(&mut self,k:K,v:V)->Option<V>{if let Some(old)=self.get_mut(&k){Some(std::mem::replace(old,v))}else{self.rows.push((k,v));None}}
 fn swap_remove_index(&mut self,i:usize)->Option<(K,V)>{if i>=self.rows.len(){return None};let pair=self.rows.swap_remove(i);
  // Our concrete key is u64; log only test eviction (ordinary key remove
  // independently below). No dynamic cast outside this fixture.
  let key=(&pair.0 as &dyn std::any::Any).downcast_ref::<u64>().copied().unwrap();EVICT.with(|e|e.borrow_mut().push(key));Some(pair)
 }
 fn swap_remove(&mut self,k:&K)->Option<V>{let i=self.rows.iter().position(|(q,_)|q==k)?;Some(self.rows.swap_remove(i).1)}
 fn clear(&mut self){self.rows.clear()}
}
include!("estimate.rs");
include!("cache_selected.rs");
mod builder{use super::*;include!("builder_selected.rs");}
use builder::CachePolicyBuilder as PolicyBuilder;
#[derive(Clone,Copy)]struct Datum(usize);
impl MemSizeEstimator for Datum{fn estimate_mem_bytes(&self)->usize{self.0}fn estimate_mem_units(&self)->usize{self.0}}
type Hash=[u8;32];type BlueWorkType=[u64;3];
include!("budget_selected.rs");
fn n(i:&mut std::str::SplitWhitespace<'_>)->u64{i.next().unwrap().parse().unwrap()}
fn nums(i:&mut std::str::SplitWhitespace<'_>)->Vec<usize>{let k=n(i);(0..k).map(|_|n(i)as usize).collect()}
fn mode(p:CachePolicy)->(u64,usize,usize){match p{CachePolicy::Empty=>(0,0,0),CachePolicy::Count(n)=>(0,n,0),CachePolicy::Tracked{max_size,min_items,mem_mode}=>{(match mem_mode{MemMode::Bytes=>1,MemMode::Units=>2,_=>panic!()},max_size,min_items)}}}
fn le(w:&mut Vec<u8>,v:u64){w.extend(v.to_le_bytes())}
fn list(w:&mut Vec<u8>,v:&[u64]){le(w,v.len()as u64);for x in v{le(w,*x)}}
fn policy(w:&mut Vec<u8>,p:CachePolicy){let(m,n,l)=mode(p);le(w,m);le(w,n as u64);le(w,l as u64)}
fn receipt(w:&mut Vec<u8>){let(c,r)=ranges();le(w,c as u64);list(w,&r.into_iter().map(|x|x as u64).collect::<Vec<_>>())}
fn main(){
 let a:Vec<_>=std::env::args().collect();let t=std::fs::read_to_string(&a[1]).unwrap();let mut i=t.split_whitespace();assert_eq!(i.next(),Some("KBMCREF1"));let mut out=b"KBMCOUT1".to_vec();let count=n(&mut i);le(&mut out,count);
 for _ in 0..count{
  let m=n(&mut i);let budget=n(&mut i);let max=n(&mut i);let min=n(&mut i);let unit=n(&mut i);let level=n(&mut i);let draws=nums(&mut i);tape(draws);
  let mut b=PolicyBuilder::new().min_items(min as usize);
  if budget!=u64::MAX{b=b.bytes_budget(budget as usize)}if max!=u64::MAX{b=b.max_items(max as usize)}if unit!=0{b=b.unit_bytes(unit as usize)}
  b=match m{0=>b.untracked(),1=>b.tracked_bytes(),2=>b.tracked_units(),_=>panic!()};let p=b.downscale(level as u8).build();policy(&mut out,p);receipt(&mut out);
 }
 let count=n(&mut i);le(&mut out,count);
 for _ in 0..count{
  let scale:f64=i.next().unwrap().parse().unwrap();let preferred=n(&mut i)as usize;let dc=n(&mut i)as usize;let pc=n(&mut i)as usize;tape(nums(&mut i));
  let(b,u,x,y,dp,pp)=window_budget_reference(scale,preferred,dc,pc);for q in [b,u,x,y]{le(&mut out,q as u64)}policy(&mut out,dp);policy(&mut out,pp);receipt(&mut out);
 }
 let count=n(&mut i);le(&mut out,count);
 for _ in 0..count{
  let m=n(&mut i);let max=n(&mut i)as usize;let min=n(&mut i)as usize;let p=match m{0=>CachePolicy::Count(max),1=>CachePolicy::Tracked{max_size:max,min_items:min,mem_mode:MemMode::Bytes},2=>CachePolicy::Tracked{max_size:max,min_items:min,mem_mode:MemMode::Units},_=>panic!()};
  let cache:Cache<u64,Datum>=Cache::new(p);let k=n(&mut i);le(&mut out,k);
  for _ in 0..k{
   let op=n(&mut i);let key=n(&mut i);let weight=n(&mut i)as usize;tape(nums(&mut i));let mut removed=u64::MAX;
   match op{0=>cache.insert(key,Datum(weight)),1=>cache.update_if_entry_exists(key,|d|d.0=weight),2=>{if cache.remove(&key).is_some(){removed=key}},3=>cache.remove_all(),_=>panic!()}
   let c=cache.inner.read();list(&mut out,&c.map.rows.iter().map(|(k,_)|*k).collect::<Vec<_>>());list(&mut out,&c.map.rows.iter().map(|(_,v)|v.0 as u64).collect::<Vec<_>>());le(&mut out,c.tracked_size as u64);list(&mut out,&evicted());le(&mut out,removed);receipt(&mut out);
  }
 }
 assert!(i.next().is_none());std::fs::write(&a[2],out).unwrap()
}
