// Exact upstream Merkle and selected parent ordering method bodies; keyed
// branch primitive via independent known-answer table on original hashes.
use std::{collections::HashMap,cmp::Ordering,sync::OnceLock,io::{self,BufRead}};
type Hash=[u8;32];type BlueWorkType=[u8;24];const ZERO_HASH:Hash=[0;32];
static BRANCHES:OnceLock<HashMap<(Hash,Hash),Hash>>=OnceLock::new();
trait Hasher:Default{fn update(&mut self,h:Hash)->&mut Self;fn finalize(self)->Hash;}
#[derive(Default)]struct MerkleBranchHash{v:Vec<Hash>}
impl MerkleBranchHash{fn new()->Self{Self::default()}}
impl Hasher for MerkleBranchHash{
 fn update(&mut self,h:Hash)->&mut Self{self.v.push(h);self}
 fn finalize(self)->Hash{assert_eq!(self.v.len(),2);BRANCHES.get().unwrap()[&(self.v[0],self.v[1])]}
}
/*MERKLE*/
/*SORTABLE*/
struct Store(HashMap<Hash,BlueWorkType>);
impl Store{fn get_blue_work(&self,h:Hash)->Result<BlueWorkType,()>{self.0.get(&h).copied().ok_or(())}}
struct Engine{ghostdag_store:Store}
impl Engine{/*SELECT*/}
fn h(s:&str)->Hash{(0..64).step_by(2).map(|i|u8::from_str_radix(&s[i..i+2],16).unwrap()).collect::<Vec<_>>().try_into().unwrap()}
fn he(b:&[u8])->String{b.iter().map(|x|format!("{x:02x}")).collect()}
fn main(){
 let mut lines=io::stdin().lock().lines();let n=lines.next().unwrap().unwrap().parse::<usize>().unwrap();
 let mut m=HashMap::new();for _ in 0..n{let l=lines.next().unwrap().unwrap();let mut s=l.split_whitespace();m.insert((h(s.next().unwrap()),h(s.next().unwrap())),h(s.next().unwrap()));}
 BRANCHES.set(m).unwrap();
 for l in lines{let w=l.unwrap();let mut s=w.split_whitespace();match s.next().unwrap(){
 "M"=>{let hashes=s.map(h).collect::<Vec<_>>();println!("{}",he(&calc_merkle_root(hashes.into_iter())));}
 "P"=>{let mut store=HashMap::new();let mut ps=vec![];for t in s{let a=h(&t[..64]);let b=(64..112).step_by(2).map(|i|u8::from_str_radix(&t[i..i+2],16).unwrap()).collect::<Vec<_>>().try_into().unwrap();store.insert(a,b);ps.push(a);}
 let e=Engine{ghostdag_store:Store(store)};println!("{}",he(&e.find_selected_parent(ps)));}
 _=>panic!("mode")
 }}
}
