// Original pinned comparator and ProofLevelContext methods compiled verbatim.
// Stores are immutable fixture doubles, not a real RocksDB or admitted proof.
// Work arithmetic test-double is exact 192-bit saturation with 3 BE u64 limbs.
use std::{collections::BTreeMap,io::{self,BufRead}};
#[derive(Debug,Clone,Copy,PartialEq,Eq,PartialOrd,Ord)]struct Hash([u8;32]);
impl Hash{fn is_origin(&self)->bool{self.0==[254u8;32]}}
#[derive(Debug,Clone,Copy,PartialEq,Eq,PartialOrd,Ord)]struct BlueWorkType([u64;3]);
impl BlueWorkType{
 fn zero()->Self{Self([0;3])}
 fn saturating_add(self,b:Self)->Self{
  let mut c=0u128;let mut v=[0u64;3];for i in (0..3).rev(){let x=self.0[i] as u128+b.0[i] as u128+c;v[i]=x as u64;c=x>>64;}
  if c!=0{Self([u64::MAX;3])}else{Self(v)}
 }
 fn saturating_sub(self,b:Self)->Self{
  if self<b{return Self::zero()}
  let mut borrow=0u128;let mut v=[0u64;3];
  for i in (0..3).rev(){let x=self.0[i] as u128;let y=b.0[i] as u128+borrow;if y>x{v[i]=((1u128<<64)+x-y)as u64;borrow=1}else{v[i]=(x-y)as u64;borrow=0}}
  Self(v)
 }
 fn hex(self)->String{self.0.iter().map(|w|format!("{w:016x}")).collect()}
}
#[derive(Clone,Copy)]struct CompactData{selected_parent:Hash,blue_score:u64,blue_work:BlueWorkType}
struct DbGhostdagStore(BTreeMap<Hash,CompactData>);
impl DbGhostdagStore{
 fn get_compact_data(&self,h:Hash)->Result<CompactData,()>{self.0.get(&h).copied().ok_or(())}
 fn has(&self,h:Hash)->Result<bool,()>{Ok(self.0.contains_key(&h))}
 fn get_blue_work(&self,h:Hash)->Result<BlueWorkType,()>{Ok(self.get_compact_data(h)?.blue_work)}
 fn get_blue_score(&self,h:Hash)->Result<u64,()>{Ok(self.get_compact_data(h)?.blue_score)}
}
struct ProofLevelContext<'a>{ghostdag_store:&'a DbGhostdagStore,selected_tip:Hash}
/*LEVEL_CONTEXT*/
struct Header{hash:Hash,blue_work:BlueWorkType}
struct ProofContext{ghostdag_stores:Vec<DbGhostdagStore>,selected_tip_by_level:Vec<Hash>,pp_header:Header}
impl ProofContext{fn level(&self,l:u8)->ProofLevelContext<'_>{ProofLevelContext{ghostdag_store:&self.ghostdag_stores[l as usize],selected_tip:self.selected_tip_by_level[l as usize]}}}
#[derive(Debug,PartialEq,Eq)]enum ProofWeakness{InsufficientBlueWork,NotEnoughHeaders}
struct PruningProofManager{max_block_level:u8,pruning_proof_m:u64,genesis_hash:Hash}
impl PruningProofManager{
/*ORIGINAL_COMPARE*/
}
fn parse_hash(s:&str)->Hash{let v=(0..s.len()).step_by(2).map(|i|u8::from_str_radix(&s[i..i+2],16).unwrap()).collect::<Vec<_>>();Hash(v.try_into().unwrap())}
fn parse_work(s:&str)->BlueWorkType{assert_eq!(s.len(),48);BlueWorkType(std::array::from_fn(|i|u64::from_str_radix(&s[16*i..16*(i+1)],16).unwrap()))}
fn hashhex(h:Hash)->String{h.0.iter().map(|b|format!("{b:02x}")).collect()}
fn read_side(w:&mut std::str::SplitWhitespace<'_>,n:usize)->ProofContext{
 let header=Header{hash:parse_hash(w.next().unwrap()),blue_work:parse_work(w.next().unwrap())};
 let mut stores=vec![];let mut tips=vec![];
 for _ in 0..n{
  let count=w.next().unwrap().parse::<usize>().unwrap();
  let mut store=BTreeMap::new();let mut tip=Hash([254;32]);
  for _ in 0..count{
   tip=parse_hash(w.next().unwrap());let sp=parse_hash(w.next().unwrap());
   let score=w.next().unwrap().parse::<u64>().unwrap();let work=parse_work(w.next().unwrap());
   assert!(store.insert(tip,CompactData{selected_parent:sp,blue_score:score,blue_work:work}).is_none());
  }
  stores.push(DbGhostdagStore(store));tips.push(tip)
 }
 ProofContext{ghostdag_stores:stores,selected_tip_by_level:tips,pp_header:header}
}
// Record exact method-derived quantities for independent comparison with
// Blood's richer receipt, while comparing final branch verdict to the
// unmodified source comparator separately.
fn trace(m:&PruningProofManager,d:&ProofContext,c:&ProofContext,dr:BlueWorkType,cr:BlueWorkType)->(u8,u64,String,[BlueWorkType;6]){
 let dp=dr.saturating_sub(d.pp_header.blue_work);let cp=cr.saturating_sub(c.pp_header.blue_work);
 let z=BlueWorkType::zero();let blank=[dp,cp,z,z,z,z];
 for l in 0..=m.max_block_level{
  let dl=d.level(l);let cl=c.level(l);
  if cl.blue_score()<2*m.pruning_proof_m{continue}
  if let Some(a)=ProofLevelContext::find_common_ancestor(&cl,&dl){
   let dd=dl.blue_work_diff(a);let cd=cl.blue_work_diff(a);
   let dt=dd.saturating_add(dp);let ct=cd.saturating_add(cp);
   return (if ct>dt{0}else{1},l as u64,hashhex(a),[dp,cp,dd,cd,dt,ct])
  }
 }
 if d.pp_header.hash==m.genesis_hash{return(2,65535,"-".into(),blank)}
 for l in (0..=m.max_block_level).rev(){
  if c.level(l).blue_score()>=2*m.pruning_proof_m && d.level(l).blue_score()<2*m.pruning_proof_m{return(3,l as u64,"-".into(),blank)}
 }
 (4,65535,"-".into(),blank)
}
fn main(){
 for line in io::stdin().lock().lines(){
  let line=line.unwrap();let mut w=line.split_whitespace();
  let m=PruningProofManager{max_block_level:w.next().unwrap().parse().unwrap(),pruning_proof_m:w.next().unwrap().parse().unwrap(),genesis_hash:parse_hash(w.next().unwrap())};
  let dr=parse_work(w.next().unwrap());let cr=parse_work(w.next().unwrap());
  let d=read_side(&mut w,m.max_block_level as usize+1);let c=read_side(&mut w,m.max_block_level as usize+1);assert!(w.next().is_none());
  let (r,l,h,w)=trace(&m,&d,&c,dr,cr);
  let result=m.compare_proofs_inner(d,c,dr,cr);
  match r{0|2|3=>assert_eq!(result,Ok(())),1=>assert_eq!(result,Err(ProofWeakness::InsufficientBlueWork)),4=>assert_eq!(result,Err(ProofWeakness::NotEnoughHeaders)),_=>unreachable!()}
  println!("{r} {l} {h} {}",w.iter().map(|x|x.hex()).collect::<Vec<_>>().join(" "))
 }
}
