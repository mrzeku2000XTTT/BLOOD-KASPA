// Append to exact previous compiled original contextual adapter.
type PruningPointsList=Vec<Arc<Header>>;
struct FinalityLock<T>(T);impl<T> FinalityLock<T>{fn read(&self)->&T{&self.0}}
struct ModeledPruningPoint(Hash);impl ModeledPruningPoint{fn pruning_point(&self)->Result<Hash,StoreError>{Ok(self.0)}}
struct VirtualState{ghostdag_data:GhostdagData}
struct LkgVirtual(VirtualState);impl LkgVirtual{fn load(&self)->&VirtualState{&self.0}}
struct StatusStore(HashMap<Hash,BlockStatus>);impl StatusStore{fn get(&self,h:Hash)->Result<BlockStatus,StoreError>{self.0.get(&h).copied().ok_or(StoreError)}}
trait OptionalStatus<T>{fn optional(self)->Result<Option<T>,StoreError>;}
impl<T> OptionalStatus<T> for Result<T,StoreError>{fn optional(self)->Result<Option<T>,StoreError>{match self{Ok(x)=>Ok(Some(x)),Err(_)=>Ok(None)}}}
struct FinalityReference<'a>{
 pruning_point_store:FinalityLock<ModeledPruningPoint>,lkg_virtual_state:LkgVirtual,statuses_store:FinalityLock<StatusStore>,
 depth_manager:&'a Depth,ghostdag_store:&'a Store,reachability_service:&'a MTReachabilityService<Store>
}
include!("status_selected.rs");
fn main(){
 let args:Vec<_>=std::env::args().collect();assert_eq!(args.len(),3);let text=std::fs::read_to_string(&args[1]).unwrap();let out=Path::new(&args[2]);let mut it=text.split_whitespace();
 assert_eq!(it.next(),Some("KBFINST1"));let n=num(&mut it);assert_eq!(n,3056);
 let mut keys=Vec::new();let mut hs=Vec::new();let s=Store::new();
 for row in 0..n{
  let hash=Hash(behex(it.next().unwrap()));keys.push(hash);let bits=num(&mut it)as u32;let ts=num(&mut it);let bs=num(&mut it);let work=Uint192::from_be_bytes(behex(it.next().unwrap()));let daa=num(&mut it);let pp=num(&mut it);let sp=num(&mut it);let direct=vecn(&mut it,n);let blue=vecn(&mut it,n);let red=vecn(&mut it,n);
  assert!(direct.iter().chain(blue.iter()).chain(red.iter()).all(|x|*x<row));
  let p=if pp==n{blockhash::NONE}else{keys[pp as usize]};
  let h=Header{hash,timestamp:ts,bits,score:bs,work,daa,pruning_point:p,parents:ids(&direct,&keys)};
  let g=GhostdagData{blue_score:bs,blue_work:work,selected_parent:if sp==n{ORIGIN}else{keys[sp as usize]},mergeset_blues:Arc::new(ids(&blue,&keys)),mergeset_reds:Arc::new(ids(&red,&keys)),blues_anticone_sizes:Arc::new(HashMap::new())};
  s.add(h.clone(),g);hs.push(h);
 }
 let ix:HashMap<Hash,u64>=keys.iter().copied().enumerate().map(|(i,h)|(h,i as u64)).collect();assert_eq!(ix.len(),n as usize);
 let genesis=keys[0];let reach=MTReachabilityService::new(s.clone());let depth=Depth::new(128,200,genesis,Arc::new(s.clone()),reach.clone(),Arc::new(s.clone()),Arc::new(s.clone()));
 s.put_depth(genesis,ORIGIN,ORIGIN);
 for row in 1..n as usize{
  let g=s.get_data(keys[row]).unwrap();let sp=g.selected_parent;let pp=if sp==genesis{genesis}else{s.get_header(sp).unwrap().pruning_point};
  s.put_depth(keys[row],depth.calc_merge_depth_root(&g,pp),depth.calc_finality_point(&g,pp));
 }
 let cases=num(&mut it);let mut w=b"KBFSOUT1".to_vec();le(&mut w,cases);
 for _ in 0..cases{
  let tip=num(&mut it);let point=hs[tip as usize].pruning_point;let old=s.get_data(keys[tip as usize]).unwrap();
  let g=GhostdagData{blue_score:old.blue_score+1,blue_work:old.blue_work,selected_parent:keys[tip as usize],mergeset_blues:Arc::new(vec![keys[tip as usize]]),mergeset_reds:Arc::new(vec![]),blues_anticone_sizes:Arc::new(HashMap::new())};
  let count=num(&mut it);let mut statuses=HashMap::new();let mut history=Vec::new();
  for _ in 0..count{
   let row=num(&mut it);let code=num(&mut it);assert!(row<n&&code<=5);assert!(code==0||row<=tip);
   let h=keys[row as usize];history.push(s.get_header(h).unwrap());
   let b=match code{0=>None,1=>Some(BlockStatus::StatusInvalid),2=>Some(BlockStatus::StatusHeaderOnly),3=>Some(BlockStatus::StatusUTXOPendingVerification),4=>Some(BlockStatus::StatusDisqualifiedFromChain),5=>Some(BlockStatus::StatusUTXOValid),_=>unreachable!()};
   if let Some(b)=b{assert!(statuses.insert(h,b).is_none())}
  }
  let f=FinalityReference{pruning_point_store:FinalityLock(ModeledPruningPoint(point)),lkg_virtual_state:LkgVirtual(VirtualState{ghostdag_data:g}),statuses_store:FinalityLock(StatusStore(statuses)),depth_manager:&depth,ghostdag_store:&s,reachability_service:&reach};
  let vf=f.virtual_finality_point(&f.lkg_virtual_state.load().ghostdag_data,point);let vff=depth.calc_finality_point(&s.get_data(vf).unwrap(),point);
  // Last qualifying status calculated only for diagnostics; the decision
  // below is the exact original are_pruning_points_violating_finality.
  let last=history.iter().rev().find(|x|f.statuses_store.read().get(x.hash).optional().unwrap().is_some_and(|z|z.is_valid())).map(|x|ix[&x.hash]).unwrap_or(n);
  let violation=f.are_pruning_points_violating_finality(history);
  for q in [tip,ord(point,&ix,n),ord(vf,&ix,n),ord(vff,&ix,n),last]{le(&mut w,q)}w.push(violation as u8);
 }
 assert!(it.next().is_none());std::fs::write(out.join("status.bin"),w).unwrap();println!("compiled original pruning status finality cases={cases}");
}
