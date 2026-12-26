// Std-only, complete original source model. No real database or runtime
// status is created; original methods operate on independently pinned
// original header/GD/reachability metadata and an explicit source roster.
impl std::fmt::Display for PruningImportError {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        match self {
            Self::WrongHeaderPruningPoint(a,b)=>write!(f,"pruning point {a} of header {b} is not consistent with past pruning points"),
            Self::MissingPointedPruningPoint=>write!(f,"a past pruning point is pointing at a missing point"),
            Self::WrongPointedPruningPoint=>write!(f,"a past pruning point is pointing at the wrong point"),
            Self::UnpointedPruningPoint=>write!(f,"a past pruning point has not been pointed at"),
        }
    }
}
#[derive(Debug)]enum TraversalError{ReachedMaxTraversalAllowed(u64,u64)}
type TraversalResult<T>=Result<T,TraversalError>;
macro_rules! trace{($($t:tt)*)=>{}}
struct SourceDag{ancestors:HashMap<Hash,HashSet<Hash>>}
impl SourceDag{fn is_dag_ancestor_of(&self,a:Hash,d:Hash)->bool{self.ancestors.get(&d).is_some_and(|m|m.contains(&a))}}
impl Store{fn get_parents(&self,h:Hash)->Result<Arc<Vec<Hash>>,StoreError>{Ok(Arc::new(self.get_header(h)?.parents.clone()))}}
struct DagTraversalReference<'a>{reachability_service:&'a SourceDag,relations_store:&'a Store}
#[derive(Debug)]enum ConsensusError{General(&'static str),GeneralOwned(String)}
type ConsensusResult<T>=Result<T,ConsensusError>;
struct TipStore(SortableBlock);impl TipStore{fn get(&self)->Result<SortableBlock,StoreError>{Ok(self.0.clone())}}
struct PointStore(Hash,u64);impl PointStore{fn pruning_point_and_index(&self)->Result<(Hash,u64),StoreError>{Ok((self.0,self.1))}}
struct ReadStore<T>(T);impl<T> ReadStore<T>{fn read(&self)->&T{&self.0}}
struct Services<'a>{pruning_point_manager:&'a PruningReference}
struct ConsensusReference<'a>{storage:Storage,pruning_point_store:ReadStore<PointStore>,services:Services<'a>}
struct Storage{headers_selected_tip_store:ReadStore<TipStore>}
#[derive(Clone)]struct ConsensusProxy{store:Store,point:Hash,hst:SortableBlock,history_idx:u64,prune:Arc<PruningReference>}
impl ConsensusProxy{
    async fn async_get_header(&self,h:Hash)->Result<Arc<Header>,StoreError>{self.store.get_header(h)}
    async fn async_get_headers_selected_tip(&self)->Hash{self.hst.hash}
    async fn async_pruning_point(&self)->Hash{self.point}
    async fn async_validate_pruning_points(&self,sink:Hash)->ConsensusResult<()>{
        ConsensusReference{storage:Storage{headers_selected_tip_store:ReadStore(TipStore(self.hst.clone()))},pruning_point_store:ReadStore(PointStore(self.point,self.history_idx)),services:Services{pruning_point_manager:&self.prune}}.validate_pruning_points(sink)
    }
}
struct StageContext{local:ConsensusProxy}
impl StageContext{fn consensus(&self)->Self{Self{local:self.local.clone()}}async fn session(&self)->ConsensusProxy{self.local.clone()}}
struct StageFlow{ctx:StageContext}
#[derive(Debug)]enum ProtocolError{Consensus(ConsensusError),Other(&'static str),OtherOwned(String)}
impl From<ConsensusError> for ProtocolError{fn from(v:ConsensusError)->Self{Self::Consensus(v)}}
// Original async timestamp/proof tail only, not mock network/SYNC functions.
fn once_ready<F:std::future::Future>(f:F)->F::Output{let mut f=std::pin::pin!(f);let w=std::task::Waker::noop();let mut ctx=std::task::Context::from_waker(w);match f.as_mut().poll(&mut ctx){std::task::Poll::Ready(x)=>x,std::task::Poll::Pending=>panic!("unexpected IO in source-only adapter")}}
struct HstCtx{hash:Hash,pruning_point:Hash}
struct HstHeader{blue_work:BlueWorkType}
mod reachability{use super::*;pub fn is_chain_ancestor_of(a:&Store,p:Hash,c:Hash)->Result<bool,StoreError>{Ok(a.is_chain_ancestor_of(p,c))}}
include!("stage_gates_selected.rs");
fn encode_gate(r:Result<Hash,ProtocolError>)->u64{
    match r{
        Ok(_)=>0,
        Err(ProtocolError::Consensus(ConsensusError::General("pruning point does not coincide with the synced header selected tip")))=>1,
        Err(ProtocolError::Consensus(ConsensusError::General("pruning point does not coincide with the syncer's sink (virtual selected parent)")))=>2,
        Err(ProtocolError::Consensus(ConsensusError::GeneralOwned(s)))=>{assert!(s.starts_with("past pruning points do not form a valid chain: "));3},
        Err(ProtocolError::OtherOwned(s))=>{assert!(s.contains("too small or negative"));4},
        Err(ProtocolError::Other("staging pruning point differs from the validated headers proof"))=>5,
        x=>panic!("unexpected original error: {x:?}"),
    }
}
fn ranked(store:&Store,h:Hash)->SortableBlock{SortableBlock::new(h,store.get_blue_work(h).unwrap())}
fn checks(s:&Store,prune:&Arc<PruningReference>,point:Hash,tip:Hash,sink:Hash,cutoff:usize,old_tip:Hash,proof:Hash,history:&[Hash])->u64{
    assert!(!history.is_empty());s.replace_history(history.to_vec());
    let current=ConsensusProxy{store:s.clone(),point:prune.genesis_hash,hst:ranked(s,old_tip),history_idx:0,prune:prune.clone()};
    let staging=ConsensusProxy{store:s.clone(),point,hst:ranked(s,tip),history_idx:history.len() as u64-1,prune:prune.clone()};
    let f=StageFlow{ctx:StageContext{local:current}};
    let _=cutoff;encode_gate(once_ready(f.post_sync(staging,sink,proof)))
}
fn main(){
    let args:Vec<_>=std::env::args().collect();assert_eq!(args.len(),3);let raw=std::fs::read_to_string(&args[1]).unwrap();let out=Path::new(&args[2]);let mut it=raw.split_whitespace();assert_eq!(it.next(),Some("KBSTREF1"));let n=num(&mut it);assert_eq!(n,658);
    let s=Store::new();let mut keys=Vec::new();let mut parents:Vec<Vec<u64>>=Vec::new();let mut psets:HashMap<Hash,HashSet<Hash>>=HashMap::new();
    for j in 0..n{
        let id=Hash(behex(it.next().unwrap()));keys.push(id);let bits=num(&mut it)as u32;let ts=num(&mut it);let score=num(&mut it);let work=Uint192::from_be_bytes(behex(it.next().unwrap()));let daa=num(&mut it);let pp=num(&mut it);let sp=num(&mut it);let direct=vecn(&mut it,n);let blue=vecn(&mut it,n);
        assert!(direct.iter().chain(blue.iter()).all(|x|*x<j));let direct_keys=ids(&direct,&keys);let mut past=HashSet::from([id]);for p in &direct_keys{past.extend(psets[p].iter().copied())}assert!(psets.insert(id,past).is_none());parents.push(direct);
        let h=Header{hash:id,timestamp:ts,bits,score,work,daa,pruning_point:if pp==n{blockhash::NONE}else{keys[pp as usize]},parents:direct_keys};
        let gd=GhostdagData{blue_score:score,blue_work:work,selected_parent:if sp==n{ORIGIN}else{keys[sp as usize]},mergeset_blues:Arc::new(ids(&blue,&keys)),mergeset_reds:Arc::new(vec![]),blues_anticone_sizes:Arc::new(HashMap::new())};s.add(h,gd);
    }
    let ix:HashMap<Hash,u64>=keys.iter().copied().enumerate().map(|(i,x)|(x,i as u64)).collect();assert_eq!(ix.len(),n as usize);
    let genesis=keys[0];let reach=MTReachabilityService::new(s.clone());let prune=Arc::new(PruningReference{pruning_depth:450,finality_depth:200,genesis_hash:genesis,reachability_service:reach.clone(),ghostdag_store:s.clone(),headers_store:s.clone(),pruning_samples_store:PS(s.clone()),past_pruning_points_store:PPS(s.clone()),pruning_samples_steps:3});
    // Exact original expected_header_pruning_point and actual declared
    // references from the complete source; no fabricated sample witnesses.
    s.put_sample(genesis,genesis).unwrap();let mut samples=b"KBSTSMP1".to_vec();le(&mut samples,n-1);
    for j in 1..n as usize{let id=keys[j];let r=prune.expected_header_pruning_point(s.get_compact_data(id).unwrap());assert_eq!(r.pruning_point,s.get_header(id).unwrap().pruning_point);s.put_sample(id,r.pruning_sample).unwrap();for x in [j as u64,ix[&r.pruning_sample],ix[&r.pruning_point]]{le(&mut samples,x)}}
    std::fs::write(out.join("samples.bin"),samples).unwrap();
    let dag=SourceDag{ancestors:psets};let traversal=DagTraversalReference{reachability_service:&dag,relations_store:&s};let relay=657u64;let point=206u64;let mut w=b"KBSTOUT1".to_vec();
    // Actual original bounded BFS; even the complete source cannot supply
    // high320->relay657 at the allowed max-traversal budget.
    for high in [320u64,655,657]{let full=traversal.antipast(keys[high as usize],once(keys[relay as usize]),None).unwrap();let mut full:Vec<u64>=full.iter().map(|x|ix[x]).collect();full.sort_unstable();le(&mut w,high);le(&mut w,full.len()as u64);for j in &full{le(&mut w,*j)}
      match traversal.antipast(keys[high as usize],once(keys[relay as usize]),Some(256)){
        Ok(v)=>{let mut vv:Vec<u64>=v.iter().map(|x|ix[x]).collect();vv.sort_unstable();assert_eq!(vv,full);le(&mut w,0);le(&mut w,vv.len()as u64);le(&mut w,256)},
        Err(TraversalError::ReachedMaxTraversalAllowed(count,bound))=>{le(&mut w,1);le(&mut w,count);le(&mut w,bound)},
      }
    }
    let owners=vecn(&mut it,n);let trusted=vecn(&mut it,n);let seed:HashSet<Hash>=owners.iter().flat_map(|j|dag.ancestors[&keys[*j as usize]].iter().copied()).collect();assert_eq!(seed.len(),211);assert_eq!(trusted.len(),77);assert!(trusted.iter().all(|j|seed.contains(&keys[*j as usize])));
    let mut final_tips=HashMap::new();let mut partial_tips=HashMap::new();
    for high in [655u64,657]{
      let mut known=seed.clone();let mut tip=ranked(&s,keys[point as usize]);let mut changes=0;let mut commits=0;let mut overlap=0;
      let mut range:Vec<_>=dag.ancestors[&keys[high as usize]].difference(&dag.ancestors[&keys[point as usize]]).map(|x|ix[x]).collect();range.sort_unstable();let len=range.len();let mut anti:Vec<_>=dag.ancestors[&keys[relay as usize]].difference(&dag.ancestors[&keys[high as usize]]).map(|x|ix[x]).collect();anti.sort_unstable();range.extend(anti);
      let mut ledger=b"KBSTHDR1".to_vec();le(&mut ledger,high);le(&mut ledger,len as u64);
      for (i,j) in range.into_iter().enumerate(){let id=keys[j as usize];let old=tip.hash;let already=known.contains(&id);assert!(parents[j as usize].iter().all(|q|known.contains(&keys[*q as usize])));
        if already{assert!(trusted.contains(&j));overlap+=1}else{assert!(parents[j as usize].iter().any(|q|dag.is_dag_ancestor_of(keys[point as usize],keys[*q as usize])));known.insert(id);commits+=1;
          // Exact original commit_header condition, no fake DB write.
          if hst_condition(HstCtx{hash:id,pruning_point:keys[point as usize]},HstHeader{blue_work:s.get_blue_work(id).unwrap()},tip.clone(),s.clone()){tip=ranked(&s,id);changes+=1}
        }
        for v in [j,ix[&old],ix[&tip.hash],already as u64]{le(&mut ledger,v)}
        if i+1==len{partial_tips.insert(high,tip.hash);}
      }
      final_tips.insert(high,tip.hash);for v in [high,ix[&tip.hash],changes,commits,overlap]{le(&mut w,v)};std::fs::write(out.join(format!("ledger-{high}.bin")),ledger).unwrap();
    }
    let cases=num(&mut it);le(&mut w,cases);
    for i in 0..cases{let high=num(&mut it);let partial=num(&mut it);let sink=num(&mut it);let cutoff=num(&mut it);let proof=num(&mut it);let history=vecn(&mut it,n);assert!(high==655||high==657);assert!(cutoff<=206);assert!(partial<=1);
      let tip=if partial==1{partial_tips[&high]}else{final_tips[&high]};let local=(0..=cutoff).map(|j|ranked(&s,keys[j as usize])).max().unwrap().hash;
      let gate=checks(&s,&prune,keys[point as usize],tip,keys[sink as usize],cutoff as usize,local,keys[proof as usize],&ids(&history,&keys));
      for v in [i,high,partial,ix[&tip],sink,cutoff,ix[&local],proof,s.get_timestamp(tip).unwrap(),s.get_timestamp(local).unwrap(),gate]{le(&mut w,v)}
    }
    // Compile and run *the original* timestamp method with synthetic
    // isolated timestamps around its exact threshold and integer edge;
    // no consensus status or fake source identity is issued.
    let controls=num(&mut it);le(&mut w,controls);
    for _ in 0..controls{let old=num(&mut it);let new=num(&mut it);let c=Store::new();let h1=Hash([1;32]);let h2=Hash([2;32]);
      for(h,t)in[(h1,old),(h2,new)]{c.add(Header{hash:h,timestamp:t,bits:0,score:0,work:0u64.into(),daa:0,pruning_point:genesis,parents:vec![]},GhostdagData::default())}
      let current=ConsensusProxy{store:c.clone(),point:genesis,hst:ranked(&c,h1),history_idx:0,prune:prune.clone()};let staging=ConsensusProxy{hst:ranked(&c,h2),..current.clone()};let f=StageFlow{ctx:StageContext{local:current.clone()}};
      le(&mut w,old);le(&mut w,new);le(&mut w,once_ready(f.validate_staging_timestamps(&current,&staging)).is_ok()as u64);
    }
    assert!(it.next().is_none());std::fs::write(out.join("results.bin"),w).unwrap();println!("compiled original staging gates: {cases} archive cases, 3 actual antipast traversals, {controls} timestamp controls; no DB or status writes");
}
