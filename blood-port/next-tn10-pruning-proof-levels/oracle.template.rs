// Actual pinned level-work, PoW bit-length level, and strict score-depth
// source functions compiled over narrow integer and immutable store doubles.
// Actual fixture levels are 19..21, work floors fit comfortably in u128.
use std::{cmp::max,fmt,io::{self,BufRead},ops::Shl};
type BlockLevel=u8;
const MAX_WORK_LEVEL:BlockLevel=128;
#[derive(Clone,Copy)] struct BlueWorkType(u128);
impl BlueWorkType{fn from_u64(x:u64)->Self{Self(x as u128)}}
impl From<u64> for BlueWorkType{fn from(x:u64)->Self{Self::from_u64(x)}}
impl Shl<u32> for BlueWorkType{type Output=Self;fn shl(self,x:u32)->Self{Self(self.0<<x)}}
struct Uint256([u8;32]);
impl Uint256{fn bits(&self)->usize{self.0.iter().enumerate().rev().find(|(_,b)|**b!=0).map(|(i,b)|i*8+(8-b.leading_zeros() as usize)).unwrap_or(0)}}
/*WORK*/
/*LEVEL*/
type Hash=usize;
trait Origin{fn is_origin(&self)->bool;}
impl Origin for Hash{fn is_origin(&self)->bool{*self==65535}}
#[derive(Debug)] enum ProofInternalError{BlockAtDepth(String)}
#[derive(Clone,Copy)] struct Compact {blue_score:u64,selected_parent:Hash}
trait GhostdagStoreReader{fn get_compact_data(&self,h:Hash)->Result<Compact,&'static str>;}
struct Store(Vec<Compact>);
impl GhostdagStoreReader for Store{fn get_compact_data(&self,h:Hash)->Result<Compact,&'static str>{self.0.get(h).copied().ok_or("missing")}}
trait GhostdagReaderExt:GhostdagStoreReader {
/*DEPTH*/
}
impl<T:GhostdagStoreReader> GhostdagReaderExt for T{}
fn main(){
 for line in io::stdin().lock().lines(){
 let line=line.unwrap();let w:Vec<&str>=line.split_whitespace().collect();
 match w[0]{
 "W"=>println!("{}",level_work(w[1].parse().unwrap(),250).0),
 "P"=>{let h=w[1];let bytes=(0..64).step_by(2).map(|i|u8::from_str_radix(&h[i..i+2],16).unwrap()).collect::<Vec<_>>();println!("{}",calc_level_from_pow(Uint256(bytes.try_into().unwrap()),250));},
 "D"=>{let depth=w[1].parse().unwrap();let rows=w[2..].chunks_exact(2).map(|x|Compact{blue_score:x[0].parse().unwrap(),selected_parent:x[1].parse().unwrap()}).collect::<Vec<_>>();
 let high=rows.len()-1;println!("{}",Store(rows).block_at_depth(high,depth).unwrap());},
 _=>unreachable!()
 }
 }
}
