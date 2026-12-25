use std::{collections::{BTreeMap,BTreeSet},ops::RangeInclusive,io::{self,BufRead}};
#[derive(Clone,Copy,PartialEq,Eq,PartialOrd,Ord,Debug)]struct Hash([u8;32]);
impl Hash{fn from_bytes(b:[u8;32])->Self{Self(b)}fn as_bytes(self)->[u8;32]{self.0}fn read_from_bytes(x:&[u8])->Result<Self,()>{Ok(Self(x.try_into().map_err(|_|())?))}}
const ZERO_HASH:Hash=Hash([0;32]);type LaneTipHash=Hash;type LaneKey=Hash;type BlockHash=Hash;
#[derive(Debug)]enum StoreError{DbError(()),DataInconsistency(String)}
type StoreResult<T>=Result<T,StoreError>;
/*MAYBE*/
#[derive(Clone,Copy)]struct Score(u64);impl Score{fn blue_score(&self)->u64{self.0}}
#[derive(Clone,Copy)]struct LaneVersionKey{prefix:u8,lane_key:Hash,rev_blue_score:Score,block_hash:Hash}
impl LaneVersionKey{
 fn seek_key(prefix:u8,lane_key:Hash,target_blue_score:u64)->Self{Self{prefix,lane_key,rev_blue_score:Score(target_blue_score),block_hash:ZERO_HASH}}
 fn bytes(&self)->Vec<u8>{let mut a=vec![self.prefix];a.extend(self.lane_key.0);a.extend((u64::MAX-self.rev_blue_score.0).to_be_bytes());a.extend(self.block_hash.0);a}
 fn ref_from_bytes(b:&[u8])->Result<Self,()>{if b.len()!=73{return Err(())}Ok(Self{prefix:b[0],lane_key:Hash::read_from_bytes(&b[1..33])?,rev_blue_score:Score(u64::MAX-u64::from_be_bytes(b[33..41].try_into().map_err(|_|())?)),block_hash:Hash::read_from_bytes(&b[41..73])?})}
}
struct ReacquiringRawIterator<'a>{rows:&'a[(Vec<u8>,Vec<u8>)],i:usize}
impl<'a> ReacquiringRawIterator<'a>{
 fn seek(&mut self,k:LaneVersionKey){let k=k.bytes();self.i=self.rows.partition_point(|r|r.0<k)}
 fn valid(&self)->bool{self.i<self.rows.len()}
 fn key(&self)->Option<&[u8]>{self.rows.get(self.i).map(|r|r.0.as_slice())}
 fn value(&self)->Option<&[u8]>{self.rows.get(self.i).map(|r|r.1.as_slice())}
 fn next(&mut self){self.i+=1}fn status(&self)->Result<(),()>{Ok(())}
}
/*CURSOR*/
#[derive(Clone)]struct Row{key:Hash,score:u64,block:Hash,tip:Hash}
struct LaneStore{r:Vec<Row>}
impl LaneStore{
 fn get_at(&self,key:Hash,target:u64,min:u64)->impl Iterator<Item=StoreResult<MaybeFork<LaneTipHash>>>+'_{
  self.r.iter().filter(move|r|r.key==key&&r.score<=target&&r.score>=min).map(|r|Ok(MaybeFork::new(r.tip,r.score,r.block)))
 }
 /*LATEST*/
}
#[derive(Clone,Copy)]struct SmtReadBounds{target:u64,min:u64}
impl SmtReadBounds{fn new(target:u64,min:u64)->Self{Self{target,min}}}
#[derive(Clone,Copy)]struct SeqCommitBounds{parent_blue_score:u64,parent_active_min:u64,current_active_min:u64}
impl SeqCommitBounds{/*BOUNDS*/}
#[derive(Clone,Copy,PartialEq,Eq,Debug)]enum ScoreIndexKind{LeafUpdate,Structural}
mod keys{pub(super) use super::ScoreIndexKind;}
#[derive(Clone)]struct Marker{score:u64,block:Hash,kind:ScoreIndexKind,keys:Vec<Hash>}
struct ScoreIndex{m:Vec<Marker>}
impl ScoreIndex{
 fn get_leaf_updates(&self,r:RangeInclusive<u64>)->impl Iterator<Item=StoreResult<MaybeFork<Vec<Hash>>>>+'_{
  self.m.iter().filter(move|x|x.kind==ScoreIndexKind::LeafUpdate&&r.contains(&x.score)).map(|x|Ok(MaybeFork::new(x.keys.clone(),x.score,x.block)))
 }
 fn put(&self,b:BatchDbWriter,score:u64,kind:ScoreIndexKind,block:Hash,k:&[Hash],_:u8)->StoreResult<()>{b.0.v.push(Marker{score,block,kind,keys:k.to_vec()});Ok(())}
}
struct SmtStores{lane_version:LaneStore,score_index:ScoreIndex}
impl SmtStores{
 fn get_lane(&self,k:Hash,b:SmtReadBounds,is_canonical:impl FnMut(Hash)->bool)->Option<Verified<Hash>>{self.lane_version.get_at_canonical(k,b.target,b.min,is_canonical).unwrap()}
}
struct Reach(BTreeMap<Hash,u8>);
impl Reach{fn try_is_chain_ancestor_of(&self,h:Hash,_:Hash)->Result<bool,()>{match self.0.get(&h){Some(0)=>Ok(true),Some(1)=>Ok(false),_=>Err(())}}}
struct Processor{reachability_service:Reach,smt_stores:SmtStores}
struct BlockLaneChanges{blue_score:u64,changes:BTreeMap<LaneKey,Option<LaneTipHash>>}
impl BlockLaneChanges{/*CHANGES*/}
mod processor{use super::*;pub(super) struct SmtProcessor{pub expiry:Vec<Hash>}impl SmtProcessor{pub fn expire_lane(&mut self,h:Hash){self.expiry.push(h)}}}
mod kaspa_smt_store{pub(super) use super::processor;}
impl Processor{/*CANONICAL*/ /*EXPIRY*/}
#[derive(Default)]struct WriteBatch{v:Vec<Marker>}
struct BatchDbWriter<'a>(&'a mut WriteBatch);impl<'a> BatchDbWriter<'a>{fn new(b:&'a mut WriteBatch)->Self{Self(b)}}
fn hx(h:Hash)->String{h.0.iter().map(|x|format!("{x:02x}")).collect()}
fn unhex(s:&str)->Hash{Hash(std::array::from_fn(|i|u8::from_str_radix(&s[i*2..i*2+2],16).unwrap()))}
fn main(){
 let stdin=io::stdin();let mut l=stdin.lock().lines();let n:usize=l.next().unwrap().unwrap().parse().unwrap();let mut rows=vec![];
 for _ in 0..n{let t=l.next().unwrap().unwrap();let x:Vec<_>=t.split_whitespace().collect();rows.push(Row{key:unhex(x[0]),score:x[1].parse().unwrap(),block:unhex(x[2]),tip:unhex(x[3])});}
 rows.sort_by_key(|x|(x.key,std::cmp::Reverse(x.score),x.block));
 let raw=rows.iter().map(|x|(LaneVersionKey{prefix:7,lane_key:x.key,rev_blue_score:Score(x.score),block_hash:x.block}.bytes(),x.tip.0.to_vec())).collect::<Vec<_>>();
 let n:usize=l.next().unwrap().unwrap().parse().unwrap();let mut markers=vec![];for _ in 0..n{let t=l.next().unwrap().unwrap();let x:Vec<_>=t.split_whitespace().collect();markers.push(Marker{score:x[0].parse().unwrap(),block:unhex(x[1]),kind:if x[2]=="0"{ScoreIndexKind::LeafUpdate}else{ScoreIndexKind::Structural},keys:x[3..].iter().map(|x|unhex(x)).collect()});}
 markers.sort_by_key(|m|(std::cmp::Reverse(m.score),if m.kind==ScoreIndexKind::LeafUpdate{0}else{1},m.block));
 for l in l{let l=l.unwrap();let x:Vec<_>=l.split_whitespace().collect();let mut k=0;let op=x[k];k+=1;let target:u64=x[k].parse().unwrap();k+=1;let min:u64=x[k].parse().unwrap();k+=1;let n:usize=x[k].parse().unwrap();k+=1;let mut known=BTreeMap::new();
  for _ in 0..n{known.insert(unhex(x[k]),x[k+1].parse::<u8>().unwrap());k+=2;}
  let p=Processor{reachability_service:Reach(known),smt_stores:SmtStores{lane_version:LaneStore{r:rows.clone()},score_index:ScoreIndex{m:markers.clone()}}};
  let selected=Hash([0x77;32]);let canon=|h|p.is_smt_canonical(h,selected);
  if op=="P"{
   let cursor=if x[k]=="-"{None}else{Some(unhex(x[k]))};let limit:usize=x[k+1].parse().unwrap();let mut it=ReacquiringRawIterator{rows:&raw,i:0};let from=start_seek_key(7,cursor,target);let mut done=from.is_none();if let Some(s)=from{it.seek(s)}
   let result=std::iter::from_fn(||advance_canonical_lane(&mut it,7,min,target,&canon,&mut done)).take(limit).map(|r|{let(k,v)=r.unwrap();format!("{}:{}:{}:{}",hx(k),v.blue_score(),hx(v.block_hash()),hx(*v.data()))}).collect::<Vec<_>>();println!("{}",result.join(","));
  }else if op=="E"{
   let current=min;let f:u64=x[k].parse().unwrap();let mut proc=processor::SmtProcessor{expiry:vec![]};let count=p.expire_stale_lanes(&mut proc,SeqCommitBounds::new(target,current,f),selected);
   println!("{}|{}|{}",count,proc.expiry.iter().map(|h|hx(*h)).collect::<Vec<_>>().join(","),SeqCommitBounds::inclusive_prune_cutoff(current,f));
  }else{
   let mut c=BlockLaneChanges::new(target);let n:usize=x[k].parse().unwrap();k+=1;for _ in 0..n{c.expire(unhex(x[k]));k+=1}let n:usize=x[k].parse().unwrap();k+=1;for _ in 0..n{c.update(unhex(x[k]),unhex(x[k+1]));k+=2}let extra=x[k..].iter().map(|h|unhex(h)).collect::<Vec<_>>();
   let mut b=WriteBatch::default();c.flush_score_index(&p.smt_stores,&mut b,selected,0,extra).unwrap();println!("{}",b.v.iter().map(|m|format!("{}:{}:{}",m.score,if m.kind==ScoreIndexKind::LeafUpdate{0}else{1},m.keys.iter().map(|h|hx(*h)).collect::<Vec<_>>().join(","))).collect::<Vec<_>>().join("|"));
  }
 }
}
