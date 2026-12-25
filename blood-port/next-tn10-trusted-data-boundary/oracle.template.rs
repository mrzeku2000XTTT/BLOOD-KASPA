// Exact original producer methods copied verbatim; all data comes from
// independent complete archived graph records, not production stores.
use std::{collections::{HashMap,HashSet,VecDeque,hash_map::Entry},cmp::Ordering,io::{self,BufRead},sync::Arc};
#[derive(Debug,Clone,Copy,Eq,PartialEq,Ord,PartialOrd,Hash)]struct Hash([u8;32]);
impl Hash{fn is_origin(&self)->bool{*self==blockhash::ORIGIN}}
mod blockhash{use super::Hash;pub const ORIGIN:Hash=Hash([254;32]);}
use blockhash::ORIGIN;
type KType=u16;
type BlueWorkType=[u8;24];
type BlockHashMap<V>=HashMap<Hash,V>;
type BlockHashSet=HashSet<Hash>;
type TraversalResult<T>=Result<T,TraversalError>;
#[derive(Debug,Eq,PartialEq)]enum TraversalError{ReachedMaxTraversalAllowed(u64,u64)}
macro_rules! trace{($($tt:tt)*)=>{}}
trait CollectVec:Iterator+Sized{fn collect_vec(self)->Vec<Self::Item>{self.collect()}}
impl<I:Iterator> CollectVec for I{}
trait Optional<T>{fn optional(self)->Result<Option<T>,()>;}
impl<T> Optional<T> for Result<T,()>{fn optional(self)->Result<Option<T>,()>{Ok(self.ok())}}
#[derive(Clone)]struct Header{hash:Hash,blue_work:BlueWorkType,blue_score:u64,parents:Vec<Hash>}
impl Header{fn direct_parents(&self)->&[Hash]{&self.parents}}
#[derive(Clone)]struct GhostdagData{hash:Hash,selected_parent:Hash,blue_work:BlueWorkType,merged:Vec<Hash>}
impl GhostdagData{fn unordered_mergeset(&self)->impl Iterator<Item=Hash>+'_ {self.merged.iter().copied()}}
impl From<&GhostdagData> for GhostdagData{fn from(v:&GhostdagData)->Self{v.clone()}}
#[derive(Clone)]struct GhostdagStore(Arc<HashMap<Hash,Arc<GhostdagData>>>);
impl GhostdagStore{
 fn get_data(&self,h:Hash)->Result<Arc<GhostdagData>,()>{self.0.get(&h).cloned().ok_or(())}
 fn get_selected_parent(&self,h:Hash)->Result<Hash,()>{Ok(self.get_data(h)?.selected_parent)}
 fn get_blue_work(&self,h:Hash)->Result<BlueWorkType,()>{Ok(self.get_data(h)?.blue_work)}
}
#[derive(Clone)]struct HeaderStore(Arc<HashMap<Hash,Arc<Header>>>);
impl HeaderStore{
 fn get_header(&self,h:Hash)->Result<Arc<Header>,()>{self.0.get(&h).cloned().ok_or(())}
 fn get_blue_score(&self,h:Hash)->Result<u64,()>{Ok(self.get_header(h)?.blue_score)}
 fn get_compact_header_data(&self,h:Hash)->Result<Arc<Header>,()>{self.get_header(h)}
}
#[derive(Clone)]struct RelationsStore(HeaderStore);
impl RelationsStore{fn get_parents(&self,h:Hash)->Result<Vec<Hash>,()>{Ok(self.0.get_header(h)?.parents.clone())}fn read(&self)->&Self{self}}
#[derive(Clone)]struct ReachabilityService(Arc<HashMap<Hash,HashSet<Hash>>>,GhostdagStore);
impl ReachabilityService{
 fn is_dag_ancestor_of(&self,a:Hash,b:Hash)->bool{self.0.get(&b).is_some_and(|s|s.contains(&a))}
 fn default_backward_chain_iterator(&self,mut h:Hash)->impl Iterator<Item=Hash>{
  let mut v=vec![];while h!=blockhash::ORIGIN{v.push(h);h=self.1.get_selected_parent(h).unwrap()}
  v.into_iter()
 }
}
struct TraversalManager{relations_store:RelationsStore,reachability_service:ReachabilityService}
impl TraversalManager{/*TRAVERSAL*/}
/*SORTABLE*/
struct GhostdagManager{ghostdag_store:GhostdagStore}
impl GhostdagManager{/*SORT*/}
type BlockWindowHeap=Vec<(SortableBlock,)>;
enum WindowType{DifficultyWindow}
struct WindowManager{ghostdag_store:GhostdagStore,windows:HashMap<Hash,BlockWindowHeap>,difficulty_sample_rate:u64}
impl WindowManager{
 fn block_window(&self,g:&Arc<GhostdagData>,_:WindowType)->Result<BlockWindowHeap,()>{self.windows.get(&g.hash).cloned().ok_or(())}
/*COVER*/
}
struct TrustedHeader{header:Arc<Header>,ghostdag:GhostdagData}
struct TrustedGhostdagData{hash:Hash,ghostdag:GhostdagData}
struct PruningPointTrustedData{anticone:Vec<Hash>,daa_window_blocks:Vec<TrustedHeader>,ghostdag_blocks:Vec<TrustedGhostdagData>,header_only_chain_segment:Vec<Hash>}
struct PruningProofManager{
 genesis_hash:Hash,ghostdag_k:KType,finality_depth:u64,traversal_manager:TraversalManager,
 ghostdag_manager:GhostdagManager,ghostdag_store:GhostdagStore,window_manager:WindowManager,
 headers_store:HeaderStore,relations_store:RelationsStore,reachability_service:ReachabilityService,
}
impl PruningProofManager{/*PRODUCER*/}
/*THRESHOLD*/
fn bytes(s:&str)->Vec<u8>{(0..s.len()).step_by(2).map(|i|u8::from_str_radix(&s[i..i+2],16).unwrap()).collect()}
fn read_vec(w:&mut std::str::SplitWhitespace<'_>)->Vec<usize>{
 let n=w.next().unwrap().parse::<usize>().unwrap();(0..n).map(|_|w.next().unwrap().parse().unwrap()).collect()
}
struct Raw{h:Hash,work:BlueWorkType,score:u64,sp:usize,p:Vec<usize>,merge:Vec<usize>,dw:Vec<usize>}
fn main(){
 for l in io::stdin().lock().lines(){
  let line=l.unwrap();let mut w=line.split_whitespace();let n=w.next().unwrap().parse::<usize>().unwrap();
  let point=w.next().unwrap().parse::<usize>().unwrap();let tips=read_vec(&mut w);
  let mut rows:Vec<Raw>=vec![];
  for _ in 0..n{
   rows.push(Raw{h:Hash(bytes(w.next().unwrap()).try_into().unwrap()),work:bytes(w.next().unwrap()).try_into().unwrap(),score:w.next().unwrap().parse().unwrap(),sp:w.next().unwrap().parse().unwrap(),p:read_vec(&mut w),merge:read_vec(&mut w),dw:read_vec(&mut w)})
  }
  assert!(w.next().is_none());
  let ids:Vec<Hash>=rows.iter().map(|r|r.h).collect();
  let idx:HashMap<Hash,usize>=ids.iter().copied().enumerate().map(|(i,h)|(h,i)).collect();
  let hashvec=|v:&[usize]|v.iter().map(|i|ids[*i]).collect::<Vec<_>>();
  let hs:HashMap<Hash,Arc<Header>>=rows.iter().map(|r|(r.h,Arc::new(Header{hash:r.h,blue_work:r.work,blue_score:r.score,parents:hashvec(&r.p)}))).collect();
  let gds:HashMap<Hash,Arc<GhostdagData>>=rows.iter().map(|r|(r.h,Arc::new(GhostdagData{hash:r.h,selected_parent:if r.sp==n{blockhash::ORIGIN}else{ids[r.sp]},blue_work:r.work,merged:hashvec(&r.merge)}))).collect();
  let windows:HashMap<Hash,BlockWindowHeap>=rows.iter().map(|r|(r.h,r.dw.iter().map(|i|(SortableBlock{hash:ids[*i],blue_work:rows[*i].work},)).collect())).collect();
  let mut past:HashMap<Hash,HashSet<Hash>>=HashMap::new();
  for r in &rows{let mut ps=HashSet::from([r.h]);for p in &r.p{ps.extend(past.get(&ids[*p]).unwrap().iter().copied())}past.insert(r.h,ps);}
  let gs=GhostdagStore(Arc::new(gds));let h=HeaderStore(Arc::new(hs));let rel=RelationsStore(h.clone());let reach=ReachabilityService(Arc::new(past),gs.clone());
  let ppm=PruningProofManager{genesis_hash:ids[0],ghostdag_k:20,finality_depth:200,traversal_manager:TraversalManager{relations_store:rel.clone(),reachability_service:reach.clone()},ghostdag_manager:GhostdagManager{ghostdag_store:gs.clone()},ghostdag_store:gs.clone(),window_manager:WindowManager{ghostdag_store:gs.clone(),windows,difficulty_sample_rate:2},headers_store:h,relations_store:rel,reachability_service:reach.clone()};
  let p=ids[point];let th=hashvec(&tips);
  let ap=ppm.traversal_manager.antipast(p,th.clone().into_iter(),None).unwrap();
  let anti=ppm.traversal_manager.anticone(p,th.clone().into_iter(),None).unwrap();
  assert_eq!(ppm.traversal_manager.antipast(p,th.clone().into_iter(),Some(ap.len()as u64)).unwrap(),ap);
  if !ap.is_empty(){assert_eq!(ppm.traversal_manager.antipast(p,th.clone().into_iter(),Some(ap.len()as u64-1)),Err(TraversalError::ReachedMaxTraversalAllowed(ap.len()as u64,ap.len()as u64-1)));}
  // Actual complete producer function and its independently invoked exact helpers.
  let r=ppm.calculate_pruning_point_anticone_and_trusted_data(p,th.into_iter());
  let mut sampled=HashSet::new();let mut legacy=HashSet::new();
  for b in &r.anticone{
   let gd=gs.get_data(*b).unwrap();let w=ppm.window_manager.block_window(&gd,WindowType::DifficultyWindow).unwrap();
   sampled.extend(ppm.window_manager.consecutive_cover_for_window(gd,&w));
   legacy.extend(ppm.get_ghostdag_chain_k_depth(*b,20));
  }
  let before:HashSet<Hash>=sampled.union(&legacy).copied().collect();
  let final_rows:HashSet<Hash>=r.daa_window_blocks.iter().map(|x|x.header.hash).collect();
  assert_eq!(legacy,r.ghostdag_blocks.iter().map(|d|d.hash).collect());
  let added:HashSet<Hash>=final_rows.difference(&before).copied().collect();
  let cutoff=reach.default_backward_chain_iterator(p).find(|x|!seq_commit_within_threshold(rows[rows[point].sp].score,rows[idx[x]].score,200));
  let min=before.iter().map(|x|rows[idx[x]].work).min().unwrap();
  let ordered=|v:Vec<Hash>|v.into_iter().map(|x|idx[&x].to_string()).collect::<Vec<_>>().join(",");
  let canonical=|v:HashSet<Hash>|{let mut z=v.into_iter().map(|x|idx[&x]).collect::<Vec<_>>();z.sort();z.iter().map(|i|i.to_string()).collect::<Vec<_>>().join(",")};
  println!("{}|{}|{}|{}|{}|{}|{}|{}|{}|{}|{}",ordered(ap),ordered(anti),ordered(r.anticone),canonical(sampled),canonical(legacy),canonical(before),canonical(added),canonical(final_rows),ordered(r.header_only_chain_segment),cutoff.map(|x|idx[&x].to_string()).unwrap_or("-".into()),min.iter().map(|b|format!("{b:02x}")).collect::<String>());
 }
}
