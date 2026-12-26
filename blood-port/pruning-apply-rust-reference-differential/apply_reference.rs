// Additional original apply.rs test stage; in-memory semantic commits
// only. No current state, physical database, or UTXO/body execution.
use std::collections::hash_map::Entry::Vacant;
use binary_heap::BinaryHeapExtensions;
use processes::ghostdag::mergeset::unordered_mergeset_without_selected_parent;
#[derive(Clone)]pub struct Block{header:Arc<Header>,body_marker:bool}
impl Block{
 fn hash(&self)->Hash{self.header.hash}
 fn from_header_arc(h:Arc<Header>)->Self{Self{header:h,body_marker:false}}
 fn is_header_only(&self)->bool{!self.body_marker}
}
#[derive(Debug)]pub enum ProtocolError{Other(&'static str)}
include!("link_selected.rs");
impl ReachabilityService for DbReachabilityStore{
 fn try_is_chain_ancestor_of(&self,a:Hash,b:Hash)->Result<bool,StoreError>{self.chain(a,b)}
 fn try_is_dag_ancestor_of(&self,a:Hash,b:Hash)->Result<bool,StoreError>{self.ancestor(a,b)}
 fn is_dag_ancestor_of_any(&self,a:Hash,it:&mut impl Iterator<Item=Hash>)->bool{it.any(|b|self.is_dag_ancestor_of(a,b))}
 fn try_is_any_dag_ancestor(&self,it:&mut impl Iterator<Item=Hash>,b:Hash)->Result<bool,StoreError>{for a in it{if self.try_is_dag_ancestor_of(a,b)?{return Ok(true)}}Ok(false)}
 fn get_next_chain_ancestor(&self,d:Hash,a:Hash)->Hash{assert_ne!(d,a);let mut c=d;loop{let p=self.parent(c).unwrap();if p==a{return c};c=p}}
 fn get_chain_parent(&self,h:Hash)->Hash{self.parent(h).unwrap()}
 fn has_reachability_data(&self,h:Hash)->bool{self.has(h).unwrap()}
}
struct StagingReachabilityStore<'a>(std::sync::RwLockWriteGuard<'a,DbReachabilityStore>);
impl<'a> StagingReachabilityStore<'a>{fn new(g:std::sync::RwLockWriteGuard<'a,DbReachabilityStore>)->Self{Self(g)}fn commit(self,_:&mut WriteBatch)->StoreResult<std::sync::RwLockWriteGuard<'a,DbReachabilityStore>>{Ok(self.0)}}
impl Deref for StagingReachabilityStore<'_>{type Target=DbReachabilityStore;fn deref(&self)->&DbReachabilityStore{&self.0}}
impl DerefMut for StagingReachabilityStore<'_>{fn deref_mut(&mut self)->&mut DbReachabilityStore{&mut self.0}}
impl ReachabilityService for StagingReachabilityStore<'_>{
 fn try_is_chain_ancestor_of(&self,a:Hash,b:Hash)->Result<bool,StoreError>{self.0.chain(a,b)}
 fn try_is_dag_ancestor_of(&self,a:Hash,b:Hash)->Result<bool,StoreError>{self.0.ancestor(a,b)}
 fn is_dag_ancestor_of_any(&self,a:Hash,it:&mut impl Iterator<Item=Hash>)->bool{self.0.is_dag_ancestor_of_any(a,it)}
 fn try_is_any_dag_ancestor(&self,it:&mut impl Iterator<Item=Hash>,b:Hash)->Result<bool,StoreError>{self.0.try_is_any_dag_ancestor(it,b)}
 fn get_next_chain_ancestor(&self,d:Hash,a:Hash)->Hash{self.0.get_next_chain_ancestor(d,a)}
 fn get_chain_parent(&self,h:Hash)->Hash{self.0.get_chain_parent(h)}
 fn has_reachability_data(&self,h:Hash)->bool{self.0.has_reachability_data(h)}
}
struct StagingRelationsStore<'a>(&'a mut DbRelationsStore);
impl<'a> StagingRelationsStore<'a>{fn new(g:&'a mut DbRelationsStore)->Self{Self(g)}fn insert(&mut self,h:Hash,p:BlockHashes)->StoreResult<()>{self.0.insert(h,p)}fn commit(self,_:&mut WriteBatch)->StoreResult<()>{Ok(())}}
impl RelationsStoreReader for StagingRelationsStore<'_>{
 fn get_parents(&self,h:Hash)->StoreResult<BlockHashes>{self.0.get_parents(h)}
 fn get_children(&self,h:Hash)->StoreResult<ReadLock<BlockHashSet>>{self.0.get_children(h)}
 fn has(&self,h:Hash)->StoreResult<bool>{self.0.has(h)}
 fn counts(&self)->StoreResult<(usize,usize)>{self.0.counts()}
}
// Original apply method also writes these metadata values. We record
// them in memory and never create or activate an actual UTXO or disk state.
#[derive(Default)]struct VirtualState{parents:Vec<Hash>,ghostdag_data:GhostdagData}
struct VirtualStateStore(Option<Arc<VirtualState>>);impl VirtualStateStore{fn set(&mut self,s:Arc<VirtualState>)->StoreResult<()>{self.0=Some(s);Ok(())}}
struct VirtualStores{state:VirtualStateStore}
struct BodyTips(Vec<Hash>);impl BodyTips{fn init_batch(&mut self,_:&mut WriteBatch,p:&[Hash])->StoreResult<()>{self.0=p.to_vec();Ok(())}}
struct HeaderTip(Option<SortableBlock>);impl HeaderTip{fn set_batch(&mut self,_:&mut WriteBatch,p:SortableBlock)->StoreResult<()>{self.0=Some(p);Ok(())}}
struct SelectedChain(Vec<Hash>);impl SelectedChain{fn init_with_pruning_point(&mut self,_:&mut WriteBatch,p:Hash)->StoreResult<()>{self.0=vec![p];Ok(())}}
struct DepthRecorder(RwLock<BlockHashMap<(Hash,Hash)>>);impl DepthRecorder{fn insert_batch(&self,_:&mut WriteBatch,h:Hash,a:Hash,b:Hash)->StoreResult<()>{self.0.write().insert(h,(a,b));Ok(())}}
struct ApplyReference{
 db:Arc<DB>,max_block_level:u8,max_block_parents:u8,genesis_hash:Hash,finality_depth:u64,pruning_proof_m:u64,
 headers_store:Arc<DbHeadersStore>,ghostdag_store:Arc<DbGhostdagStore>,ghostdag_manager:GD,
 parents_manager:ParentsManager,reachability_store:Arc<RwLock<DbReachabilityStore>>,
 reachability_relations_store:RwLock<DbRelationsStore>,relations_store:RwLock<DbRelationsStore>,pruning_point_store:RwLock<PruningStore>,
 virtual_stores:RwLock<VirtualStores>,body_tips_store:RwLock<BodyTips>,headers_selected_tip_store:RwLock<HeaderTip>,selected_chain_store:RwLock<SelectedChain>,depth_store:DepthRecorder
}
impl ApplyReference{
 fn new(genesis:Hash)->Self{
  let db=Arc::new(DB);let cp=CachePolicy::Count(32);let hdr=Arc::new(DbHeadersStore::new(db.clone(),cp,cp));let gd=Arc::new(DbGhostdagStore::new(db.clone(),0,cp,cp));
  let mut rs=DbRelationsStore::new(db.clone(),0,cp,cp);rs.insert(ORIGIN,Arc::new(vec![])).unwrap();
  let mut rr=DbRelationsStore::new(db.clone(),0,cp,cp);rr.insert(ORIGIN,Arc::new(vec![])).unwrap();
  let reach=Arc::new(RwLock::new(DbReachabilityStore::empty()));reachability::init(&mut reach.write()).unwrap();
  let mgr=GD::new(genesis,20,gd.clone(),rs.clone(),hdr.clone(),MTReachabilityService::new(reach.clone()));gd.insert(ORIGIN,mgr.origin_ghostdag_data()).unwrap();
  Self{db,max_block_level:254,max_block_parents:81,genesis_hash:genesis,finality_depth:200,pruning_proof_m:16,headers_store:hdr,ghostdag_store:gd,ghostdag_manager:mgr,
   parents_manager:ParentsManager{genesis_hash:genesis},reachability_store:reach,reachability_relations_store:RwLock::new(rr),relations_store:RwLock::new(rs),
   pruning_point_store:RwLock::new(PruningStore(None)),virtual_stores:RwLock::new(VirtualStores{state:VirtualStateStore(None)}),body_tips_store:RwLock::new(BodyTips(vec![])),
   headers_selected_tip_store:RwLock::new(HeaderTip(None)),selected_chain_store:RwLock::new(SelectedChain(vec![])),depth_store:DepthRecorder(RwLock::new(HashMap::new()))}
 }

}
include!("apply_selected.rs");
fn same_gd(a:&GhostdagData,b:&GhostdagData)->bool{
 a.blue_score==b.blue_score&&a.blue_work==b.blue_work&&a.selected_parent==b.selected_parent&&a.mergeset_blues==b.mergeset_blues&&a.mergeset_reds==b.mergeset_reds&&a.blues_anticone_sizes==b.blues_anticone_sizes
}
fn record_gd(w:&mut Vec<u8>,g:&GhostdagData,ix:&BlockHashMap<u64>){
 le(w,ord(g.selected_parent,ix));list(w,g.mergeset_blues.iter().map(|h|ord(*h,ix)));list(w,g.mergeset_reds.iter().map(|h|ord(*h,ix)));
 let mut z:Vec<_>=g.blues_anticone_sizes.iter().map(|(h,n)|(ord(*h,ix),*n as u64)).collect();z.sort();le(w,z.len()as u64);for(h,n)in z{le(w,h);le(w,n)}
 le(w,g.blue_score);w.extend(g.blue_work.to_be_bytes());
}
fn apply_case(r:&TrustedReference,proof:PruningPointProof,point:Hash,relay:Hash,ix:&BlockHashMap<u64>,out:&mut Vec<u8>,hs:&[Arc<Header>]){
 let mut td=r.calculate_pruning_point_anticone_and_trusted_data(point,[relay].into_iter());
 // Exact archived V11 metadata chunk sequence was reverse original
 // source row order for the p206 observed and p602 reconstructed fixture.
 td.daa_window_blocks.sort_by_key(|h|Reverse(ix[&h.header.hash]));
 let tail:Vec<_>=td.header_only_chain_segment.iter().map(|h|r.headers_store.get_header(*h).unwrap()).collect();
 let entries:Vec<_>=td.anticone.iter().map(|h|TrustedDataEntry::new(Block{header:r.headers_store.get_header(*h).unwrap(),body_marker:true},vec![],vec![])).collect();
 let trusted=TrustedDataPackage::new(td.daa_window_blocks,vec![]).build_trusted_subdag(entries).unwrap();
 let trusted_ids:HashSet<_>=trusted.iter().map(|b|b.block.hash()).collect();assert_eq!(trusted.len(),trusted_ids.len());
 let mut trusted_header_map:BlockHashMap<Arc<Header>>=trusted.iter().map(|t|(t.block.hash(),t.block.header.clone())).collect();
 for h in &tail{trusted_header_map.entry(h.hash).or_insert_with(||h.clone());}
 let a=ApplyReference::new(r.genesis_hash);let pp=proof[0].last().unwrap();assert_eq!(pp.hash,point);
 let chain_map=a.verify_and_build_chain_segment_map(point,pp,&trusted_header_map,&tail).unwrap();
 // Structural original method only; never an authorized import. This
 // uses explicit body markers, no body execution or UTXO activation.
 a.apply_proof(proof.clone(),&trusted,&tail).unwrap();
 let desc=a.pruning_point_store.read().pruning_proof_descriptor().unwrap();assert!(desc.external&&desc.pruning_point==point);
 let original=PruningProofDescriptor::from_proof(&proof,point,true);assert_eq!((&desc.tips,&desc.roots,&desc.counts),(&original.tips,&original.roots,&original.counts));
 assert_eq!(a.body_tips_store.read().0,vec![point]);assert_eq!(a.selected_chain_store.read().0,vec![point]);assert_eq!(a.headers_selected_tip_store.read().0.as_ref().unwrap().hash,point);
 assert_eq!(a.depth_store.0.read()[&point],(ORIGIN,ORIGIN));let vs=a.virtual_stores.read();let v=vs.state.0.as_ref().unwrap();assert_eq!(v.parents,vec![point]);assert_eq!(v.ghostdag_data.selected_parent,point);drop(vs);
 let actual_reach=a.reachability_relations_store.read().0.read().inserted.clone();let actual_l0=a.relations_store.read().0.read().inserted.clone();
 assert_eq!(actual_reach[0],ORIGIN);assert_eq!(actual_l0[0],ORIGIN);
 let reach=&actual_reach[1..];let l0=&actual_l0[1..];
 // Audit original stable header-blue-work ordering with actual recorded
 // insertion order. Distinguish equal-work cross-overlaps from raw hash
 // sorting of the complete DAG's reachability heap.
 let mut expanded=proof.clone();let mut overlap=0u64;
 for b in &trusted{
  for l in 0..=b.block.header.measured_level as usize{
   if proof[l].iter().any(|h|h.hash==b.block.hash()){overlap+=1;continue}
   expanded[l].push(b.block.header.clone());
  }
 }
 for l in &mut expanded{l.sort_by_key(|h|h.blue_work)}
 assert_eq!(l0,expanded[0].iter().map(|h|h.hash).collect::<Vec<_>>());
 let mut sorted_hash=l0.to_vec();sorted_hash.sort_by_key(|h|(r.headers_store.get_header(*h).unwrap().blue_work,*h));
 let tie_order_diff=l0.iter().zip(sorted_hash.iter()).filter(|(x,y)|x!=y).count()as u64;
 let equal_pairs=l0.windows(2).filter(|w|r.headers_store.get_header(w[0]).unwrap().blue_work==r.headers_store.get_header(w[1]).unwrap().blue_work).count()as u64;
 let mut changed=0u64;let mut fallbacks=0u64;
 let mut level0=l0.to_vec();level0.sort_by_key(|h|ix[h]);
 for h in &level0{
  let got=a.ghostdag_store.get_data(*h).unwrap();
  if let Some(tb)=trusted.iter().find(|b|b.block.hash()==*h){
   let z:GhostdagData=tb.ghostdag.clone().into();assert!(same_gd(&got,&z));fallbacks+=(z.selected_parent==ORIGIN)as u64;
  }else{
   let p=a.relations_store.read().get_parents(*h).unwrap();let mut calculated=a.ghostdag_manager.ghostdag(&p);
   changed+=((calculated.blue_score,calculated.blue_work)!=(got.blue_score,got.blue_work))as u64;
   calculated.blue_score=got.blue_score;calculated.blue_work=got.blue_work;assert!(same_gd(&got,&calculated));
  }
  let h=r.headers_store.get_header(*h).unwrap();assert_eq!((got.blue_score,got.blue_work),(h.blue_score,h.blue_work));
 }
 for n in [ix[&point],ix[&relay],reach.len()as u64,l0.len()as u64,trusted.len()as u64,tail.len()as u64,chain_map.len()as u64,changed,fallbacks,overlap,equal_pairs,tie_order_diff]{le(out,n)}
 emit_hashes(out,l0,ix);
 // Actual original retained combined-level relation store and exact
 // reachability ancestor closure (source-row order for ancestry only).
 let s=a.reachability_store.read();
 for h in reach{
  le(out,ix[h]);let p=a.reachability_relations_store.read().get_parents(*h).unwrap();emit_hashes(out,&p,ix);
  le(out,chain_map.get(h).map(|p|ix[p]).unwrap_or(u64::MAX));le(out,ord(s.parent(*h).unwrap(),ix));
  let mut anc:Vec<_>=reach.iter().filter(|z|s.ancestor(**z,*h).unwrap()).map(|z|ix[z]).collect();anc.sort();list(out,anc);
 }
 drop(s);
 for h in &level0{le(out,ix[h]);let g=a.ghostdag_store.get_data(*h).unwrap();let p=a.relations_store.read().get_parents(*h).unwrap();emit_hashes(out,&p,ix);record_gd(out,&g,ix)}
 println!("original apply point={} reach={} level0={} trusted={} tail={} chain={} score overrides={} linked fallbacks={} overlap={} ties={} order_diff={}",ix[&point],reach.len(),l0.len(),trusted.len(),tail.len(),chain_map.len(),changed,fallbacks,overlap,equal_pairs,tie_order_diff);
 // Original exact structural negative controls, mutations are explicit
 // offline guards, canonical source headers are not claimed as changed.
 let new_a=||ApplyReference::new(r.genesis_hash);
 let mut missing=tail.clone();let omitted=missing.pop().unwrap();assert!(matches!(new_a().apply_proof(proof.clone(),&trusted,&missing),Err(PruningImportError::MissingPruningPointChainSegment(h)) if h==omitted.hash));out.push(1);
 let mut unexpected=tail.clone();unexpected.push(hs[ix[&relay]as usize].clone());assert!(matches!(new_a().apply_proof(proof.clone(),&trusted,&unexpected),Err(PruningImportError::UnexpectedPruningPointChainSegmentBlock(h)) if h==relay));out.push(1);
 let b=new_a();let mut wrong=chain_map.clone();wrong.insert(point,ORIGIN);assert!(matches!(b.populate_reachability_and_headers(&expanded,&tail,&wrong),Err(PruningImportError::TrustedBlockSelectedParentMissing(h,p)) if h==point&&p==ORIGIN));out.push(1);
 // Actual canonical young future descendant supplied to wrong trusted set.
 let future_hash=hs.iter().take(ix[&relay]as usize+1).find(|h|h.direct_parents().contains(&point)&&!trusted_ids.contains(&h.hash)).unwrap().hash;
 let mut future=trusted.clone();future.push(TrustedBlock::new(Block{header:r.headers_store.get_header(future_hash).unwrap(),body_marker:true},(&*r.ghostdag_store.get_data(future_hash).unwrap()).into()));
 assert!(matches!(new_a().apply_proof(proof.clone(),&future,&tail),Err(PruningImportError::TrustedBlockInPruningPointFuture(h,p)) if h==future_hash&&p==point));out.push(1);
 // Point206 has genuine anticone owners; p602 only point.
 if td.anticone.len()>1{let other=td.anticone[1];let mut no_body=trusted.clone();let b=no_body.iter_mut().find(|b|b.block.hash()==other).unwrap();b.block.body_marker=false;
  assert!(matches!(new_a().apply_proof(proof.clone(),&no_body,&tail),Err(PruningImportError::PruningPointAnticoneMissingBody(h)) if h==other));out.push(1);
  }else{out.push(0)}
 // Exact original protocol linking guards, independent of application.
 let td=r.calculate_pruning_point_anticone_and_trusted_data(point,[relay].into_iter());
 let mut without=td.daa_window_blocks;without.retain(|h|h.header.hash!=point);
 let entries=vec![TrustedDataEntry::new(Block{header:r.headers_store.get_header(point).unwrap(),body_marker:true},vec![],vec![])];
 assert!(matches!(TrustedDataPackage::new(without,vec![]).build_trusted_subdag(entries),Err(ProtocolError::Other("missing ghostdag data for some trusted entries"))));out.push(1);
 let td=r.calculate_pruning_point_anticone_and_trusted_data(point,[relay].into_iter());
 let mut bad=td.daa_window_blocks;bad.iter_mut().find(|h|h.header.hash==point).unwrap().ghostdag.selected_parent=point;
 let entries=vec![TrustedDataEntry::new(Block{header:r.headers_store.get_header(point).unwrap(),body_marker:true},vec![],vec![])];
 assert!(matches!(TrustedDataPackage::new(bad,vec![]).build_trusted_subdag(entries),Err(ProtocolError::Other("trusted GHOSTDAG selected parent does not have lower blue work"))));out.push(1);
 let refs=proof.iter().filter(|l|l.iter().any(|h|h.hash==omitted.hash)).count()as u64;le(out,ix[&omitted.hash]);le(out,refs);
}

fn main(){
 let args:Vec<_>=std::env::args().collect();assert_eq!(args.len(),3);let t=std::fs::read_to_string(&args[1]).unwrap();let out=Path::new(&args[2]);let mut it=t.split_whitespace();
 assert_eq!(it.next(),Some("KBTCIRS1"));let n=num(&mut it);assert_eq!(n,1053);
 let db=Arc::new(DB);let cp=CachePolicy::Count(32);let hdr=Arc::new(DbHeadersStore::new(db.clone(),cp,cp));let mut keys=Vec::new();let mut hs=Vec::new();
 for i in 0..n{
  let id=Hash(behex(it.next().unwrap()));keys.push(id);let score=num(&mut it);let work=Uint192::from_be_bytes(behex(it.next().unwrap()));let bits=num(&mut it)as u32;let ts=num(&mut it);let daa=num(&mut it);let level=num(&mut it)as u8;let point=num(&mut it);let count=num(&mut it);assert!(count<=255);
  let mut parents=Vec::new();for _ in 0..count{let p=vecn(&mut it,n);assert!(p.iter().all(|x|*x<i));parents.push(ids(&p,&keys))}
  let pp=if point==n{blockhash::NONE}else{keys[point as usize]};
  let h=Arc::new(Header{hash:id,blue_score:score,blue_work:work,bits,timestamp:ts,daa_score:daa,parents_by_level:ParentLevels(parents),measured_level:level,pruning_point:pp});
  hs.push(h)
 }
 assert!(it.next().is_none());let ix:BlockHashMap<u64>=keys.iter().copied().enumerate().map(|(i,h)|(h,i as u64)).collect();
 let genesis=keys[0];let gen_cfg=GenesisBlock{hash:genesis,bits:hs[0].bits,timestamp:hs[0].timestamp};
 let mut rs=DbRelationsStore::new(db.clone(),0,cp,cp);let reach_store=Arc::new(RwLock::new(DbReachabilityStore::empty()));reachability::init(&mut reach_store.write()).unwrap();
 let reach=MTReachabilityService::new(reach_store.clone());let gd=Arc::new(DbGhostdagStore::new(db.clone(),0,cp,cp));
 let mgr=GD::new(genesis,20,gd.clone(),rs.clone(),hdr.clone(),reach.clone());
 let dc=Cache::new();let pc=Cache::new();let max=Uint256::from_be_bytes({let mut v=[255;32];v[0]=127;v});
 let wm=WM::new(&gen_cfg,gd.clone(),hdr.clone(),hdr.clone(),Arc::new(dc.clone()),Arc::new(pc.clone()),max,1000,32,16,2,27,10);
 rs.insert(ORIGIN,Arc::new(vec![])).unwrap();gd.insert(ORIGIN,mgr.origin_ghostdag_data()).unwrap();
 hdr.insert(genesis,hs[0].clone(),hs[0].measured_level).unwrap();gd.insert(genesis,Arc::new(mgr.genesis_ghostdag_data())).unwrap();rs.insert(genesis,Arc::new(vec![ORIGIN])).unwrap();
 reachability::add_block(&mut reach_store.write(),genesis,ORIGIN,&mut [].into_iter()).unwrap();
 dc.insert(genesis,Arc::new(BlockWindowHeap::new()));pc.insert(genesis,Arc::new(BlockWindowHeap::new()));
 let r=TrustedReference{traversal_manager:Traversal{relations_store:rs.clone(),reachability_service:reach.clone()},ghostdag_manager:mgr.clone(),ghostdag_store:gd.clone(),window_manager:wm,
 headers_store:hdr.clone(),relations_store:RwLock::new(rs.clone()),reachability_service:reach.clone(),genesis_hash:genesis,ghostdag_k:20,finality_depth:200};

 let ppm=PruningProofManager{genesis_hash:genesis,max_block_level:254,pruning_proof_m:16,ghostdag_k:20,max_block_parents:81,skip_proof_of_work:true,
  pruning_point_store:RwLock::new(PruningStore(None)),headers_store:hdr.clone(),reachability_service:reach.clone(),parents_manager:ParentsManager{genesis_hash:genesis},is_consensus_exiting:Arc::new(AtomicBool::new(false))};
 let mut output=b"KBAPPLY1".to_vec();le(&mut output,2);
 for i in 1..n as usize{
  let h=hs[i].clone();let ps=h.direct_parents();assert!(!ps.is_empty());let g=Arc::new(mgr.ghostdag_with_checked_parents(ps).unwrap());
  assert_eq!((g.blue_score,g.blue_work,g.selected_parent),(h.blue_score,h.blue_work,ps[0]));
  let (dw,b,pmt,pw)=r.window_manager.run_row(&g).unwrap();assert_eq!((b,dw.daa_score),(h.bits,h.daa_score));assert!(pmt<h.timestamp);
  hdr.insert(h.hash,h.clone(),h.measured_level).unwrap();gd.insert(h.hash,g.clone()).unwrap();rs.insert(h.hash,Arc::new(ps.to_vec())).unwrap();
  let mut lm=g.unordered_mergeset_without_selected_parent();reachability::add_block(&mut reach_store.write(),h.hash,g.selected_parent,&mut lm).unwrap();
  dc.insert(h.hash,dw.window);pc.insert(h.hash,pw);
  if i==657||i==855||i==1052{let point=if i==657{206}else if i==855{402}else{602};
   let proof=ppm.build_pruning_point_proof(keys[point]);
   if i!=855{apply_case(&r,proof,keys[point],h.hash,&ix,&mut output,&hs)}
  }
 }
 synthetic_apply_controls(&hs[0],&mut output);
 std::fs::write(out.join("apply.bin"),output).unwrap();println!("original apply structural methods completed 2 actual archive points and 3 synthetic controls");
}

// Original upstream unit test topology, controlled synthetic header
// metadata only; no canonical identities/authority minted.
fn synthetic_apply_controls(template:&Arc<Header>,out:&mut Vec<u8>){
 let genesis=template.clone();let make=|id:u64,ps:Vec<Vec<Hash>>,score:u64,work:u64|{let mut h=(**template).clone();h.hash=id.into();h.parents_by_level=ParentLevels(ps);h.blue_score=score;h.blue_work=work.into();h.measured_level=0;Arc::new(h)};
 let a=make(1,vec![vec![genesis.hash]],1,1);let p=make(2,vec![vec![genesis.hash]],1,1);
 let b=make(3,vec![vec![p.hash],vec![a.hash]],2,2);let s=make(4,vec![vec![genesis.hash]],1,10);let pp=make(6,vec![vec![s.hash]],2,12);
 let trusted=TrustedBlock::new(Block::from_header_arc(pp.clone()),ExternalGhostdagData{blue_score:pp.blue_score,blue_work:pp.blue_work,selected_parent:ORIGIN,mergeset_blues:vec![],mergeset_reds:vec![],blues_anticone_sizes:HashMap::new()});
 let segment=vec![s.clone(),genesis.clone()];let proof=|h:Arc<Header>|{let mut v=vec![vec![genesis.clone()];255];v[0]=vec![genesis.clone(),a.clone(),p.clone(),b.clone(),s.clone(),h,pp.clone()];v};
 let related=make(5,vec![vec![s.hash,b.hash,a.hash]],3,11);
 assert!(matches!(ApplyReference::new(genesis.hash).apply_proof(proof(related.clone()),std::slice::from_ref(&trusted),&segment),Err(PruningImportError::PruningProofInvalidParentsRelation(h,p1,p2,0)) if h==related.hash&&p1==b.hash&&p2==a.hash));out.push(1);
 let duplicate=make(7,vec![vec![s.hash,s.hash]],3,11);
 assert!(matches!(ApplyReference::new(genesis.hash).apply_proof(proof(duplicate.clone()),std::slice::from_ref(&trusted),&segment),Err(PruningImportError::PruningProofInvalidParentsRelation(h,p1,p2,0)) if h==duplicate.hash&&p1==s.hash&&p2==s.hash));out.push(1);
 let valid=make(8,vec![vec![s.hash,b.hash]],3,11);
 assert!(ApplyReference::new(genesis.hash).apply_proof(proof(valid),std::slice::from_ref(&trusted),&segment).is_ok());out.push(1);
}
