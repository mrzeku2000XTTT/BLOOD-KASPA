// Only dependency adapter. generate.py writes original pinned estimator + the
// exact extracted frontier method to an isolated scratch directory.
#![allow(dead_code)]
extern crate self as itertools;
use std::fmt::{self,Display};
pub trait Itertools:Iterator+Sized {
    fn format(self,sep:&str)->Formatted<Self>{Formatted(self.collect(),sep.to_owned())}
    fn tuple_windows(self)->std::vec::IntoIter<(Self::Item,Self::Item)> where Self::Item:Clone {
        let v:Vec<_>=self.collect();
        v.windows(2).map(|p|(p[0].clone(),p[1].clone())).collect::<Vec<_>>().into_iter()
    }
}
impl<I:Iterator> Itertools for I {}
pub struct Formatted<I:Iterator>(Vec<I::Item>,String);
impl<I:Iterator> Display for Formatted<I> where I::Item:Display {
 fn fmt(&self,f:&mut fmt::Formatter<'_>)->fmt::Result {
  for (i,x) in self.0.iter().enumerate(){if i>0{write!(f,"{}",self.1)?;}write!(f,"{x}")?;}Ok(())
 }
}
mod mempool {pub mod model {pub mod frontier {pub mod selectors {pub const ALPHA:i32=3;}}}}
mod feerate;
use feerate::*;
#[derive(Clone,Copy)]
struct Key{fee:u64,mass:u64,id:[u8;32]}
impl Key{fn weight(&self)->f64{(self.fee as f64/self.mass as f64).powi(3)}}
struct SearchTree(Vec<Key>);
impl SearchTree {
 fn total_weight(&self)->f64{if self.0.is_empty(){0.0}else{self.0.iter().map(Key::weight).sum()}}
 fn descending_iter(&self)->impl Iterator<Item=&Key>{self.0.iter().rev()}
 fn prefix_weight(&self,k:&Key)->f64{let mut sum=0.0; for item in &self.0{sum+=item.weight();if k.id==item.id{return sum}}panic!("missing key")}
}
struct Frontier{
 search_tree:SearchTree,average_transaction_mass:f64,target_time_per_block_seconds:f64,
}
include!("frontier_method.rs");
fn hex(b:&str)->[u8;32]{std::array::from_fn(|i|u8::from_str_radix(&b[i*2..i*2+2],16).unwrap())}
fn bits(x:f64)->String{format!("{}",x.to_bits())}
fn dump(tag:&str,e:&FeerateEstimator,min:f64,other:&[String]){
 let mut out=vec![tag.to_owned()];out.extend(other.iter().cloned());
 out.extend(e.calc_estimations(min).ordered_buckets().iter().flat_map(|b|[bits(b.feerate),bits(b.estimated_seconds)]));
 println!("{}",out.join(" "));
}
fn main(){
 use std::io::{self,BufRead};
 for line in io::stdin().lock().lines(){
  let l=line.unwrap();let mut t=l.split_whitespace();let name=t.next().unwrap();let kind=t.next().unwrap();
  if kind=="curve"{
   let a:Vec<f64>=t.map(|x|x.parse().unwrap()).collect();assert_eq!(a.len(),4);
   dump(name,&FeerateEstimator::new(a[0],a[1],a[2]),a[3],&[]);continue
  }
  let bps:u64=t.next().unwrap().parse().unwrap();let cap:u64=t.next().unwrap().parse().unwrap();let min:u64=t.next().unwrap().parse().unwrap();
  let mut keys=vec![];let mut avg=2036.0f64;
  while let Some(op)=t.next(){
   let id=hex(t.next().unwrap());if op=="i" {
    let fee=t.next().unwrap().parse().unwrap();let mass=t.next().unwrap().parse().unwrap();let k=Key{fee,mass,id};
    avg=avg*0.99999+(mass as f64)*(1.0-0.99999);keys.push(k);
   }else{let i=keys.iter().position(|k|k.id==id).unwrap();keys.remove(i);}
  }
  keys.sort_by(|a,b|a.weight().total_cmp(&b.weight()).then(a.fee.cmp(&b.fee)).then(a.id.cmp(&b.id)));
  let f=Frontier{search_tree:SearchTree(keys),average_transaction_mass:avg,target_time_per_block_seconds:1.0/(bps as f64)};
  let total_mass:u64=f.search_tree.0.iter().map(|k|k.mass).sum();
  let total_weight=f.search_tree.total_weight();let e=f.build_feerate_estimator(FeerateEstimatorArgs::new(bps,cap));
  // Estimator's private fields are exposed in the original module by an
  // appended read-only accessor, not editing its arithmetic.
  let (reduced,interval)=feerate::inspect(&e);
  dump(name,&e,min as f64/1000.0,&[f.search_tree.0.len().to_string(),total_mass.to_string(),bits(avg),bits(total_weight),bits(reduced),bits(interval)])
 }
}
