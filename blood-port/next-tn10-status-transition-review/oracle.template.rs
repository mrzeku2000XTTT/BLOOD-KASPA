use std::{sync::{Arc,atomic::{AtomicU64,Ordering}},cell::RefCell,collections::HashMap,io::{self,BufRead},fmt};
use std::ops::Deref;
type Hash=[u8;32];
/*STATUS*/
use BlockStatus::{StatusHeaderOnly,StatusInvalid,StatusDisqualifiedFromChain,StatusUTXOValid,StatusUTXOPendingVerification};
#[derive(Clone,Debug)] enum RuleError{KnownInvalid,Isolation,ParentRelations,PrePow,PostPow,BadMerkleRoot((),()),MissingParents(()),PrunedBlock,Other}
type BlockProcessResult<T>=Result<T,RuleError>;
fn err(e:&RuleError)->u8{match e{RuleError::KnownInvalid=>1,RuleError::Isolation=>2,RuleError::ParentRelations=>3,RuleError::PrePow=>4,RuleError::PostPow=>5,RuleError::BadMerkleRoot(_,_)=>6,RuleError::MissingParents(_)=>7,RuleError::PrunedBlock=>8,RuleError::Other=>9}}
fn status(n:u8)->Option<BlockStatus>{match n{0=>None,1=>Some(StatusInvalid),2=>Some(StatusUTXOValid),3=>Some(StatusUTXOPendingVerification),4=>Some(StatusDisqualifiedFromChain),5=>Some(StatusHeaderOnly),_=>panic!()}}
fn num(s:Option<BlockStatus>)->u8{match s{None=>0,Some(StatusInvalid)=>1,Some(StatusUTXOValid)=>2,Some(StatusUTXOPendingVerification)=>3,Some(StatusDisqualifiedFromChain)=>4,Some(StatusHeaderOnly)=>5}}
fn hash(s:&str)->Hash{let mut h=[0;32];for i in 0..32{h[i]=u8::from_str_radix(&s[i*2..i*2+2],16).unwrap()}h}
#[derive(Default)] struct StatusCell{rows:RefCell<HashMap<Hash,BlockStatus>>,writes:RefCell<Vec<Hash>>}
struct Lookup(Option<BlockStatus>);
impl Lookup{fn optional(self)->Result<Option<BlockStatus>,()> {Ok(self.0)} fn unwrap(self)->BlockStatus{self.0.unwrap()}}
impl StatusCell {
 fn get(&self,id:Hash)->Lookup{Lookup(self.rows.borrow().get(&id).copied())}
 fn read(&self)->&Self{self}fn write(&self)->&Self{self}fn upgradable_read(&self)->&Self{self}
 fn set(&self,id:Hash,s:BlockStatus)->Result<(),()>{self.rows.borrow_mut().insert(id,s);self.writes.borrow_mut().push(id);Ok(())}
 fn insert(&self,id:Hash,s:Option<BlockStatus>){if let Some(s)=s{self.rows.borrow_mut().insert(id,s);}}
}
struct RwLockUpgradableReadGuard;impl RwLockUpgradableReadGuard{fn upgrade(s:&StatusCell)->&StatusCell{s}}
struct PruningLock;impl PruningLock{fn blocking_read(&self){}}
#[derive(Clone)]struct Header{hash:Hash,parents:Vec<Hash>,daa_score:u64,blue_score:u64}
impl Header{fn direct_parents(&self)->&[Hash]{&self.parents}}
#[derive(Clone)]struct Block{header:Arc<Header>,transactions:Arc<Vec<u64>>}
impl Block{fn hash(&self)->Hash{self.header.hash}}
enum BlockTask{Ordinary{block:Block},Trusted{block:Block}}
impl BlockTask{fn block(&self)->&Block{match self{Self::Ordinary{block}|Self::Trusted{block}=>block}}}
struct HeaderProcessingContext{hash:Hash}
#[derive(Default)]struct Counters{header_counts:AtomicU64,dep_counts:AtomicU64,body_counts:AtomicU64,txs_counts:AtomicU64,storage_mass_counts:AtomicU64,compute_mass_counts:AtomicU64,transient_mass_counts:AtomicU64,chain_block_counts:AtomicU64,lane_update_counts:AtomicU64,chain_disqualified_counts:AtomicU64}
struct HeaderProcessor{pruning_lock:PruningLock,statuses_store:StatusCell,counters:Counters,at:u8,commit:RefCell<u64>}
impl HeaderProcessor{
fn validate_header_in_isolation(&self,_:&Header)->BlockProcessResult<u8>{if self.at==1{Err(RuleError::Isolation)}else{Ok(1)}}
fn validate_parent_relations(&self,_:&Header)->BlockProcessResult<()>{if self.at==2{Err(RuleError::ParentRelations)}else{Ok(())}}
fn build_processing_context(&self,h:&Arc<Header>,_:u8)->HeaderProcessingContext{HeaderProcessingContext{hash:h.hash}}
fn ghostdag(&self,_:&mut HeaderProcessingContext){}
fn pre_pow_validation(&self,_:&mut HeaderProcessingContext,_:&Header)->BlockProcessResult<()>{if self.at==3{Err(RuleError::PrePow)}else{Ok(())}}
fn post_pow_validation(&self,_:&mut HeaderProcessingContext,_:&Header)->BlockProcessResult<()>{if self.at==4{Err(RuleError::PostPow)}else{Ok(())}}
fn commit_header(&self,c:HeaderProcessingContext,_:&Header){*self.commit.borrow_mut()+=1;self.statuses_store.set(c.hash,StatusHeaderOnly).unwrap()}
fn commit_trusted_header(&self,c:HeaderProcessingContext,h:&Header){self.commit_header(c,h)}
/*HEADER*/
}
#[derive(Default)]struct Contextual{storage_mass:u64}
#[derive(Default)]struct NonContextual{compute_mass:u64,transient_mass:u64}
#[derive(Default)]struct Mass{contextual:Contextual,non_contextual:NonContextual}
struct BlockAddedNotification;impl BlockAddedNotification{fn new(_:Block)->Self{Self}}
enum Notification{BlockAdded(BlockAddedNotification)}
struct NotificationRoot;impl NotificationRoot{fn notify(&self,_:Notification)->Result<(),()>{Ok(())}}
struct BlockBodyProcessor{pruning_lock:PruningLock,statuses_store:StatusCell,counters:Counters,at:u8,notification_root:NotificationRoot,commit:RefCell<u64>}
impl BlockBodyProcessor{
fn validate_body_in_isolation(&self,_:&Block)->BlockProcessResult<Mass>{if self.at==1{Err(RuleError::BadMerkleRoot((),()))}else{Ok(Mass::default())}}
fn validate_body_in_context(&self,_:&Block)->BlockProcessResult<()>{match self.at{2=>Err(RuleError::MissingParents(())),3=>Err(RuleError::PrunedBlock),4=>Err(RuleError::Other),_=>Ok(())}}
fn validate_trusted_body_in_context(&self,b:&Block)->BlockProcessResult<()>{self.validate_body_in_context(b)}
fn commit_body(&self,h:Hash,_:&[Hash],_:Arc<Vec<u64>>){*self.commit.borrow_mut()+=1;self.statuses_store.set(h,StatusUTXOPendingVerification).unwrap()}
/*BODY*/
}
macro_rules! debug {($($t:tt)*)=>{{}}}
macro_rules! info {($($t:tt)*)=>{{}}}
#[derive(Clone,Default)]struct UtxoDiff{marker:u64}
impl UtxoDiff{fn as_reversed(&self)->Self{self.clone()}fn with_diff_in_place(&mut self,d:&Self)->Result<(),()>{self.marker+=d.marker;Ok(())}}
#[derive(Debug)]enum StoreError{KeyNotFound(Hash)}
impl fmt::Display for StoreError{fn fmt(&self,f:&mut fmt::Formatter<'_>)->fmt::Result{write!(f,"missing")}}
struct DiffStore{map:HashMap<Hash,Arc<UtxoDiff>>,used:RefCell<u64>}
impl DiffStore{fn get(&self,h:Hash)->Result<Arc<UtxoDiff>,StoreError>{let d=self.map.get(&h).cloned().ok_or(StoreError::KeyNotFound(h))?;*self.used.borrow_mut()+=1;Ok(d)}}
struct Reach{chain:Vec<Hash>}
impl Reach{
fn default_backward_chain_iterator(&self,from:Hash)->std::vec::IntoIter<Hash>{vec![from].into_iter()}
fn is_chain_ancestor_of(&self,a:Hash,b:Hash)->bool{self.chain.iter().position(|h|*h==a).unwrap()<=self.chain.iter().position(|h|*h==b).unwrap()}
fn forward_chain_iterator(&self,from:Hash,to:Hash,_:bool)->std::vec::IntoIter<Hash>{let a=self.chain.iter().position(|h|*h==from).unwrap();let b=self.chain.iter().position(|h|*h==to).unwrap();self.chain[a..=b].to_vec().into_iter()}
}
trait Windows:Iterator<Item=Hash>+Sized{fn tuple_windows(self)->std::vec::IntoIter<(Hash,Hash)>{let a:Vec<_>=self.collect();a.windows(2).map(|w|(w[0],w[1])).collect::<Vec<_>>().into_iter()}}
impl<T:Iterator<Item=Hash>> Windows for T{}
struct HeadersStore;impl HeadersStore{fn get_header(&self,h:Hash)->Result<Header,()>{Ok(Header{hash:h,parents:vec![],daa_score:0,blue_score:0})}}
struct GhostdagStore;impl GhostdagStore{fn get_data(&self,h:Hash)->Result<Hash,()>{Ok(h)}}
struct MultiStore;impl MultiStore{fn get(&self,_:Hash)->Result<u8,()>{Ok(0)}}
struct UtxoSet;impl UtxoSet{fn compose(&self,_:&UtxoDiff)->u8{0}}
struct VirtualStores{utxo_set:UtxoSet}
struct UtxoProcessingContext{mergeset_diff:UtxoDiff,multiset_hash:u8,mergeset_acceptance_data:u8,pruning_sample_from_pov:Option<Hash>}
impl UtxoProcessingContext{fn new(h:Hash,m:u8)->Self{Self{mergeset_diff:UtxoDiff{marker:1},multiset_hash:m,mergeset_acceptance_data:0,pruning_sample_from_pov:Some(h)}}}
struct SmtBuild;impl SmtBuild{fn lane_update_count(&self)->u64{0}}
struct VirtualProcessor{statuses_store:StatusCell,reachability_service:Reach,utxo_diffs_store:DiffStore,headers_store:HeadersStore,ghostdag_store:GhostdagStore,utxo_multisets_store:MultiStore,counters:Counters,pass:HashMap<Hash,bool>}
impl VirtualProcessor{
fn calculate_utxo_state(&self,_:&mut UtxoProcessingContext,_:&u8,_:u64){}
fn verify_expected_utxo_state(&self,_:&mut UtxoProcessingContext,_:&u8,h:&Header)->Result<Option<SmtBuild>,RuleError>{if self.pass[&h.hash]{Ok(None)}else{Err(RuleError::Other)}}
fn commit_utxo_state(&self,h:Hash,_:UtxoDiff,_:u8,_:u8,_:Hash,_:Option<SmtBuild>,_:u64){self.statuses_store.set(h,StatusUTXOValid).unwrap()}
 /*VIRTUAL*/
}
fn main(){
 for line in io::stdin().lock().lines(){let line=line.unwrap();let mut f=line.split_whitespace();let mode=f.next().unwrap();
 if mode=="H"||mode=="B"{
  let id=hash(f.next().unwrap());let s=status(f.next().unwrap().parse().unwrap());let trusted=f.next().unwrap()=="1";let at=f.next().unwrap().parse().unwrap();
  let block=Block{header:Arc::new(Header{hash:id,parents:vec![],daa_score:0,blue_score:0}),transactions:Arc::new(vec![0])};
  let sc=StatusCell::default();sc.insert(id,s);
  let (r,after,w,c)=if mode=="H"{let p=HeaderProcessor{pruning_lock:PruningLock,statuses_store:sc,counters:Counters::default(),at,commit:RefCell::new(0)};
  let task=if trusted{BlockTask::Trusted{block}}else{BlockTask::Ordinary{block}};let r=p.process_header(&task);let a=p.statuses_store.get(id).0;let w=p.statuses_store.writes.borrow().len();let c=*p.commit.borrow();(r,a,w,c)
  }else{let p=Arc::new(BlockBodyProcessor{pruning_lock:PruningLock,statuses_store:sc,counters:Counters::default(),at,notification_root:NotificationRoot,commit:RefCell::new(0)});
  let r=p.process_body(&block,trusted);let a=p.statuses_store.get(id).0;let w=p.statuses_store.writes.borrow().len();let c=*p.commit.borrow();(r,a,w,c)};
  let er=match r{Ok(s)=>{assert_eq!(Some(s),after);0},Err(e)=>err(&e)};
  println!("{} {} {} {} {}",num(after),er,w,c,(mode=="B"&&er==0&&!trusted)as u8);
 }else{let from=hash(f.next().unwrap());let mut path=vec![from];let sc=StatusCell::default();sc.insert(from,Some(StatusUTXOValid));let mut pass=HashMap::new();let mut ds=HashMap::new();
 while let Some(h)=f.next(){let h=hash(h);let code:u8=f.next().unwrap().parse().unwrap();path.push(h);match code{0=>{sc.insert(h,Some(StatusUTXOValid));ds.insert(h,Arc::new(UtxoDiff{marker:1}));},1=>{sc.insert(h,Some(StatusUTXOPendingVerification));pass.insert(h,true);},2=>{sc.insert(h,Some(StatusUTXOPendingVerification));pass.insert(h,false);},3=>{sc.insert(h,Some(StatusDisqualifiedFromChain));},_=>panic!()}}
 let to=*path.last().unwrap();let vp=VirtualProcessor{statuses_store:sc,reachability_service:Reach{chain:path.clone()},utxo_diffs_store:DiffStore{map:ds,used:RefCell::new(0)},headers_store:HeadersStore,ghostdag_store:GhostdagStore,utxo_multisets_store:MultiStore,counters:Counters::default(),pass};
 let diff=vp.calculate_utxo_state_relatively(&VirtualStores{utxo_set:UtxoSet},&mut UtxoDiff::default(),from,to);
 let dp=path.iter().position(|h|*h==diff).unwrap();let status:Vec<_>=path[1..].iter().map(|h|num(vp.statuses_store.get(*h).0).to_string()).collect();
 let mask=path[1..].iter().enumerate().fold(0u64,|a,(i,h)|if vp.statuses_store.writes.borrow().contains(h){a|(1<<i)}else{a});
 println!("{} {} {} {} {} {}",dp,status.join(" "),mask,*vp.utxo_diffs_store.used.borrow(),vp.counters.chain_block_counts.load(Ordering::Relaxed),vp.counters.chain_disqualified_counts.load(Ordering::Relaxed));
 }
 }
}
