// Offline shim to execute the pinned Rust no-shared decision branch verbatim.
#![allow(dead_code)]
use std::{future::Future,task::{Context,Poll,Waker},sync::atomic::{AtomicU64,Ordering}};
#[derive(Clone)] struct Header {blue_score:u64,blue_work:[u8;24],timestamp:u64,daa_score:u64}
struct ConsensusProxy {genesis:Header}
struct Score {daa_score:u64}
#[derive(Debug)] enum ProtocolError{Other(&'static str)}
#[derive(Debug)] enum IbdType{DownloadHeadersProof}
impl ConsensusProxy{
 async fn async_get_header(&self,_:u8)->Result<Header,ProtocolError>{Ok(self.genesis.clone())}
 async fn async_get_headers_selected_tip(&self)->u8{0}
 async fn async_creation_timestamp(&self)->u64{0}
 async fn async_finality_point(&self)->u8{0}
 async fn async_get_sink_daa_score_timestamp(&self)->Score{Score{daa_score:self.genesis.daa_score}}
}
struct Config{depth:u64,finality:u64,target:u64}
impl Config{fn pruning_depth(&self)->u64{self.depth} fn finality_duration_in_milliseconds(&self)->u64{self.finality} fn target_time_per_block(&self)->u64{self.target}}
struct Ctx{config:Config}
struct Flow{ctx:Ctx}
static CLOCK:AtomicU64=AtomicU64::new(0);
fn unix_now()->u64{CLOCK.load(Ordering::Relaxed)}
impl Flow{
 async fn decision(&self,consensus:&ConsensusProxy,relay_header:&Header)->Result<IbdType,ProtocolError>{
 __BODY__
 }
}
fn main(){
 let a:Vec<String>=std::env::args().skip(1).collect();
 let num=|i:usize|a[i].parse::<u64>().unwrap();
 let mut work=[0u8;24];for i in 0..24{work[i]=u8::from_str_radix(&a[1][i*2..i*2+2],16).unwrap()}
 let relay=Header{blue_score:num(0),blue_work:work,timestamp:0,daa_score:0};
 let local=ConsensusProxy{genesis:Header{blue_score:0,blue_work:[0;24],timestamp:num(2),daa_score:0}};
 CLOCK.store(num(3),Ordering::Relaxed);
 let f=Flow{ctx:Ctx{config:Config{depth:1080000,finality:43200000,target:100}}};
 let mut x=Box::pin(f.decision(&local,&relay));
 match x.as_mut().poll(&mut Context::from_waker(Waker::noop())){
  Poll::Ready(Ok(_))=>println!("request"),Poll::Ready(Err(ProtocolError::Other(v)))=>println!("reject:{v}"),
  _=>panic!("inert fixture service should resolve synchronously")
 }
}
