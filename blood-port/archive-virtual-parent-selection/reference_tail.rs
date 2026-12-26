// Original sink/pick methods compiled with complete known original geometry
// and real root-bound archive state payloads. No actual body-tip store or
// runtime status is observed; relative callback refuses missing data.
mod binary_heap{include!("binary_heap.rs");}
mod virtual_reference{
 use super::*;use crate::binary_heap::BinaryHeapExtensions;use crate::processes::ghostdag::ordering::SortableBlock;use std::{cmp::min,collections::BinaryHeap,cell::RefCell};use crate::rand::{Rng,seq::SliceRandom};
 macro_rules! debug{($($x:tt)*)=>{}}macro_rules! warn{($($x:tt)*)=>{}}
 struct LabLock;impl LabLock{fn blocking_read(&self)->std::sync::MutexGuard<'static,()>{static LOCK:std::sync::Mutex<()>=std::sync::Mutex::new(());LOCK.lock().unwrap()}}
 type Records=HashMap<[u8;36],Vec<u8>>;
 pub struct UtxoDiff{pub current:Hash,pub state:Records,pub reverse:Vec<Hash>,pub forward:Vec<Hash>}
 pub struct VirtualStores;
 pub struct VirtualReference<'a>{
  ghostdag_manager:GD,depth_manager:Depth,reachability_service:MTReachabilityService<Store>,relations_service:Store,ghostdag_store:Store,depth_store:Store,
  max_block_parents:u8,mergeset_size_limit:u64,pruning_lock:LabLock,states:&'a HashMap<Hash,Records>,omitted:HashSet<Hash>,
  pub attempts:RefCell<Vec<Hash>>,pub missing:RefCell<Option<(Hash,Hash,u64)>>,
 }
 include!("virtual_methods.rs");
 include!("sink_selected.rs");
 impl<'a> VirtualReference<'a>{
  pub fn new(s:&Store,genesis:Hash,parents:u8,budget:u64,states:&'a HashMap<Hash,Records>,omitted:HashSet<Hash>)->Self{
   let arc=Arc::new(s.clone());let reach=MTReachabilityService::new(s.clone());Self{ghostdag_manager:GD::new(genesis,20,arc.clone(),s.clone(),arc.clone(),reach.clone()),depth_manager:Depth::new(128,200,genesis,arc.clone(),reach.clone(),arc.clone(),arc),reachability_service:reach,relations_service:s.clone(),ghostdag_store:s.clone(),depth_store:s.clone(),max_block_parents:parents,mergeset_size_limit:budget,pruning_lock:LabLock,states,omitted,attempts:RefCell::new(vec![]),missing:RefCell::new(None)}
  }
  pub fn gd(&self,p:&[Hash])->GhostdagData{self.ghostdag_manager.ghostdag(p)}
  pub fn roots(&self,g:&GhostdagData,pp:Hash)->(Hash,Hash){(self.depth_manager.calc_merge_depth_root(g,pp),self.depth_manager.calc_finality_point(g,pp))}
  pub fn vf(&self,g:&GhostdagData,pp:Hash)->Hash{self.virtual_finality_point(g,pp)}
  pub fn cap(&self,sp:Hash,c:VecDeque<Hash>,pp:Hash)->(Vec<Hash>,GhostdagData){self.pick_virtual_parents(sp,c,pp)}
  pub fn search(&self,from:Hash,tips:Vec<Hash>,f:Hash,pp:Hash,d:&mut UtxoDiff)->(Hash,VecDeque<Hash>){self.sink_search_algorithm(&VirtualStores,d,from,tips,f,pp)}
  fn walk(&self,mut x:Hash)->Vec<Hash>{let mut p=Vec::new();while x!=blockhash::ORIGIN{p.push(x);x=self.ghostdag_store.get_selected_parent(x).unwrap()}p}
  // Previous separately compiled original relative method tested exact
  // UtxoDiff algebra on these same original states. Here the callback
  // independently derives/strictly applies each full-record difference on
  // the exact selected path. Absent edge is NOT a disqualified block.
  fn calculate_utxo_state_relatively(&self,_:&VirtualStores,d:&mut UtxoDiff,from:Hash,to:Hash)->Hash{
   self.attempts.borrow_mut().push(to);assert_eq!(d.current,from);assert_eq!(&d.state,&self.states[&from]);let w=self.walk(from);let z=self.walk(to);let common=*w.iter().find(|x|z.contains(x)).unwrap();let reverse:Vec<_>=w.into_iter().take_while(|x|*x!=common).collect();let mut forward:Vec<_>=z.into_iter().take_while(|x|*x!=common).collect();forward.reverse();
   for(backwards,child)in reverse.into_iter().map(|h|(true,h)).chain(forward.into_iter().map(|h|(false,h))){let parent=self.ghostdag_store.get_selected_parent(child).unwrap();if self.omitted.contains(&child)||!self.states.contains_key(&child)||!self.states.contains_key(&parent){*self.missing.borrow_mut()=Some((child,parent,if backwards{1}else{2}));panic!("actual root-bound prerequisite missing")}
    let (a,b)=if backwards{(child,parent)}else{(parent,child)};assert_eq!(d.current,a);let before=&self.states[&a];let after=&self.states[&b];assert_eq!(&d.state,before);for(k,r)in before{if after.get(k)!=Some(r){assert_eq!(d.state.remove(k),Some(r.clone()))}}for(k,r)in after{if before.get(k)!=Some(r){assert!(d.state.insert(*k,r.clone()).is_none())}}assert_eq!(&d.state,after);d.current=b;if backwards{d.reverse.push(child)}else{d.forward.push(child)}
   }assert_eq!(d.current,to);to
  }
 }
 pub fn read_states(it:&mut std::str::SplitWhitespace<'_>,keys:&[Hash])->HashMap<Hash,Records>{let mut states=HashMap::new();for _ in 0..num(it){let j=num(it);let mut m=HashMap::new();for _ in 0..num(it){let x=it.next().unwrap();let v:Vec<u8>=(0..x.len()/2).map(|i|u8::from_str_radix(&x[i*2..i*2+2],16).unwrap()).collect();assert!(m.insert(v[..36].try_into().unwrap(),v).is_none())}assert!(states.insert(keys[j as usize],m).is_none())}states}
}
use virtual_reference::{VirtualReference,UtxoDiff};
fn le(w:&mut Vec<u8>,x:u64){w.extend(x.to_le_bytes())}
fn idx(h:Hash,ids:&HashMap<Hash,u64>)->u64{if h==blockhash::ORIGIN{65535}else{ids[&h]}}
fn rv(w:&mut Vec<u8>,x:&[Hash],ids:&HashMap<Hash,u64>){le(w,x.len()as u64);for h in x{le(w,idx(*h,ids))}}
fn hash_hex(s:&str)->Hash{assert_eq!(s.len(),64);let mut a=[0u8;32];for i in 0..32{a[i]=u8::from_str_radix(&s[2*i..2*i+2],16).unwrap()}Hash(a)}
fn work_hex(s:&str)->BlueWorkType{assert_eq!(s.len(),48);let mut a=[0u8;24];for i in 0..24{a[23-i]=u8::from_str_radix(&s[2*i..2*i+2],16).unwrap()}BlueWorkType([u64::from_le_bytes(a[..8].try_into().unwrap()),u64::from_le_bytes(a[8..16].try_into().unwrap()),u64::from_le_bytes(a[16..].try_into().unwrap())])}
fn num(it:&mut std::str::SplitWhitespace<'_>)->u64{it.next().unwrap().parse().unwrap()}
fn vn(it:&mut std::str::SplitWhitespace<'_>)->Vec<u64>{(0..num(it)).map(|_|num(it)).collect()}
fn get_ids(x:&[u64],keys:&[Hash])->Vec<Hash>{x.iter().map(|q|keys[*q as usize]).collect()}
fn main(){let args:Vec<_>=std::env::args().collect();let text=std::fs::read_to_string(&args[1]).unwrap();let mut it=text.split_whitespace();assert_eq!(it.next(),Some("KBVPS001"));let n=num(&mut it);let mut keys=vec![];let mut raw=vec![];
 for _ in 0..n{let id=hash_hex(it.next().unwrap());keys.push(id);let bits=num(&mut it)as u32;let score=num(&mut it);let work=work_hex(it.next().unwrap());let point=num(&mut it);let ps=vn(&mut it);let blues=vn(&mut it);raw.push((bits,score,work,point,ps,blues));}
 let ids:HashMap<_,_>=keys.iter().copied().enumerate().map(|(j,h)|(h,j as u64)).collect();let states=virtual_reference::read_states(&mut it,&keys);let s=Store::new();let g=keys[0];let arc=Arc::new(s.clone());let reach=MTReachabilityService::new(s.clone());let mgr=GD::new(g,20,arc.clone(),s.clone(),arc.clone(),reach.clone());s.add(blockhash::ORIGIN,vec![],(*mgr.origin_ghostdag_data()).clone(),raw[0].0,blockhash::ORIGIN,blockhash::ORIGIN);let v=VirtualReference::new(&s,g,81,64,&states,HashSet::new());
 for j in 0..n as usize{let(bits,score,work,_,ps,blues)=&raw[j];let parents=get_ids(ps,&keys);let data=if j==0{mgr.genesis_ghostdag_data()}else{v.gd(&parents)};assert_eq!(data.blue_score,*score);assert_eq!(data.blue_work,*work);assert_eq!(&*data.mergeset_blues,&get_ids(blues,&keys));assert!(data.mergeset_reds.is_empty());if j>0{assert_eq!(data.selected_parent,parents[0])}let pp=if j==0{g}else{keys[raw[ps[0]as usize].3 as usize]};let(m,f)=v.roots(&data,pp);s.add(keys[j],if j==0{vec![blockhash::ORIGIN]}else{parents},data,*bits,m,f)}
 let cases=num(&mut it);let mut out=b"KBVPO001".to_vec();le(&mut out,cases);std::panic::set_hook(Box::new(|_|{}));for i in 0..cases{let old=num(&mut it);let cut=num(&mut it);let point=num(&mut it);let cap=num(&mut it);let budget=num(&mut it);let omit=get_ids(&vn(&mut it),&keys);let tips=get_ids(&vn(&mut it),&keys);let from=keys[old as usize];let p=keys[point as usize];let q=VirtualReference::new(&s,g,cap as u8,budget,&states,omit.into_iter().collect());let prev=q.gd(&[from]);let fp=q.vf(&prev,p);let filtered:Vec<_>=tips.iter().copied().filter(|&h|reach.is_dag_ancestor_of(fp,h)).collect();let mut d=UtxoDiff{current:from,state:states[&from].clone(),reverse:vec![],forward:vec![]};let a=std::panic::catch_unwind(std::panic::AssertUnwindSafe(||q.search(from,filtered.clone(),fp,p,&mut d)));for x in [i,old,cut,point,cap,budget,idx(fp,&ids)]{le(&mut out,x)};rv(&mut out,&tips,&ids);rv(&mut out,&filtered,&ids);rv(&mut out,&q.attempts.borrow(),&ids);rv(&mut out,&d.reverse,&ids);rv(&mut out,&d.forward,&ids);
 if let Ok((sink,c))=a{assert!(q.missing.borrow().is_none());assert_eq!(d.current,sink);let cs:Vec<_>=c.iter().copied().collect();let(parents,gd)=q.cap(sink,c,p);assert_eq!(gd.selected_parent,sink);let(m,f)=q.roots(&gd,p);for x in [0,idx(sink,&ids)]{le(&mut out,x)};rv(&mut out,&cs,&ids);rv(&mut out,&parents,&ids);rv(&mut out,&gd.mergeset_blues,&ids);rv(&mut out,&gd.mergeset_reds,&ids);le(&mut out,gd.blue_score);out.extend(gd.blue_work.bytes());for x in [idx(m,&ids),idx(f,&ids),idx(q.vf(&gd,p),&ids)]{le(&mut out,x)}
 }else{let(h,p,dir)=q.missing.borrow().unwrap();for x in [dir,idx(h,&ids),idx(p,&ids)]{le(&mut out,x)}}
 }assert!(it.next().is_none());std::fs::write(&args[2],out).unwrap();println!("exact original virtual sink/pick/merge/depth/GHOSTDAG source rows={n}, controls={cases}, no actual status/commit")}
