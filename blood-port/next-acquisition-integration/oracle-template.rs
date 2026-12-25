// Test harness only. The production negotiation body is inserted from pinned Rust source.
#[allow(dead_code)]
mod oracle {
use std::{collections::VecDeque, future::Future, task::{Context, Poll, Waker}, time::Duration};
type Hash=u64;
const DEFAULT_TIMEOUT:Duration=Duration::from_secs(120);
enum BlockStatus{StatusInvalid,Body}
enum ProtocolError{Other(&'static str),OtherOwned(String),Need(Option<Hash>,Option<Hash>)}
struct ChainNegotiationOutput{syncer_virtual_selected_parent:Hash,highest_known_syncer_chain_hash:Option<Hash>,syncer_pruning_point:Hash}
struct ConsensusProxy;
impl ConsensusProxy{async fn async_get_block_status(&self,h:Hash)->Option<BlockStatus>{(h==1).then_some(BlockStatus::Body)}}
struct Config; impl Config{fn bps(&self)->i32{10}}
struct Ctx{config:Config}
struct IbdFlow{router:u64,ctx:Ctx,frames:VecDeque<Vec<Hash>>}
macro_rules! debug {($($t:tt)*)=>{}}
macro_rules! warn {($($t:tt)*)=>{}}
impl IbdFlow{
async fn get_syncer_chain_block_locator(&mut self,l:Option<Hash>,h:Option<Hash>,_:Duration)->Result<Vec<Hash>,ProtocolError>{
 let v=self.frames.pop_front().ok_or(ProtocolError::Need(l,h))?;
 if v.len()>64{return Err(ProtocolError::Other("fixture transport bound"))} Ok(v)
}
__UPSTREAM_FUNCTION__
}
pub fn run()->String{
 let mut f=IbdFlow{router:0,ctx:Ctx{config:Config},frames:std::env::args().skip(1).map(|arg|{
 if arg=="empty"{vec![]}else{arg.split(',').map(|t|t.parse::<u64>().unwrap()).collect()}
 }).collect()};
 let mut fut=Box::pin(f.negotiate_missing_syncer_chain_segment(&ConsensusProxy));
 let pole=fut.as_mut().poll(&mut Context::from_waker(Waker::noop()));
 match pole{
 Poll::Ready(Ok(q))=>match q.highest_known_syncer_chain_hash{Some(n)=>format!("negotiated {n}"),None=>"no-shared".into()},
 Poll::Ready(Err(ProtocolError::Need(Some(l),Some(h))))=>format!("needs-zoom {l} {h}"),
 Poll::Ready(Err(ProtocolError::Need(None,None)))=>"needs-full-restart".into(),
 Poll::Ready(Err(_))=>"reject".into(),_=>panic!("fixture transport must resolve synchronously")
 }
}
}
fn main(){println!("{}",oracle::run());}
