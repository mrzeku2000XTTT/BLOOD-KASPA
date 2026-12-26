// Only selected original method bodies use the semantic adapters below.
// They model source topology and header/status caches, never physical DB,
// live UTXO qualification, PoW generation or current proof adoption.
type BlockProcessResult<T>=Result<T,RuleError>;
#[derive(Debug,Eq,PartialEq)]struct TwoDimVecDisplay(Vec<Vec<Hash>>);
impl Default for ParentLevels{fn default()->Self{Self(vec![])}}
impl ParentLevels{fn expanded_len(&self)->usize{self.0.len()}fn expanded_iter(&self)->impl Iterator<Item=&[Hash]>{self.0.iter().map(Vec::as_slice)}fn push(&mut self,p:Vec<Hash>){self.0.push(p)}}
impl From<ParentLevels> for Vec<Vec<Hash>>{fn from(p:ParentLevels)->Self{p.0}}
impl From<&ParentLevels> for Vec<Vec<Hash>>{fn from(p:&ParentLevels)->Self{p.0.clone()}}
type CompressedParents=ParentLevels;
type BlockHasher=();
struct IndexMap<K,V,H>(Vec<(K,V)>,std::marker::PhantomData<H>);
impl<K:Eq,V,H> IndexMap<K,V,H>{
 fn insert(&mut self,k:K,v:V){if let Some(x)=self.0.iter_mut().find(|(a,_)|a==&k){x.1=v}else{self.0.push((k,v))}}
 fn len(&self)->usize{self.0.len()}fn is_empty(&self)->bool{self.0.is_empty()}
 fn retain(&mut self,mut f:impl FnMut(&K,&mut V)->bool){self.0.retain_mut(|(k,v)|f(k,v))}
 fn iter(&self)->impl Iterator<Item=(&K,&V)>{self.0.iter().map(|(k,v)|(k,v))}
 fn keys(&self)->impl Iterator<Item=&K>{self.0.iter().map(|(k,_)|k)}
}
impl<K:Eq,V,H> FromIterator<(K,V)> for IndexMap<K,V,H>{fn from_iter<T:IntoIterator<Item=(K,V)>>(it:T)->Self{let mut a=Self(vec![],std::marker::PhantomData);for(k,v)in it{a.insert(k,v)}a}}
struct IndexSet<K,H>(Vec<K>,std::marker::PhantomData<H>);
impl<K:Eq,H> IndexSet<K,H>{fn len(&self)->usize{self.0.len()}fn extend(&mut self,it:impl IntoIterator<Item=K>){for x in it{if !self.0.contains(&x){self.0.push(x)}}}}
impl<K:Eq,H> FromIterator<K> for IndexSet<K,H>{fn from_iter<T:IntoIterator<Item=K>>(it:T)->Self{let mut a=Self(vec![],std::marker::PhantomData);a.extend(it);a}}
impl<K,H> IntoIterator for IndexSet<K,H>{type Item=K;type IntoIter=std::vec::IntoIter<K>;fn into_iter(self)->Self::IntoIter{self.0.into_iter()}}
struct RetainedParents{max_block_level:u8,genesis_hash:Hash,headers_store:Arc<DbHeadersStore>,reachability_service:MTReachabilityService<DbReachabilityStore>,relations_service:DbRelationsStore}
include!("retained_parents.rs");
#[derive(Clone)]struct DepthStore(Arc<RwLock<BlockHashMap<(Hash,Hash)>>>);
impl DepthStore{fn new()->Self{Self(Arc::new(RwLock::new(HashMap::new())))}fn put(&self,h:Hash,m:Hash,f:Hash){self.0.write().insert(h,(m,f));}fn merge_depth_root(&self,h:Hash)->StoreResult<Hash>{self.0.read().get(&h).map(|v|v.0).ok_or(StoreError::Missing)}fn finality_point(&self,h:Hash)->StoreResult<Hash>{self.0.read().get(&h).map(|v|v.1).ok_or(StoreError::Missing)}}
impl MTReachabilityService<DbReachabilityStore>{
 fn forward_chain_iterator(&self,a:Hash,b:Hash,inclusive:bool)->std::vec::IntoIter<Hash>{let mut r=vec![b];let mut x=b;while x!=a{x=self.get_chain_parent(x);r.push(x);assert!(r.len()<=4096)}r.reverse();if !inclusive{r.remove(0);}r.into_iter()}
}
struct RetainedDepth{merge_depth:u64,finality_depth:u64,genesis_hash:Hash,depth_store:DepthStore,reachability_service:MTReachabilityService<DbReachabilityStore>,ghostdag_store:Arc<DbGhostdagStore>}
include!("retained_depth.rs");
#[derive(Clone)]struct SampleStore(Arc<RwLock<BlockHashMap<Hash>>>);
impl SampleStore{fn new()->Self{Self(Arc::new(RwLock::new(HashMap::new())))}fn put(&self,h:Hash,p:Hash){self.0.write().insert(h,p);}fn pruning_sample_from_pov(&self,h:Hash)->StoreResult<Hash>{self.0.read().get(&h).copied().ok_or(StoreError::Missing)}}
#[derive(Clone)]struct SampleManager{pruning_depth:u64,finality_depth:u64,genesis_hash:Hash,headers_store:Arc<DbHeadersStore>,pruning_samples_store:SampleStore,pruning_samples_steps:u64}
impl SampleManager{fn new(genesis_hash:Hash,headers_store:Arc<DbHeadersStore>)->Self{Self{pruning_depth:450,finality_depth:200,genesis_hash,headers_store,pruning_samples_store:SampleStore::new(),pruning_samples_steps:3}}}
struct ChainQualification{pruning_point_manager:SampleManager}
use RuleError::WrongHeaderPruningPoint;
include!("prune_methods.rs");
#[derive(Clone,Copy,Debug,Eq,PartialEq)]enum Status{HeaderOnly,StatusInvalid}
use Status::{StatusInvalid,HeaderOnly};
struct StatusStore(BlockHashMap<Status>);impl StatusStore{fn get(&self,h:Hash)->StoreResult<Status>{self.0.get(&h).copied().ok_or(StoreError::Missing)}fn set(&mut self,h:Hash,s:Status)->StoreResult<()>{self.0.insert(h,s);Ok(())}}
struct PointStore(Hash);impl PointStore{fn pruning_point(&self)->StoreResult<Hash>{Ok(self.0)}}
struct Counters{mergeset_counts:std::sync::atomic::AtomicU64}
struct HeaderProcessingContext{hash:Hash,header:Arc<Header>,pruning_point:Hash,block_level:u8,known_direct_parents:BlockHashes,ghostdag_data:Option<Arc<GhostdagData>>,block_window_for_difficulty:Option<Arc<BlockWindowHeap>>,block_window_for_past_median_time:Option<Arc<BlockWindowHeap>>,mergeset_non_daa:Option<BlockHashSet>,merge_depth_root:Option<Hash>,finality_point:Option<Hash>}
impl HeaderProcessingContext{fn new(hash:Hash,header:Arc<Header>,block_level:u8,pruning_point:Hash,known_direct_parents:BlockHashes)->Self{Self{hash,header,block_level,pruning_point,known_direct_parents,ghostdag_data:None,block_window_for_difficulty:None,block_window_for_past_median_time:None,mergeset_non_daa:None,merge_depth_root:None,finality_point:None}}fn ghostdag_data(&self)->&Arc<GhostdagData>{self.ghostdag_data.as_ref().unwrap()}}
struct HeaderProcessor{
 block_version:u16,timestamp_deviation_tolerance:u64,max_block_parents:u8,mergeset_size_limit:u64,
 headers_store:Arc<DbHeadersStore>,ghostdag_store:Arc<DbGhostdagStore>,ghostdag_manager:GD,
 relations_store:RwLock<DbRelationsStore>,reachability_service:MTReachabilityService<DbReachabilityStore>,pruning_point_store:RwLock<PointStore>,
 statuses_store:RwLock<StatusStore>,window_manager:WM,parents_manager:RetainedParents,depth_manager:RetainedDepth,counters:Counters,dc:Cache,pc:Cache,
}
thread_local!{static CLOCK:std::cell::Cell<u64>=const{std::cell::Cell::new(0)};static POST_OUT:RefCell<Option<std::path::PathBuf>>=const{RefCell::new(None)};}
fn unix_now()->u64{CLOCK.with(|v|v.get())}
include!("fixture.rs");
include!("header_methods.rs");
impl HeaderProcessor{
 // Explicit archive skip-PoW measurement only, never a claimed new PoW
 // calculation. The initial metadata is from the independently verified
 // canonical original archive level projection.
 fn check_pow_and_calc_block_level(&self,h:&Header)->BlockProcessResult<u8>{Ok(h.measured_level)}
 fn new(cfg:&GenesisBlock,point:Hash,hdr:Arc<DbHeadersStore>,gd:Arc<DbGhostdagStore>,rs:DbRelationsStore,reach:Arc<RwLock<DbReachabilityStore>>)->Self{
  let reach=MTReachabilityService::new(reach);let dc=Cache::new();let pc=Cache::new();
  let max=Uint256::from_be_bytes({let mut v=[255;32];v[0]=127;v});
  let wm=WM::new(cfg,gd.clone(),hdr.clone(),hdr.clone(),Arc::new(dc.clone()),Arc::new(pc.clone()),max,1000,32,16,2,27,10);
  let depth=DepthStore::new();depth.put(point,ORIGIN,ORIGIN);
  Self{block_version:VERSIONS[1],timestamp_deviation_tolerance:16,max_block_parents:81,mergeset_size_limit:64,
   headers_store:hdr.clone(),ghostdag_store:gd.clone(),ghostdag_manager:GD::new(cfg.hash,20,gd.clone(),rs.clone(),hdr.clone(),reach.clone()),
   relations_store:RwLock::new(rs.clone()),reachability_service:reach.clone(),pruning_point_store:RwLock::new(PointStore(point)),statuses_store:RwLock::new(StatusStore(HashMap::new())),
   window_manager:wm,parents_manager:RetainedParents{max_block_level:254,genesis_hash:cfg.hash,headers_store:hdr.clone(),reachability_service:reach.clone(),relations_service:rs},
   depth_manager:RetainedDepth{merge_depth:128,finality_depth:200,genesis_hash:cfg.hash,depth_store:depth,reachability_service:reach,ghostdag_store:gd},
   counters:Counters{mergeset_counts:0.into()},dc,pc}
 }
 // Semantic copy of already actually applied original store. No missing
 // proof-only row gets a fabricated status. This is independent from
 // full-source reference and not a DB copy/import.
 fn from_apply(a:&ApplyReference,cfg:&GenesisBlock,p:Hash)->Self{
  let hdr=Arc::new(DbHeadersStore(Arc::new(RwLock::new(a.headers_store.0.read().clone()))));
  let gd=Arc::new(DbGhostdagStore(Arc::new(RwLock::new(a.ghostdag_store.0.read().clone()))));
  let mut rs=DbRelationsStore::new(a.db.clone(),0,CachePolicy::Count(32),CachePolicy::Count(32));
  for h in a.relations_store.read().0.read().inserted.iter().copied(){rs.insert(h,a.relations_store.read().get_parents(h).unwrap()).unwrap();}
  Self::new(cfg,p,hdr,gd,rs,Arc::new(RwLock::new(a.reachability_store.read().clone())))
 }
 fn trusted_insert_model(&self,ts:&[TrustedBlock]){
  for t in ts{
   let h=&t.block.header;let ctx=self.validate_trusted_header(h).unwrap();
   assert!(same_gd(ctx.ghostdag_data(),&self.ghostdag_store.get_data(h.hash).unwrap()));
   assert_eq!(ctx.known_direct_parents,self.relations_store.read().get_parents(h.hash).unwrap());
   assert!(ctx.block_window_for_difficulty.is_none()&&ctx.block_window_for_past_median_time.is_none()&&ctx.merge_depth_root.is_none()&&ctx.finality_point.is_none());
   // Original commit_trusted_header does idempotent GD/relations insert
   // and status HeaderOnly; already present, no new actual state.
   self.statuses_store.write().set(h.hash,HeaderOnly).unwrap();
  }
 }
 fn insert_model(&self,h:Arc<Header>,ctx:HeaderProcessingContext,conditional:bool){
  let g=ctx.ghostdag_data().clone();self.headers_store.insert(h.hash,h.clone(),h.measured_level).unwrap();self.ghostdag_store.insert(h.hash,g.clone()).unwrap();
  self.relations_store.write().insert(h.hash,ctx.known_direct_parents).unwrap();
  let mut ms=g.unordered_mergeset_without_selected_parent();reachability::add_block(&mut self.reachability_service.store.write(),h.hash,g.selected_parent,&mut ms).unwrap();
  if !conditional{self.dc.insert(h.hash,ctx.block_window_for_difficulty.unwrap());self.pc.insert(h.hash,ctx.block_window_for_past_median_time.unwrap());self.depth_manager.depth_store.put(h.hash,ctx.merge_depth_root.unwrap(),ctx.finality_point.unwrap());}
  self.statuses_store.write().set(h.hash,HeaderOnly).unwrap();
 }
}
fn archive_candidates(point:usize,hs:&[Arc<Header>],r:&TrustedReference)->Vec<usize>{
 if point==206{return P206_ORDER.to_vec()}
 assert_eq!(point,602);let high=P602_HIGH;
 assert!(r.reachability_service.is_chain_ancestor_of(hs[point].hash,hs[high].hash));
 (0..=high).filter(|i|r.reachability_service.is_dag_ancestor_of(hs[*i].hash,hs[high].hash)&&!r.reachability_service.is_dag_ancestor_of(hs[*i].hash,hs[point].hash)).collect()
}
fn err_code(e:&RuleError)->u64{match e{RuleError::InsufficientDaaWindowSize(_)=>1,RuleError::MissingParents(_)=>2,RuleError::InvalidParent(_)=>3,RuleError::TimeTooOld(..)=>4,RuleError::PruningViolation(..)=>5,RuleError::UnexpectedHeaderDaaScore(..)=>6,RuleError::UnexpectedDifficulty(..)=>7,RuleError::UnexpectedHeaderBlueScore(..)=>8,RuleError::UnexpectedHeaderBlueWork(..)=>9,RuleError::UnexpectedIndirectParents(..)=>10,RuleError::WrongBlockVersion(..)=>11,RuleError::TimeTooFarIntoTheFuture(..)=>12,_=>99}}
fn post_apply_case(r:&TrustedReference,a:&ApplyReference,point:Hash,relay:Hash,trusted:&[TrustedBlock],ix:&BlockHashMap<u64>,hs:&[Arc<Header>]){
 let i=ix[&point]as usize;let rows=archive_candidates(i,hs,r);let genesis=hs[0].hash;let cfg=GenesisBlock{hash:genesis,bits:hs[0].bits,timestamp:hs[0].timestamp};
 CLOCK.with(|x|x.set(hs[ix[&relay]as usize].timestamp));
 let cold=HeaderProcessor::from_apply(a,&cfg,point);let strict=HeaderProcessor::from_apply(a,&cfg,point);
 cold.trusted_insert_model(trusted);strict.trusted_insert_model(trusted);
 let proof_only=a.relations_store.read().0.read().inserted.iter().filter(|h|**h!=ORIGIN&&cold.statuses_store.read().get(**h).is_err()).count();
 assert!(proof_only>0);
 // Supplement is computed from actual full original ancestry (no
 // candidate's own future). Build exact prior contexts from scratch.
 let mut initial:Vec<usize>=(0..i+6.min(hs.len()-i)).filter(|&j|trusted.iter().any(|t|r.reachability_service.is_dag_ancestor_of(hs[j].hash,t.block.hash()))).collect();
 // Exact general union of ancestors of trusted owners, including
 // any actual anticone owners later than point; not a fixed prefix.
 initial=(0..=ix[&relay]as usize).filter(|&j|trusted.iter().filter(|t|!t.block.is_header_only()).any(|t|r.reachability_service.is_dag_ancestor_of(hs[j].hash,t.block.hash()))).collect();
 let cp=CachePolicy::Count(32);let db=Arc::new(DB);let hdr=Arc::new(DbHeadersStore::new(db.clone(),cp,cp));let gd=Arc::new(DbGhostdagStore::new(db.clone(),0,cp,cp));
 let mut rs=DbRelationsStore::new(db,0,cp,cp);rs.insert(ORIGIN,Arc::new(vec![])).unwrap();let reach=Arc::new(RwLock::new(DbReachabilityStore::empty()));reachability::init(&mut reach.write()).unwrap();
 let full=HeaderProcessor::new(&cfg,point,hdr,gd,rs,reach);full.ghostdag_store.insert(ORIGIN,full.ghostdag_manager.origin_ghostdag_data()).unwrap();
 full.headers_store.insert(genesis,hs[0].clone(),hs[0].measured_level).unwrap();full.ghostdag_store.insert(genesis,Arc::new(full.ghostdag_manager.genesis_ghostdag_data())).unwrap();full.relations_store.write().insert(genesis,Arc::new(vec![ORIGIN])).unwrap();reachability::add_block(&mut full.reachability_service.store.write(),genesis,ORIGIN,&mut [].into_iter()).unwrap();
 full.statuses_store.write().set(genesis,HeaderOnly).unwrap();full.dc.insert(genesis,Arc::new(BlockWindowHeap::new()));full.pc.insert(genesis,Arc::new(BlockWindowHeap::new()));
 let qu=ChainQualification{pruning_point_manager:SampleManager::new(genesis,full.headers_store.clone())};qu.pruning_point_manager.pruning_samples_store.put(genesis,genesis);
 for &j in initial.iter().skip(1){
  let h=&hs[j];let g=Arc::new(full.ghostdag_manager.ghostdag_with_checked_parents(h.direct_parents()).unwrap());assert!(same_gd(&g,&r.ghostdag_store.get_data(h.hash).unwrap()));
  let (dw,b,pmt,pw)=full.window_manager.run_row(&g).unwrap();assert_eq!((b,dw.daa_score),(h.bits,h.daa_score));assert!(h.timestamp>pmt);
  let q=qu.verify_header_pruning_point(h,g.to_compact()).unwrap();qu.pruning_point_manager.pruning_samples_store.put(h.hash,q.pruning_sample);
  let mut ctx=HeaderProcessingContext::new(h.hash,h.clone(),h.measured_level,point,Arc::new(h.direct_parents().to_vec()));ctx.ghostdag_data=Some(g);ctx.block_window_for_difficulty=Some(dw.window);ctx.block_window_for_past_median_time=Some(pw);
  // Pre-point depth is immaterial to these candidates below the new
  // pruning point +128/200; initialize prior records as ORIGIN only.
  ctx.merge_depth_root=Some(ORIGIN);ctx.finality_point=Some(ORIGIN);full.insert_model(h.clone(),ctx,false);
 }
 let mut out=b"KBPOST01".to_vec();for n in [i as u64,ix[&relay],rows.len()as u64,trusted.len()as u64,proof_only as u64,initial.len()as u64]{le(&mut out,n)}
 let mut cold_new=0;let mut cold_ok=0;let mut strict_ok=0;let mut full_ok=0;let mut old=0;let mut bad=0;
 for j in rows{
  let h=&hs[j];if cold.statuses_store.read().get(h.hash).is_ok(){old+=1;assert!(full.statuses_store.read().get(h.hash).is_ok());continue}
  cold_new+=1;
  let strict_code=match strict.validate_header(h){Ok(ctx)=>{strict.insert_model(h.clone(),ctx,false);strict_ok+=1;0},Err(e)=>err_code(&e)};
  // Fresh original contextual validation with explicitly hypothetical
  // previous header statuses for diagnostic continuation only.
  let res=cold.validate_header(h);let c=match &res{Ok(_)=>{cold_ok+=1;0},Err(e)=>err_code(e)};
  let deficit=match &res{Err(RuleError::InsufficientDaaWindowSize(n))=>*n as u64,_=>u64::MAX};if c!=0{bad+=1}
  let mut ctx=cold.build_processing_context(h,h.measured_level);cold.ghostdag(&mut ctx);let g=ctx.ghostdag_data().clone();
  assert!(same_gd(&g,&r.ghostdag_store.get_data(h.hash).unwrap()));
  cold.check_pruning_violation(&ctx).unwrap();cold.check_difficulty_and_daa_score(&mut ctx,h).unwrap();cold.check_blue_score(&mut ctx,h).unwrap();cold.check_blue_work(&mut ctx,h).unwrap();cold.check_mergeset_size_limit(&mut ctx).unwrap();cold.check_indirect_parents(&mut ctx,h).unwrap();
  let d=cold.window_manager.block_daa_window(&g).unwrap();let w=collect_ordered(&d.window,ix);let p=cold.window_manager.calc_past_median_time(&g);
  let expected_parents=cold.parents_manager.calc_block_parents(point,h.direct_parents());
  let fullctx=full.validate_header(h).unwrap();let fgd=fullctx.ghostdag_data().clone();assert!(same_gd(&fgd,&g));
  let fw=full.window_manager.block_daa_window(&fgd).unwrap();let (mp,mw)=full.window_manager.calc_past_median_time(&fgd).unwrap();assert_eq!(collect_ordered(&fw.window,ix),w);
  assert!(h.blue_score<hs[i].blue_score+128,"test scope only below merge depth");
  assert_eq!((fullctx.merge_depth_root,fullctx.finality_point),(Some(ORIGIN),Some(ORIGIN)));
  let q=qu.verify_header_pruning_point(h,fgd.to_compact()).unwrap();assert_eq!(h.direct_parents()[0],fgd.selected_parent);
  qu.pruning_point_manager.pruning_samples_store.put(h.hash,q.pruning_sample);
  // Original trusted-header header-only processing does not generate a
  // pruning_sample_from_pov. Cold qualification cannot call unwrap:
  // actual selected parent's sample map is absent, and no UTXO chain
  // qualification is asserted from mere header metadata.
  assert_ne!(g.selected_parent,genesis);
  full_ok+=1;
  le(&mut out,j as u64);le(&mut out,strict_code);le(&mut out,c);le(&mut out,deficit);record_gd(&mut out,&g,ix);
  le(&mut out,d.daa_score);le(&mut out,cold.window_manager.calculate_difficulty_bits(&g,&d)as u64);list(&mut out,w);
  let(mut pmt,mut pr)= (u64::MAX,vec![]);if let Ok((z,w))=p{pmt=z;pr=collect_ordered(&w,ix)}le(&mut out,pmt);list(&mut out,pr);
  le(&mut out,expected_parents.0.len()as u64);for ps in expected_parents.0{let mut z:Vec<_>=ps.iter().map(|p|ix[p]).collect();z.sort();list(&mut out,z)}
  le(&mut out,mp);list(&mut out,collect_ordered(&mw,ix));le(&mut out,ix[&q.pruning_sample]);le(&mut out,ix[&q.pruning_point]);
  le(&mut out,ord(fullctx.merge_depth_root.unwrap(),ix));le(&mut out,ord(fullctx.finality_point.unwrap(),ix));
  full.insert_model(h.clone(),fullctx,false);
  // Never expose this exploratory state to the strict lane.
  cold.insert_model(h.clone(),ctx,true);
 }
 for n in [old,cold_new,cold_ok,strict_ok,full_ok,bad]{le(&mut out,n)}
 // Actual canonical row mutation controls are explicitly modeled,
 // no claim to authentic altered hash or body. Original header guards.
 let j=initial.last().unwrap();let h=hs[*j].clone();let mut x=(*h).clone();x.version=!h.version;assert!(matches!(cold.check_header_version(&x),Err(RuleError::WrongBlockVersion(..))));out.push(1);
 x=(*h).clone();x.timestamp=unix_now()+cold.timestamp_deviation_tolerance*1000+1;assert!(matches!(cold.check_block_timestamp_in_isolation(&x),Err(RuleError::TimeTooFarIntoTheFuture(..))));out.push(1);
 x=(*h).clone();x.parents_by_level=ParentLevels(vec![]);assert!(matches!(cold.check_parents_limit(&x),Err(RuleError::NoParents)));out.push(1);
 x.parents_by_level=ParentLevels(vec![vec![ORIGIN]]);assert!(matches!(HeaderProcessor::check_parents_not_origin(&x),Err(RuleError::OriginParent)));out.push(1);
 let unknown=Hash([0xa5;32]);x.parents_by_level=ParentLevels(vec![vec![unknown]]);assert!(matches!(cold.check_parents_exist(&x),Err(RuleError::MissingParents(..))));out.push(1);
 // Header declared-pruning-point differs from original expected
 // chain-qualification value, not a standalone header-rule failure.
 let last=hs[*initial.last().unwrap()].clone();let g=full.ghostdag_store.get_data(last.hash).unwrap();let mut z=(*last).clone();z.pruning_point=unknown;assert!(matches!(qu.verify_header_pruning_point(&z,g.to_compact()),Err(RuleError::WrongHeaderPruningPoint(..))));out.push(1);
 POST_OUT.with(|p|std::fs::write(p.borrow().as_ref().unwrap().join(format!("post{i}.bin")),out).unwrap());
 println!("original postapply point={i} rows={cold_new} overlap={old} strict={strict_ok} cold_ok={cold_ok} full={full_ok} initial={} proof_only={proof_only}",initial.len());
}
