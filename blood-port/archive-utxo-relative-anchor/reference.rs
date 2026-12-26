#![feature(let_chains)]
#![allow(dead_code,unused_variables)]
use std::{collections::HashMap,cell::RefCell,sync::{Arc,atomic::{AtomicU64,Ordering}},ops::Deref};
type Hash=u64;type TransactionOutpoint=[u8;36];
#[derive(Clone,Debug,Eq,PartialEq)]struct UtxoEntry{block_daa_score:u64,raw:Vec<u8>}
type UtxoCollection=HashMap<TransactionOutpoint,UtxoEntry>;
#[derive(Debug)]enum UtxoAlgebraError{DuplicateRemovePoint(TransactionOutpoint),DuplicateAddPoint(TransactionOutpoint)}
type UtxoResult<T>=Result<T,UtxoAlgebraError>;
include!("diff_selected.rs");
#[derive(Clone,Copy,Debug,Eq,PartialEq)]enum BlockStatus{StatusUTXOPendingVerification,StatusUTXOValid,StatusDisqualifiedFromChain}
use BlockStatus::*;
#[derive(Clone,Debug)]enum StoreError{KeyNotFound(Hash)}impl std::fmt::Display for StoreError{fn fmt(&self,f:&mut std::fmt::Formatter<'_>)->std::fmt::Result{write!(f,"unavailable archive diff")}}
struct Status{m:RefCell<HashMap<Hash,BlockStatus>>}impl Status{fn read(&self)->&Self{self}fn upgradable_read(&self)->&Self{self}fn write(&self)->&Self{self}fn get(&self,h:Hash)->Result<BlockStatus,StoreError>{self.m.borrow().get(&h).copied().ok_or(StoreError::KeyNotFound(h))}fn set(&self,_:Hash,_:BlockStatus)->Result<(),StoreError>{panic!("status write blocked")}}
struct RwLockUpgradableReadGuard;impl RwLockUpgradableReadGuard{fn upgrade(s:&Status)->&Status{s}}
struct Reach<'a>(&'a [u64]);impl Reach<'_>{fn walk(&self,mut h:Hash)->Vec<Hash>{let mut out=vec![];while h!=65535{out.push(h);h=self.0[h as usize]}out}
 fn default_backward_chain_iterator(&self,h:Hash)->std::vec::IntoIter<Hash>{self.walk(h).into_iter()}
 fn is_chain_ancestor_of(&self,a:Hash,b:Hash)->bool{self.walk(b).contains(&a)}
 fn forward_chain_iterator(&self,a:Hash,b:Hash,inclusive:bool)->std::vec::IntoIter<Hash>{let mut v:Vec<_>=self.walk(b).into_iter().take_while(|x|*x!=a).collect();v.push(a);v.reverse();if !inclusive{v.pop();}v.into_iter()}}
trait TupleWindows:Iterator<Item=Hash>+Sized{fn tuple_windows(self)->std::vec::IntoIter<(Hash,Hash)>{let v:Vec<_>=self.collect();v.windows(2).map(|x|(x[0],x[1])).collect::<Vec<_>>().into_iter()}}impl<I:Iterator<Item=Hash>> TupleWindows for I{}
macro_rules! debug{($($x:tt)*)=>{}}macro_rules! info{($($x:tt)*)=>{}}
struct DiffStore{rows:HashMap<Hash,UtxoDiff>,calls:RefCell<Vec<Hash>>}impl DiffStore{fn get(&self,h:Hash)->Result<Arc<UtxoDiff>,StoreError>{self.calls.borrow_mut().push(h);self.rows.get(&h).map(|v|Arc::new(v.clone())).ok_or(StoreError::KeyNotFound(h))}}
struct UtxoSet;struct View;impl UtxoSet{fn compose(&self,_:&UtxoDiff)->View{View}}struct VirtualStores{utxo_set:UtxoSet}
struct Header{daa_score:u64,blue_score:u64}struct HeaderStore;impl HeaderStore{fn get_header(&self,h:Hash)->Result<Header,StoreError>{Ok(Header{daa_score:0,blue_score:0})}}
struct GhostdagData;struct GhostdagStore;impl GhostdagStore{fn get_data(&self,h:Hash)->Result<Arc<GhostdagData>,StoreError>{Ok(Arc::new(GhostdagData))}}
// A present real root-bound predecessor is represented by row index. This
// adapter NEVER fabricates the validation result of a missing edge.
struct AnchorStore<'a>(&'a HashMap<Hash,UtxoCollection>);impl AnchorStore<'_>{fn get(&self,h:Hash)->Result<Hash,StoreError>{if self.0.contains_key(&h){Ok(h)}else{Err(StoreError::KeyNotFound(h))}}}
struct SmtBuild;impl SmtBuild{fn lane_update_count(&self)->usize{0}}
struct UtxoProcessingContext{mergeset_diff:UtxoDiff,multiset_hash:Hash,mergeset_acceptance_data:(),pruning_sample_from_pov:Option<Hash>}
impl UtxoProcessingContext{fn new(_:Arc<GhostdagData>,h:Hash)->Self{Self{mergeset_diff:UtxoDiff::default(),multiset_hash:h,mergeset_acceptance_data:(),pruning_sample_from_pov:None}}}
#[derive(Default)]struct Counters{chain_block_counts:AtomicU64,lane_update_counts:AtomicU64,chain_disqualified_counts:AtomicU64}
struct Reference<'a>{reachability_service:Reach<'a>,statuses_store:Status,utxo_diffs_store:DiffStore,headers_store:HeaderStore,ghostdag_store:GhostdagStore,utxo_multisets_store:AnchorStore<'a>,counters:Counters,recalc:RefCell<Vec<Hash>>}
impl Reference<'_>{fn calculate_utxo_state(&self,c:&mut UtxoProcessingContext,_:&View,_:u64){self.recalc.borrow_mut().push(c.multiset_hash);panic!("missing forward requires verified calculation")}
 fn verify_expected_utxo_state(&self,_:&mut UtxoProcessingContext,_:&View,_:&Header)->Result<Option<SmtBuild>,&'static str>{panic!("verification callback not supplied")}
 fn commit_utxo_state(&self,_:Hash,_:UtxoDiff,_:Hash,_:(),_:Hash,_:Option<SmtBuild>,_:u64){panic!("state commit forbidden")}}
include!("relative_selected.rs");
fn n(it:&mut std::str::SplitWhitespace<'_>)->u64{it.next().unwrap().parse().unwrap()}
fn le(w:&mut Vec<u8>,x:u64){w.extend(x.to_le_bytes())}
fn unhex(x:&str)->Vec<u8>{assert_eq!(x.len()%2,0);(0..x.len()/2).map(|j|u8::from_str_radix(&x[2*j..2*j+2],16).unwrap()).collect()}
fn map(it:&mut std::str::SplitWhitespace<'_>)->UtxoCollection{let mut m=HashMap::new();for _ in 0..n(it){let raw=unhex(it.next().unwrap());let key:TransactionOutpoint=raw[..36].try_into().unwrap();let d=u64::from_le_bytes(raw[36..44].try_into().unwrap());assert!(m.insert(key,UtxoEntry{raw,block_daa_score:d}).is_none())}m}
fn diff(a:&UtxoCollection,b:&UtxoCollection)->UtxoDiff{UtxoDiff{add:b.iter().filter(|(k,v)|a.get(*k)!=Some(*v)).map(|(k,v)|(*k,v.clone())).collect(),remove:a.iter().filter(|(k,v)|b.get(*k)!=Some(*v)).map(|(k,v)|(*k,v.clone())).collect()}}
fn bytes(a:&UtxoCollection,w:&mut Vec<u8>){let mut v:Vec<_>=a.values().map(|e|&e.raw).collect();v.sort_by(|x,y|x[..36].cmp(&y[..36]));le(w,v.len()as u64);for r in v{le(w,r.len()as u64);w.extend(r)}}
fn main(){let args:Vec<_>=std::env::args().collect();let raw=std::fs::read_to_string(&args[1]).unwrap();let mut it=raw.split_whitespace();assert_eq!(it.next(),Some("KBRAREF1"));let sp:Vec<_>=(0..n(&mut it)).map(|_|n(&mut it)).collect();let mut states=HashMap::new();for _ in 0..n(&mut it){let row=n(&mut it);assert!(states.insert(row,map(&mut it)).is_none())};let mut edges=HashMap::new();for(&j,b)in &states{if let Some(a)=states.get(&sp[j as usize]){edges.insert(j,diff(a,b));}}
 let mut out=b"KBRAOUT1".to_vec();let cases=n(&mut it);le(&mut out,cases);std::panic::set_hook(Box::new(|_|{}));for i in 0..cases{let from=n(&mut it);let to=n(&mut it);let drop:Vec<_>=(0..n(&mut it)).map(|_|n(&mut it)).collect();let kept=edges.iter().filter(|(j,_)|!drop.contains(j)).map(|(j,d)|(*j,d.clone())).collect();let statuses=(0..sp.len()as u64).map(|j|(j,StatusUTXOPendingVerification)).collect();let v=Reference{reachability_service:Reach(&sp),statuses_store:Status{m:RefCell::new(statuses)},utxo_diffs_store:DiffStore{rows:kept,calls:RefCell::new(vec![])},headers_store:HeaderStore,ghostdag_store:GhostdagStore,utxo_multisets_store:AnchorStore(&states),counters:Counters::default(),recalc:RefCell::new(vec![])};
 let mut a=UtxoDiff::default();let db=VirtualStores{utxo_set:UtxoSet};let h=std::panic::catch_unwind(std::panic::AssertUnwindSafe(||v.calculate_utxo_state_relatively(&db,&mut a,from,to)));let calls=v.utxo_diffs_store.calls.borrow();let recalc=v.recalc.borrow();let blocked=if h.is_ok(){0}else if recalc.is_empty(){1}else{2};let endpoint=h.unwrap_or(65535);for z in [i,from,to,blocked,endpoint,calls.len()as u64]{le(&mut out,z)};for j in calls.iter(){le(&mut out,*j)};le(&mut out,recalc.len()as u64);for j in recalc.iter(){le(&mut out,*j)}
 if blocked==0{assert_eq!(endpoint,to);let expected=diff(&states[&from],&states[&to]);assert_eq!(a.add,expected.add);assert_eq!(a.remove,expected.remove);let mut actual=states[&from].clone();for(k,r)in &a.remove{assert_eq!(actual.remove(k),Some(r.clone()))}for(k,r)in&a.add{assert!(actual.insert(*k,r.clone()).is_none())}assert_eq!(actual,states[&to]);let mut b=vec![];bytes(&a.add,&mut b);bytes(&a.remove,&mut b);le(&mut out,b.len()as u64);out.extend(b)}else{assert!(drop.contains(calls.last().unwrap()));le(&mut out,0)}assert_eq!(v.counters.chain_block_counts.load(Ordering::Relaxed),0);
 }assert!(it.next().is_none());std::fs::write(&args[2],out).unwrap();println!("actual root-bound record diffs through exact original relative function: {cases} controls; no body validation/status commit")}
