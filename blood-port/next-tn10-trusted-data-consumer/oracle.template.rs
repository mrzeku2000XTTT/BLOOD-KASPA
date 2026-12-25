// Pinned upstream method bodies inserted without rewriting. Immutable
// archive data/store and slice arithmetic adapters only.
use std::{collections::{HashMap,HashSet},cmp::Ordering,io::{self,BufRead},sync::{Arc,OnceLock},ops::Deref};
#[derive(Clone,Copy,Debug,Eq,PartialEq,Ord,PartialOrd,Hash)]struct Hash([u8;32]);
impl std::fmt::Display for Hash {fn fmt(&self,f:&mut std::fmt::Formatter<'_>)->std::fmt::Result{write!(f,"{:?}",self.0)}}
impl Hash {fn is_origin(&self)->bool{*self==ORIGIN}}
mod blockhash {use super::Hash;pub const ORIGIN:Hash=Hash([254;32]);}
use blockhash::ORIGIN;
type KType=u16;
type BlueWorkType=u64; // explicitly range-checked archival values only.
type BlockHashMap<V>=HashMap<Hash,V>;
type BlockHashSet=HashSet<Hash>;
type BlockHashes=Arc<Vec<Hash>>;
type HashKTypeMap=Arc<HashMap<Hash,KType>>;
static WORKS:OnceLock<HashMap<u32,u64>>=OnceLock::new();
fn calc_work(bits:u32)->u64{WORKS.get().unwrap()[&bits]}
enum Refs<'a,T>{Borrowed(&'a T),Owned(Arc<T>)}
impl<'a,T> From<&'a T> for Refs<'a,T>{fn from(v:&'a T)->Self{Self::Borrowed(v)}}
impl<'a,T> From<Arc<T>> for Refs<'a,T>{fn from(v:Arc<T>)->Self{Self::Owned(v)}}
impl<T> Deref for Refs<'_,T>{type Target=T;fn deref(&self)->&T{match self{Self::Borrowed(v)=>v,Self::Owned(v)=>v}}}
#[derive(Clone)]struct Header{hash:Hash,blue_work:u64,blue_score:u64,parents:Vec<Hash>,bits:u32}
impl Header{fn direct_parents(&self)->&[Hash]{&self.parents}}
#[derive(Clone,Default)]struct GhostdagData{blue_score:u64,blue_work:u64,selected_parent:Hash,mergeset_blues:BlockHashes,mergeset_reds:BlockHashes,blues_anticone_sizes:HashKTypeMap}
impl Default for Hash{fn default()->Self{Hash([0;32])}}
impl GhostdagData{/*NEW*/ /*ADD*/}
struct GhostdagStore(HashMap<Hash,Arc<GhostdagData>>);
impl GhostdagStore{
 fn get_data(&self,h:Hash)->Result<Arc<GhostdagData>,()>{self.0.get(&h).cloned().ok_or(())}
 fn get_selected_parent(&self,h:Hash)->Result<Hash,()>{Ok(self.get_data(h)?.selected_parent)}
 fn get_blue_work(&self,h:Hash)->Result<u64,()>{Ok(self.get_data(h)?.blue_work)}
 fn get_blue_score(&self,h:Hash)->Result<u64,()>{Ok(self.get_data(h)?.blue_score)}
 fn get_blues_anticone_sizes(&self,h:Hash)->Result<HashKTypeMap,()>{Ok(self.get_data(h)?.blues_anticone_sizes.clone())}
}
struct HeaderStore(HashMap<Hash,Arc<Header>>);
impl HeaderStore{fn get_bits(&self,h:Hash)->Result<u32,()>{self.0.get(&h).map(|h|h.bits).ok_or(())}}
struct ReachabilityService(HashMap<Hash,HashSet<Hash>>);
impl ReachabilityService{
 fn is_dag_ancestor_of(&self,a:Hash,b:Hash)->bool{self.0.get(&b).is_some_and(|s|s.contains(&a))}
 fn read(&self)->&Self{self}
}
struct GhostdagManager{
 genesis_hash:Hash,k:KType,ghostdag_store:GhostdagStore,headers_store:HeaderStore,reachability_service:ReachabilityService,level_work:u64
}
impl GhostdagManager{/*SELECT*/ /*COLOR*/}
 /*TYPES*/ /*SORTABLE*/
#[derive(Clone)]struct ExternalGhostdagData{blue_score:u64,blue_work:u64,selected_parent:Hash,mergeset_blues:Vec<Hash>,mergeset_reds:Vec<Hash>,blues_anticone_sizes:HashMap<Hash,u16>}
impl From<&GhostdagData> for ExternalGhostdagData{fn from(g:&GhostdagData)->Self{Self{blue_score:g.blue_score,blue_work:g.blue_work,selected_parent:g.selected_parent,mergeset_blues:(*g.mergeset_blues).clone(),mergeset_reds:(*g.mergeset_reds).clone(),blues_anticone_sizes:(*g.blues_anticone_sizes).clone()}}}
struct Block{header:Arc<Header>,full:bool}
impl Block{
 fn from_header_arc(header:Arc<Header>)->Self{Self{header,full:false}}
 fn hash(&self)->Hash{self.header.hash}
 fn is_header_only(&self)->bool{!self.full}
}
struct TrustedBlock{block:Block,ghostdag:ExternalGhostdagData}
impl TrustedBlock{fn new(block:Block,ghostdag:ExternalGhostdagData)->Self{Self{block,ghostdag}}}
struct TrustedHeader{header:Arc<Header>,ghostdag:ExternalGhostdagData}
struct TrustedGhostdagData{hash:Hash,ghostdag:ExternalGhostdagData}
struct TrustedDataEntry{block:Block}
struct TrustedDataPackage{daa_window:Vec<TrustedHeader>,ghostdag_window:Vec<TrustedGhostdagData>}
#[derive(Debug)]enum ProtocolError{Other(&'static str)}
impl TrustedDataPackage{/*BUILD*/}
#[derive(Debug)]enum PruningImportError{MissingPruningPointChainSegment(Hash),UnexpectedPruningPointChainSegmentBlock(Hash),PruningPointAnticoneMissingBody(Hash),TrustedBlockInPruningPointFuture(Hash,Hash)}
type PruningImportResult<T>=Result<T,PruningImportError>;
struct PruningProofManager{genesis_hash:Hash,finality_depth:u64,reachability_store:ReachabilityService}
impl PruningProofManager{
 /*CHAIN*/
 fn body_gate(&self,pruning_point:Hash,trusted_set:&[TrustedBlock])->PruningImportResult<()>{/*SANITY*/ Ok(())}
}
/*THRESHOLD*/
fn bytes(s:&str)->Vec<u8>{(0..s.len()).step_by(2).map(|i|u8::from_str_radix(&s[i..i+2],16).unwrap()).collect()}
fn read_vec(w:&mut std::str::SplitWhitespace<'_>)->Vec<usize>{let n=w.next().unwrap().parse::<usize>().unwrap();(0..n).map(|_|w.next().unwrap().parse().unwrap()).collect()}
struct Raw{h:Hash,work:u64,score:u64,bits:u32,own:u64,sp:usize,p:Vec<usize>,bl:Vec<usize>,red:Vec<usize>}
fn main(){
 let mut lines=io::stdin().lock().lines();let line=lines.next().unwrap().unwrap();let mut w=line.split_whitespace();
 let n=w.next().unwrap().parse::<usize>().unwrap();let mut rows:Vec<Raw>=vec![];
 for _ in 0..n{rows.push(Raw{h:Hash(bytes(w.next().unwrap()).try_into().unwrap()),work:w.next().unwrap().parse().unwrap(),score:w.next().unwrap().parse().unwrap(),bits:w.next().unwrap().parse().unwrap(),own:w.next().unwrap().parse().unwrap(),sp:w.next().unwrap().parse().unwrap(),p:read_vec(&mut w),bl:read_vec(&mut w),red:read_vec(&mut w)})}
 assert!(w.next().is_none());
 let ids:Vec<Hash>=rows.iter().map(|r|r.h).collect();
 let idx:HashMap<Hash,usize>=ids.iter().copied().enumerate().map(|(i,h)|(h,i)).collect();
 let hashvec=|v:&[usize]|v.iter().map(|i|ids[*i]).collect::<Vec<_>>();
 let fmt=|v:&[Hash]|v.iter().map(|h|idx.get(h).copied().unwrap_or(n).to_string()).collect::<Vec<_>>().join(",");
 let hs:HashMap<Hash,Arc<Header>>=rows.iter().map(|r|(r.h,Arc::new(Header{hash:r.h,blue_work:r.work,blue_score:r.score,parents:hashvec(&r.p),bits:r.bits}))).collect();
 let mut works=HashMap::new();for r in &rows{assert!(works.insert(r.bits,r.own).is_none_or(|x|x==r.own));}
 WORKS.set(works).unwrap();
 let mut past:HashMap<Hash,HashSet<Hash>>=HashMap::new();
 for r in &rows{let mut ps=HashSet::from([r.h]);for p in &r.p{ps.extend(past.get(&ids[*p]).unwrap().iter().copied())}past.insert(r.h,ps);}
 let mut m=GhostdagManager{genesis_hash:ids[0],k:20,ghostdag_store:GhostdagStore(HashMap::from([(ids[0],Arc::new(GhostdagData{selected_parent:ORIGIN,..Default::default()}))])),
 headers_store:HeaderStore(hs.clone()),reachability_service:ReachabilityService(past.clone()),level_work:0};
 for r in rows.iter().skip(1){
  let sp=m.find_selected_parent(hashvec(&r.p));
  assert_eq!(sp,ids[r.sp]);let mut merge=past[&r.h].difference(&past[&sp]).copied().filter(|h|*h!=r.h).collect::<Vec<_>>();
  merge.sort_by_key(|h|SortableBlock{hash:*h,blue_work:rows[idx[h]].work});
  let g=m.ghostdag_from_mergeset(sp,merge);
  assert_eq!(g.blue_score,r.score);assert_eq!(g.blue_work,r.work);
  assert_eq!(*g.mergeset_blues,hashvec(&r.bl));assert_eq!(*g.mergeset_reds,hashvec(&r.red));
  m.ghostdag_store.0.insert(r.h,Arc::new(g));
 }
 let fmt_sizes=|g:&HashMap<Hash,u16>|{let mut v=g.iter().map(|(h,s)|(idx.get(h).copied().unwrap_or(n),*s)).collect::<Vec<_>>();v.sort();v.iter().map(|(i,s)|format!("{i}:{s}")).collect::<Vec<_>>().join(",")};
 for h in &ids{let g=&m.ghostdag_store.0[h];println!("G|{}|{}|{}|{}|{}|{}",g.blue_score,g.blue_work,idx.get(&g.selected_parent).copied().unwrap_or(n),fmt(&g.mergeset_blues),fmt(&g.mergeset_reds),fmt_sizes(&g.blues_anticone_sizes));}
 let p=PruningProofManager{genesis_hash:ids[0],finality_depth:200,reachability_store:ReachabilityService(past)};
 for l in lines{
  let l=l.unwrap();let mut w=l.split_whitespace();let point=ids[w.next().unwrap().parse::<usize>().unwrap()];
  let body=hashvec(&read_vec(&mut w));let meta=hashvec(&read_vec(&mut w));let tail=hashvec(&read_vec(&mut w));assert!(w.next().is_none());
  let pkg=TrustedDataPackage{daa_window:meta.iter().map(|h|TrustedHeader{header:hs[h].clone(),ghostdag:(&*m.ghostdag_store.0[h]).into()}).collect(),ghostdag_window:vec![]};
  let entries=body.iter().map(|h|TrustedDataEntry{block:Block{header:hs[h].clone(),full:true}}).collect();
  let trusted=pkg.build_trusted_subdag(entries).unwrap();
  let tail_headers:Vec<_>=tail.iter().map(|h|hs[h].clone()).collect();
  let map:HashMap<_,_>=trusted.iter().map(|t|(t.block.hash(),t.block.header.clone())).chain(tail_headers.iter().map(|h|(h.hash,h.clone()))).collect();
  let chain=p.verify_and_build_chain_segment_map(point,&hs[&point],&map,&tail_headers).unwrap();
  p.body_gate(point,&trusted).unwrap();
  let mut chain_rows=vec![];let mut chain_parents=vec![];let mut cur=point;
  while let Some(sp)=chain.get(&cur){chain_rows.push(cur);chain_parents.push(*sp);cur=*sp;}
  println!("P|{}|{}|{}",fmt(&trusted.iter().map(|t|t.block.hash()).collect::<Vec<_>>()),fmt(&chain_rows),fmt(&chain_parents));
  for t in trusted{let g=t.ghostdag;println!("T|{}|{}|{}|{}|{}|{}",idx[&t.block.hash()],t.block.full,idx.get(&g.selected_parent).copied().unwrap_or(n),fmt(&g.mergeset_blues),fmt(&g.mergeset_reds),fmt_sizes(&g.blues_anticone_sizes));}
  let package=||TrustedDataPackage{daa_window:meta.iter().map(|h|TrustedHeader{header:hs[h].clone(),ghostdag:(&*m.ghostdag_store.0[h]).into()}).collect(),ghostdag_window:vec![]};
  let full_entries=||body.iter().map(|h|TrustedDataEntry{block:Block{header:hs[h].clone(),full:true}}).collect();
  let mut bad=package();bad.daa_window.retain(|x|x.header.hash!=point);
  assert!(matches!(bad.build_trusted_subdag(full_entries()),Err(ProtocolError::Other("missing ghostdag data for some trusted entries"))));
  let mut bad=package();bad.daa_window.iter_mut().find(|x|x.header.hash==point).unwrap().ghostdag.selected_parent=point;
  assert!(matches!(bad.build_trusted_subdag(full_entries()),Err(ProtocolError::Other("trusted GHOSTDAG selected parent does not have lower blue work"))));
  let mut missing=map.clone();let sp=hs[&point].direct_parents()[0];missing.remove(&sp);
  assert!(matches!(p.verify_and_build_chain_segment_map(point,&hs[&point],&missing,&tail_headers),Err(PruningImportError::MissingPruningPointChainSegment(h)) if h==sp));
  let mut bad_tail=tail_headers.clone();bad_tail.push(hs[&body[1]].clone());
  assert!(matches!(p.verify_and_build_chain_segment_map(point,&hs[&point],&map,&bad_tail),Err(PruningImportError::UnexpectedPruningPointChainSegmentBlock(h)) if h==body[1]));
  let mut bad=package().build_trusted_subdag(full_entries()).unwrap();
  bad.iter_mut().find(|t|t.block.hash()==body[1]).unwrap().block.full=false;
  assert!(matches!(p.body_gate(point,&bad),Err(PruningImportError::PruningPointAnticoneMissingBody(h)) if h==body[1]));
  let mut count=5;
  if let Some(future)=ids.iter().copied().find(|h|*h!=point&&p.reachability_store.is_dag_ancestor_of(point,*h)){
   let mut bad=package().build_trusted_subdag(full_entries()).unwrap();
   bad.push(TrustedBlock::new(Block{header:hs[&future].clone(),full:true},(&*m.ghostdag_store.0[&future]).into()));
   assert!(matches!(p.body_gate(point,&bad),Err(PruningImportError::TrustedBlockInPruningPointFuture(h,pp)) if h==future&&pp==point));count+=1;
  }
  println!("N|{count}");
 }
}
