// Exact extracted original geometry-only post-PoW checks. Median timestamp,
// indirect parents and PoW itself deliberately NOT part of this adapter.
struct Header{blue_score:u64,blue_work:BlueWorkType}
struct HeaderProcessingContext{g:GhostdagData,pruning_point:Hash,merge_depth_root:Option<Hash>,finality_point:Option<Hash>}
impl HeaderProcessingContext{fn ghostdag_data(&self)->&GhostdagData{&self.g}}
#[derive(Debug)]enum RuleError{UnexpectedHeaderBlueScore(u64,u64),UnexpectedHeaderBlueWork(BlueWorkType,BlueWorkType),MergeSetTooBig(u64,u64),ViolatingBoundedMergeDepth}
type BlockProcessResult<T>=Result<T,RuleError>;
struct HeaderProcessor<'a>{depth_manager:&'a Depth,reachability_service:&'a MTReachabilityService<Store>,mergeset_size_limit:u64}
include!("geometry_selected.rs");
impl VirtualReference<'_>{pub fn geometry(&self,g:&GhostdagData,point:Hash,budget:u64,mode:u64)->u64{
 let mut ctx=HeaderProcessingContext{g:g.clone(),pruning_point:point,merge_depth_root:None,finality_point:None};let h=Header{blue_score:g.blue_score+u64::from(mode==1),blue_work:g.blue_work+u64::from(mode==2).into()};let x=HeaderProcessor{depth_manager:&self.depth_manager,reachability_service:&self.reachability_service,mergeset_size_limit:budget};let r=x.check_blue_score(&mut ctx,&h).and_then(|_|x.check_blue_work(&mut ctx,&h)).and_then(|_|x.check_mergeset_size_limit(&mut ctx)).and_then(|_|x.check_bounded_merge_depth(&mut ctx));match r{Ok(())=>{let(m,f)=self.roots(g,point);assert_eq!(ctx.merge_depth_root,Some(m));assert_eq!(ctx.finality_point,Some(f));0},Err(e)=>{assert_eq!(ctx.merge_depth_root,None);assert_eq!(ctx.finality_point,None);match e{RuleError::UnexpectedHeaderBlueScore(..)=>1,RuleError::UnexpectedHeaderBlueWork(..)=>2,RuleError::MergeSetTooBig(..)=>3,RuleError::ViolatingBoundedMergeDepth=>4}}}}
 pub fn filter(&self,p:Vec<Hash>,point:Hash)->(Vec<Hash>,GhostdagData){self.remove_bounded_merge_breaking_parents(p,point)}
 pub fn set_model_disqualified(&mut self,x:HashSet<Hash>){self.model_disqualified=x;}}
