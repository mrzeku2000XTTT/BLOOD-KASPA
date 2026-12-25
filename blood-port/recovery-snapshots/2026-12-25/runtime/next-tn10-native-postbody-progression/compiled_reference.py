"""Compile exact pinned SyncManager missing-body method and orphan-root
parent predicate with small deterministic local store doubles. No new RPC,
no fabricated reference-node IBD run. Actual daemon exchange is separate."""
import argparse,hashlib,json,re,subprocess
from pathlib import Path
PIN='2607c4629fe3eddad4e957247c6955358fc96e04'
PINS={'consensus/src/processes/sync/mod.rs':'6fd4c4e8ff27381ffcf31dc93523443f9ab25d57b4e397fe297fa7b9b79c31fc',
'protocol/flows/src/flowcontext/orphans.rs':'8fb11806456db54e6605d48ee07f0d0926ab3d101c2eed56a843cde8925eeb72',
'protocol/flows/src/ibd/flow.rs':'c04e5ea78cb883f2b0b17ed9edf21a412efca6d161dfade41b7023001d0e7fc7',
'consensus/core/src/blockstatus.rs':'2d46d1d123bad0ebaf5c6881f95e778a56ca453e38129651ab30210bb564de73'}
sha=lambda x:hashlib.sha256(x).hexdigest()
def read_git(repo,n):
 v=subprocess.check_output(['git','-C',str(repo),'show',PIN+':'+n]);assert sha(v)==PINS[n];return v.decode()
def exact_fn(s,start):
 begin=s.index(start);first=s.index('{',begin);bal=1
 for i in range(first+1,len(s)):
  bal+=(s[i]=='{')-(s[i]=='}')
  if not bal:return s[begin:i+1]
 raise AssertionError('missing closing brace')
def run(repo,rust,w,receipt):
 w.mkdir()
 sync,orph,flow,status=[read_git(repo,n)for n in PINS]
 f=exact_fn(sync,'pub fn get_missing_block_body_hashes(')
 assert 'if !self.reachability_service.is_chain_ancestor_of(pp, high)'in f and 'return Ok(vec![]);'in f
 predicate='self.orphans.contains_key(&parent)\n                    || consensus.async_get_block_status(parent).await.is_none_or(|status| status.is_header_only())'
 assert orph.count(predicate)==1
 seq=['self.sync_missing_block_bodies(&session, negotiation_output.syncer_virtual_selected_parent).await?;', 'self.sync_missing_block_bodies(&session, relay_block.hash()).await?;', 'let (queued_hashes, virtual_processing_tasks) = self.ctx.revalidate_orphans(&session).await;']
 assert all(flow.count(x)==1 for x in seq) and [flow.index(x)for x in seq]==sorted(flow.index(x)for x in seq)
 assert 'if hashes.is_empty() {\n            return Ok(());\n        }'in flow
 st=exact_fn(status,'pub enum BlockStatus {')+'\n'+exact_fn(status,'impl BlockStatus {')
 source='''#![allow(dead_code)]
use std::{collections::{HashMap,HashSet},future::Future,task::{Context,Poll,Waker}};
type Hash=u8;
#[derive(Clone,Copy,Debug,Eq,PartialEq)]
'''+st+'''
#[derive(Debug,Eq,PartialEq)] enum SyncManagerError{PruningPointNotInChain(Hash,Hash)}
type SyncManagerResult<T>=Result<T,SyncManagerError>;
struct PruningStore(Hash);
impl PruningStore{fn read(&self)->&Self{self} fn pruning_point(&self)->Result<Hash,()>{Ok(self.0)}}
struct StatusStore(HashMap<Hash,BlockStatus>);
impl StatusStore{fn read(&self)->&Self{self} fn get(&self,h:Hash)->Result<BlockStatus,()>{self.0.get(&h).copied().ok_or(())}}
struct Reach(Vec<Hash>);
impl Reach{
 fn is_chain_ancestor_of(&self,low:Hash,high:Hash)->bool{let a=self.0.iter().position(|&x|x==low);let b=self.0.iter().position(|&x|x==high);a.zip(b).is_some_and(|(a,b)|a<=b)}
 fn forward_chain_iterator(&self,low:Hash,high:Hash,_inclusive:bool)->std::vec::IntoIter<Hash>{let a=self.0.iter().position(|&x|x==low).unwrap();let b=self.0.iter().position(|&x|x==high).unwrap();self.0[a..=b].to_vec().into_iter()}
 fn backward_chain_iterator(&self,high:Hash,low:Hash,inclusive:bool)->std::vec::IntoIter<Hash>{let mut a=self.forward_chain_iterator(low,high,inclusive).collect::<Vec<_>>();a.reverse();a.into_iter()}
}
trait Pairs:Iterator<Item=Hash>+Sized{fn tuple_windows(self)->std::vec::IntoIter<(Hash,Hash)>{self.collect::<Vec<_>>().windows(2).map(|x|(x[0],x[1])).collect::<Vec<_>>().into_iter()}}
impl<I:Iterator<Item=Hash>> Pairs for I{}
struct SyncManager{pruning_point_store:PruningStore,reachability_service:Reach,statuses_store:StatusStore}
impl SyncManager{fn antipast_hashes_between(&self,low:Hash,high:Hash,_limit:Option<usize>)->SyncManagerResult<(Vec<Hash>,())>{Ok((self.reachability_service.forward_chain_iterator(low,high,true).skip(1).collect(),()))}
'''+f+'''
}
struct Consensus(StatusStore);
impl Consensus{async fn async_get_block_status(&self,p:Hash)->Option<BlockStatus>{self.0.get(p).ok()}}
struct Orphans{orphans:HashMap<Hash,()>}
impl Orphans{async fn root_parent_blocked(&self,consensus:&Consensus,parent:Hash)->bool{
'''+predicate+'''
}}
fn ready<F:Future>(f:F)->F::Output{let mut f=std::pin::pin!(f);let mut c=Context::from_waker(Waker::noop());match f.as_mut().poll(&mut c){Poll::Ready(x)=>x,Poll::Pending=>panic!("store double should be immediately ready")}}
fn main(){
 use BlockStatus::*;
 let known=SyncManager{pruning_point_store:PruningStore(1),reachability_service:Reach(vec![1]),statuses_store:StatusStore(HashMap::from([(1,StatusUTXOValid)]))};
 assert_eq!(known.get_missing_block_body_hashes(1),Ok(vec![]));println!("genesis_equal:empty");
 assert_eq!(known.get_missing_block_body_hashes(99),Err(SyncManagerError::PruningPointNotInChain(1,99)));println!("unknown_target:PruningPointNotInChain");
 let chain=SyncManager{pruning_point_store:PruningStore(1),reachability_service:Reach(vec![1,2]),statuses_store:StatusStore(HashMap::from([(1,StatusUTXOValid),(2,StatusHeaderOnly)]))};
 assert_eq!(chain.get_missing_block_body_hashes(2),Ok(vec![2]));println!("known_header_only:one_missing");
 let c=Consensus(StatusStore(HashMap::from([(1,StatusUTXOValid),(2,StatusHeaderOnly),(3,StatusUTXOPendingVerification),(4,StatusDisqualifiedFromChain)])));
 let empty=Orphans{orphans:HashMap::new()};
 for (id,blocked,name) in [(99,true,"unknown_parent"),(1,false,"genesis_body_parent"),(2,true,"header_only_parent"),(3,false,"pending_body_parent"),(4,false,"disqualified_body_parent")]{assert_eq!(ready(empty.root_parent_blocked(&c,id)),blocked);println!("{name}:{}",if blocked{"blocked"}else{"parent_gate_open"});}
 let queued=Orphans{orphans:HashMap::from([(1,())])};assert!(ready(queued.root_parent_blocked(&c,1)));println!("parent_in_orphan_queue:blocked");
}
'''
 p=w/'oracle.rs';p.write_text(source);exe=w/'oracle'
 subprocess.run([str(rust),'--edition=2024','-O',str(p),'-o',str(exe)],check=True)
 results=subprocess.check_output([str(exe)],text=True).splitlines();assert len(results)==9
 out={'officialCommit':PIN,'sourcePins':PINS,'exactMissingBodyMethodSha256':sha(f.encode()),'exactOrphanParentPredicateSha256':sha(predicate.encode()),'compiledFixtureSourceSha256':sha(p.read_bytes()),'fixtureBinarySha256':sha(exe.read_bytes()),'rustVersion':subprocess.check_output([str(rust),'--version'],text=True).strip(),'cases':results,'fixtureStoresOnly':True,'referenceDaemonInternalIbdNotInvoked':True}
 receipt.write_text(json.dumps(out,indent=2)+'\n');print('\n'.join(results))
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for k in ('repo','rust','work','receipt'):p.add_argument(k,type=Path)
 a=p.parse_args();run(a.repo,a.rust,a.work,a.receipt)
