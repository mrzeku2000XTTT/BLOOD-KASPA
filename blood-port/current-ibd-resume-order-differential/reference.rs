// Actual original top-level IBD control-flow methods, deterministic ready
// async semantic callbacks; no socket, consensus DB, or runtime status.
#![allow(dead_code,unused_variables,unused_imports)]
use std::{collections::HashMap,cell::{Cell,RefCell},rc::Rc,fmt,future::{Future,Ready,ready},task::{Context,Poll,Waker}};
#[derive(Clone,Copy,Eq,PartialEq,Hash,Debug)]struct Hash(u64);
impl fmt::Display for Hash{fn fmt(&self,f:&mut fmt::Formatter<'_>)->fmt::Result{write!(f,"{}",self.0)}}
#[derive(Clone)]struct Header{hash:Hash,blue_score:u64,blue_work:[u8;24],daa_score:u64,timestamp:u64}
#[derive(Clone)]struct Block{header:Header}
impl Block{fn hash(&self)->Hash{self.header.hash}}
#[derive(Debug)]enum ProtocolError{Other(&'static str),OtherOwned(String),PruningProofRequiresV11}
impl fmt::Display for ProtocolError{fn fmt(&self,f:&mut fmt::Formatter<'_>)->fmt::Result{write!(f,"{self:?}")}}
macro_rules! info{($($x:tt)*)=>{}}
macro_rules! warn{($($x:tt)*)=>{}}
include!("status.rs");
include!("ibd_type.rs");
include!("negotiation.rs");
#[derive(Clone,Copy)]struct Config{pruning:u64,finality:u64,block_time:u64}
impl Config{fn pruning_depth(&self)->u64{self.pruning}fn finality_duration_in_milliseconds(&self)->u64{self.finality}fn target_time_per_block(&self)->u64{self.block_time}}
thread_local!{static NOW:Cell<u64>=const{Cell::new(0)};}
fn unix_now()->u64{NOW.with(Cell::get)}
#[derive(Debug)]struct StoreError;
struct FlagItem<T>(Option<T>);impl<T:Clone> FlagItem<T>{fn read(&self)->Result<T,StoreError>{self.0.clone().ok_or(StoreError)}}
trait Optional<T>{fn optional(self)->Result<Option<T>,StoreError>;}impl<T> Optional<T> for Result<T,StoreError>{fn optional(self)->Result<Option<T>,StoreError>{Ok(self.ok())}}
struct PruningMetaStores{utxoset_stable_flag_access:FlagItem<bool>,smt_stable_flag_access:FlagItem<bool>,body_missing_anticone_blocks:FlagItem<Vec<Hash>>}
include!("meta.rs");
#[derive(Clone)]struct Scenario{
 name:u64,headers:HashMap<Hash,Header>,parent:HashMap<Hash,Hash>,known:Option<Hash>,local_pp:Hash,peer_pp:Hash,sink:Hash,peer_sink:Hash,relay:Hash,hst:Hash,fp:Hash,history:Vec<Hash>,
 flags:[u64;3],body_status:u64,target_status:u64,protocol11:bool,now:u64,created:u64,config:Config,fail:u64,orphan_fail:bool,wrong_stage_point:bool
}
struct Model{c:Scenario,events:Vec<u64>,point:Hash,staged:Hash,utxo:bool,smt:bool,anticone:bool,body_calls:u64}
#[derive(Clone)]struct Shared(Rc<RefCell<Model>>);
impl Shared{
 fn mark(&self,x:u64){self.0.borrow_mut().events.push(x)}
 fn event(&self,x:u64)->Result<(),ProtocolError>{self.mark(x);if self.0.borrow().c.fail==x{Err(ProtocolError::Other("modeled callback failure"))}else{Ok(())}}
}
#[derive(Clone)]struct ConsensusProxy{a:Shared,stage:bool}
struct SinkDaa{daa_score:u64}
fn status(n:u64)->Option<BlockStatus>{match n{0=>None,1=>Some(BlockStatus::StatusInvalid),2=>Some(BlockStatus::StatusHeaderOnly),3=>Some(BlockStatus::StatusUTXOValid),4=>Some(BlockStatus::StatusUTXOPendingVerification),5=>Some(BlockStatus::StatusDisqualifiedFromChain),_=>panic!()}}
impl ConsensusProxy{
 async fn async_pruning_point(&self)->Hash{let s=self.a.0.borrow();if self.stage{s.staged}else{s.point}}
 async fn async_get_sink(&self)->Hash{self.a.0.borrow().c.sink}
 async fn async_is_chain_ancestor_of(&self,a:Hash,b:Hash)->Result<bool,ProtocolError>{
  let s=self.a.0.borrow();let mut x=b;for _ in 0..=s.c.parent.len(){if x==a{return Ok(true)};let Some(p)=s.c.parent.get(&x)else{return Ok(false)};x=*p}Ok(false)
 }
 async fn async_get_n_last_pruning_points(&self,n:usize)->Vec<Hash>{self.a.0.borrow().c.history.iter().rev().take(n).copied().collect()}
 async fn async_is_pruning_utxoset_stable(&self)->bool{self.a.0.borrow().utxo}
 async fn async_is_pruning_point_anticone_fully_synced(&self)->bool{self.a.0.borrow().anticone}
 async fn async_is_pruning_smt_stable(&self)->bool{self.a.0.borrow().smt}
 async fn async_get_block_status(&self,h:Hash)->Option<BlockStatus>{let c=&self.a.0.borrow().c;if h==c.peer_pp{status(c.body_status)}else if h==c.peer_sink{status(c.target_status)}else{None}}
 async fn async_get_header(&self,h:Hash)->Result<Header,ProtocolError>{self.a.0.borrow().c.headers.get(&h).cloned().ok_or(ProtocolError::Other("missing header"))}
 async fn async_get_headers_selected_tip(&self)->Hash{self.a.0.borrow().c.hst}
 async fn async_creation_timestamp(&self)->u64{self.a.0.borrow().c.created}
 async fn async_finality_point(&self)->Hash{self.a.0.borrow().c.fp}
 async fn async_get_sink_daa_score_timestamp(&self)->SinkDaa{let s=self.a.0.borrow();SinkDaa{daa_score:s.c.headers[&s.c.sink].daa_score}}
 async fn async_intrusive_pruning_point_update(&self,p:Hash,_:Hash)->Result<(),ProtocolError>{self.a.event(46)?;let mut s=self.a.0.borrow_mut();s.point=p;s.utxo=false;s.smt=false;s.anticone=false;Ok(())}
 async fn async_validate_pruning_points(&self,_:Hash)->Result<(),ProtocolError>{self.a.event(42)}
 async fn async_clear_pruning_utxo_set(&self){self.a.mark(21);self.a.0.borrow_mut().utxo=false;}
 async fn async_set_pruning_utxoset_stable(&self){self.a.mark(23);self.a.0.borrow_mut().utxo=true;}
 async fn async_get_body_missing_anticone(&self)->Vec<Hash>{if self.a.0.borrow().anticone{vec![]}else{vec![self.a.0.borrow().point]}}
 async fn async_clear_body_missing_anticone_set(&self){self.a.mark(11);self.a.0.borrow_mut().anticone=true;}
}
#[derive(Clone)]struct Handle{a:Shared,stage:bool}
impl Handle{async fn session(&self)->ConsensusProxy{ConsensusProxy{a:self.a.clone(),stage:self.stage}}}
#[derive(Clone)]struct StagingConsensus{a:Shared}
impl StagingConsensus{
 async fn session(&self)->ConsensusProxy{ConsensusProxy{a:self.a.clone(),stage:true}}
 fn commit(self){self.a.mark(44);let mut s=self.a.0.borrow_mut();s.point=s.staged;s.utxo=false;s.smt=false;s.anticone=true;}
 fn cancel(self){self.a.mark(45)}
}
#[derive(Clone)]struct Manager(Shared);
impl Manager{fn new_staging_consensus(&self)->StagingConsensus{self.0.mark(40);StagingConsensus{a:self.0.clone()}}fn invoke_consensus_reset_handlers(&self){self.0.mark(24)}}
struct Ctx{a:Shared,config:Config,consensus_manager:Manager}
impl Ctx{
 fn consensus(&self)->Handle{Handle{a:self.a.clone(),stage:false}}
 fn on_pruning_point_utxoset_override(&self){self.a.mark(25)}
 async fn revalidate_orphans(&self,_:&ConsensusProxy)->(Vec<Hash>,Vec<Ready<Result<(),ProtocolError>>>){
  self.a.mark(60);let bad=self.a.0.borrow().c.orphan_fail;(vec![Hash(9001),Hash(9002)],vec![ready(Ok(())),ready(if bad{Err(ProtocolError::Other("modeled orphan fail"))}else{Ok(())})])
 }
}
async fn spawn_blocking<F:FnOnce()->T,T>(f:F)->Result<T,()>{Ok(f())}
async fn join_all<T,F:Future<Output=T>>(jobs:Vec<F>)->Vec<T>{let mut v=vec![];for j in jobs{v.push(j.await)}v}
struct IbdFlow{ctx:Ctx,router:&'static str,use_ibd_chunks:bool}
impl IbdFlow{
 async fn negotiate_missing_syncer_chain_segment(&mut self,_:&ConsensusProxy)->Result<ChainNegotiationOutput,ProtocolError>{
  self.ctx.a.event(1)?;let s=self.ctx.a.0.borrow();Ok(ChainNegotiationOutput{syncer_virtual_selected_parent:s.c.peer_sink,highest_known_syncer_chain_hash:s.c.known,syncer_pruning_point:s.c.peer_pp})
 }
 // Header chunk/validation worker and antipast callback are modeled
 // exact success/failure boundaries; original status tail below is real.
 async fn sync_headers(&mut self,c:&ConsensusProxy,high:Hash,_low:Hash,relay:&Block)->Result<(),ProtocolError>{self.ctx.a.event(30)?;self.header_status_tail(c,high,relay).await}
 async fn sync_missing_relay_past_headers(&mut self,_:&ConsensusProxy,_:Hash,_:Hash)->Result<(),ProtocolError>{self.ctx.a.event(32)}
 async fn sync_and_validate_pruning_proof(&mut self,_:&ConsensusProxy,_:&Block)->Result<Hash,ProtocolError>{self.ctx.a.event(41)?;let mut s=self.ctx.a.0.borrow_mut();let p=s.c.peer_pp;s.staged=if s.c.wrong_stage_point{s.c.local_pp}else{p};Ok(p)}
 async fn validate_staging_timestamps(&mut self,_:&ConsensusProxy,_:&ConsensusProxy)->Result<(),ProtocolError>{self.ctx.a.event(43)}
 async fn sync_missing_trusted_bodies_no_headers(&mut self,_:&ConsensusProxy,_:Vec<Hash>)->Result<(),ProtocolError>{self.ctx.a.event(10)}
 async fn sync_new_smt_state(&mut self,_:&ConsensusProxy,_:Hash)->Result<(),ProtocolError>{self.ctx.a.event(20)?;self.ctx.a.0.borrow_mut().smt=true;Ok(())}
 async fn sync_pruning_point_utxoset(&mut self,_:&ConsensusProxy,_:Hash)->Result<(),ProtocolError>{self.ctx.a.event(22)}
 async fn sync_missing_block_bodies(&mut self,_:&ConsensusProxy,_:Hash)->Result<(),ProtocolError>{
  let t={let mut s=self.ctx.a.0.borrow_mut();let t=50+s.body_calls;s.body_calls+=1;t};self.ctx.a.event(t)
 }
}
include!("workflow.rs");
fn block_on<T>(f:impl Future<Output=T>)->T{let mut f=std::pin::pin!(f);let mut c=Context::from_waker(Waker::noop());match f.as_mut().poll(&mut c){Poll::Ready(x)=>x,Poll::Pending=>panic!("ready-only model")}}
fn flags(v:[u64;3])->PruningMetaStores{
 let fl=|x|FlagItem(if x==2{None}else{Some(x==1)});
 PruningMetaStores{utxoset_stable_flag_access:fl(v[0]),smt_stable_flag_access:fl(v[1]),body_missing_anticone_blocks:FlagItem(if v[2]==2{None}else if v[2]==1{Some(vec![])}else{Some(vec![Hash(0)])})}
}
fn model(c:Scenario)->IbdFlow{let f=flags(c.flags);let config=c.config;let a=Shared(Rc::new(RefCell::new(Model{point:c.local_pp,staged:c.local_pp,utxo:f.pruning_utxoset_stable_flag(),smt:f.pruning_smt_stable_flag(),anticone:f.is_anticone_fully_synced(),c,events:vec![],body_calls:0})));IbdFlow{ctx:Ctx{a:a.clone(),config,consensus_manager:Manager(a)},router:"offline-model",use_ibd_chunks:false}}
fn class(r:Result<IbdType,ProtocolError>)->u64{match r{Ok(IbdType::Sync{..})=>0,Ok(IbdType::DownloadHeadersProof)=>1,Ok(IbdType::PruningCatchUp{..})=>2,Err(ProtocolError::Other(x))=>if x.contains("recognized"){3}else if x.contains("lags behind"){4}else if x.contains("finality conflict"){5}else if x.contains("local consensus appears"){6}else if x.contains("local DAA progress"){7}else{8},Err(_)=>9}}
fn nw(i:&mut std::str::SplitWhitespace<'_>)->u64{i.next().unwrap().parse().unwrap()}
fn hx(s:&str)->Vec<u8>{(0..s.len()/2).map(|i|u8::from_str_radix(&s[2*i..2*i+2],16).unwrap()).collect()}
fn le(b:&mut Vec<u8>,x:u64){b.extend(x.to_le_bytes())}
fn main(){
 let a:Vec<_>=std::env::args().collect();let text=std::fs::read_to_string(&a[1]).unwrap();let mut i=text.split_whitespace();assert_eq!(i.next(),Some("KBIBDR01"));
 let n=nw(&mut i);let mut headers=HashMap::new();let mut parent=HashMap::new();for _ in 0..n{let j=Hash(nw(&mut i));let p=nw(&mut i);let score=nw(&mut i);let w:[u8;24]=hx(i.next().unwrap()).try_into().unwrap();let daa=nw(&mut i);let ts=nw(&mut i);headers.insert(j,Header{hash:j,blue_score:score,blue_work:w,daa_score:daa,timestamp:ts});if p!=65535{parent.insert(j,Hash(p));}}
 let count=nw(&mut i);let mut out=b"KBIBDO01".to_vec();le(&mut out,count);
 for _ in 0..count{
  let name=nw(&mut i);let k=nw(&mut i);let known=if k==65535{None}else{Some(Hash(k))};
  let local_pp=Hash(nw(&mut i));let peer_pp=Hash(nw(&mut i));let sink=Hash(nw(&mut i));let peer_sink=Hash(nw(&mut i));let relay=Hash(nw(&mut i));let hst=Hash(nw(&mut i));let fp=Hash(nw(&mut i));
  let n=nw(&mut i);let history=(0..n).map(|_|Hash(nw(&mut i))).collect();
  let flags=[nw(&mut i),nw(&mut i),nw(&mut i)];let body_status=nw(&mut i);let target_status=nw(&mut i);let protocol11=nw(&mut i)!=0;let now=nw(&mut i);let created=nw(&mut i);let config=Config{pruning:nw(&mut i),finality:nw(&mut i),block_time:nw(&mut i)};let fail=nw(&mut i);let orphan_fail=nw(&mut i)!=0;let wrong_stage_point=nw(&mut i)!=0;
  let c=Scenario{name,headers:headers.clone(),parent:parent.clone(),known,local_pp,peer_pp,sink,peer_sink,relay,hst,fp,history,flags,body_status,target_status,protocol11,now,created,config,fail,orphan_fail,wrong_stage_point};NOW.with(|x|x.set(c.now));let f=self::flags(c.flags);let transitional=f.is_in_transitional_ibd_state();let mut flow=model(c.clone());flow.use_ibd_chunks=c.protocol11;
  let session=block_on(flow.ctx.consensus().session());let branch=class(block_on(flow.determine_ibd_type(&session,&headers[&relay],known,peer_pp)));
  let r=block_on(flow.ibd(Block{header:headers[&relay].clone()}));let s=flow.ctx.a.0.borrow();
  for x in [name,branch,transitional as u64,r.is_ok()as u64,s.point.0,s.utxo as u64,s.smt as u64,s.anticone as u64,s.events.len()as u64]{le(&mut out,x)}for x in &s.events{le(&mut out,*x)}
 }
 assert!(i.next().is_none());std::fs::write(&a[2],out).unwrap();
}
