// Local source-only std adaptation of bounded original policy methods.
// All test transactions use independent descriptors, no real tx signing.
#![feature(let_chains)]
#![allow(dead_code,unused_variables,unused_macros)]
use std::collections::{BTreeMap,HashMap,HashSet,VecDeque};
use std::iter::once;
use std::sync::atomic::{AtomicU64,Ordering};
type TransactionId=[u8;32];
type TransactionIdSet=HashSet<TransactionId>;
type TransactionsEdges=HashMap<TransactionId,TransactionIdSet>;
type MempoolTransactionCollection=BTreeMap<TransactionId,MempoolTransaction>;
type OutpointIndex=HashMap<TransactionOutpoint,TransactionId>;
static NOW:AtomicU64=AtomicU64::new(0);
fn unix_now()->u64{NOW.load(Ordering::Relaxed)}
macro_rules! debug{($($t:tt)*)=>{}}
macro_rules! warn{($($t:tt)*)=>{}}
#[derive(Copy,Clone,Debug,PartialEq,Eq)]
enum Priority{Low,High}
#[derive(Copy,Clone,Debug,PartialEq,Eq)]
enum TxRemovalReason{MakingRoom,Expired}
impl TxRemovalReason{fn verbose(&self)->bool{false}}
#[derive(Debug,PartialEq)]
enum RuleError{
 RejectOrphanPoolIsFull(usize,u64),RejectBadOrphanMass(u64,u64),RejectDuplicateOrphan(TransactionId),RejectDoubleSpendOrphan(TransactionId,TransactionId),
 RejectMissingOrphanOutpoint(usize,TransactionId,TransactionOutpoint),RejectMissingOrphanTransaction(TransactionId),RejectMempoolIsFull
}
type RuleResult<T>=Result<T,RuleError>;
#[derive(Copy,Clone)]
struct Config{
 maximum_orphan_transaction_count:u64,maximum_orphan_transaction_normalized_mass:u64,mempool_mass_cofactors:(),
 orphan_expire_scan_interval_daa_score:u64,orphan_expire_interval_daa_score:u64,
 transaction_expire_scan_interval_daa_score:u64,transaction_expire_scan_interval_milliseconds:u64,transaction_expire_interval_daa_score:u64,
 accepted_transaction_expire_scan_interval_daa_score:u64,accepted_transaction_expire_scan_interval_milliseconds:u64,accepted_transaction_expire_interval_daa_score:u64,
 maximum_transaction_count:usize,mempool_size_limit:usize
}
#[derive(Copy,Clone,Debug,Eq,PartialEq,Hash)]
struct TransactionOutpoint{transaction_id:TransactionId,index:u32}
impl TransactionOutpoint{fn new(transaction_id:TransactionId,index:u32)->Self{Self{transaction_id,index}}}
#[derive(Clone,Copy)]
struct Input{previous_outpoint:TransactionOutpoint}
#[derive(Clone)]
struct Tx{id:TransactionId,inputs:Vec<Input>,outputs:Vec<()>}
impl Tx{fn id(&self)->TransactionId{self.id}}
#[derive(Clone,Copy)]
struct Mass(u64);
impl Mass{fn normalized_max(&self,_:&())->u64{self.0}}
#[derive(Clone)]
struct MutableTransaction{tx:Tx,entries:Vec<Option<()>>,fee:u64,mass:u64,bytes:usize,calculated_non_contextual_masses:Option<Mass>}
impl MutableTransaction{
 fn id(&self)->TransactionId{self.tx.id}
 fn calculated_feerate(&self,_:&())->Option<f64>{Some(self.fee as f64/self.mass as f64)}
 fn mempool_estimated_bytes(&self)->usize{self.bytes}
 fn has_parent_in_set(&self,parents:&TransactionIdSet)->bool{self.tx.inputs.iter().any(|x|parents.contains(&x.previous_outpoint.transaction_id))}
}
#[derive(Clone)]
struct MempoolTransaction{mtx:MutableTransaction,priority:Priority,added_at_daa_score:u64}
impl MempoolTransaction{
 fn new(mtx:MutableTransaction,priority:Priority,added_at_daa_score:u64)->Self{Self{mtx,priority,added_at_daa_score}}
 fn id(&self)->TransactionId{self.mtx.id()}
 fn feerate(&self,c:&())->f64{self.mtx.calculated_feerate(c).unwrap()}
}
include!("pool_methods.rs");
#[derive(Clone)]
struct OrphanPool{config:Config,all_orphans:MempoolTransactionCollection,chained_orphans:TransactionsEdges,outpoint_owner_id:OutpointIndex,last_expire_scan:u64}
impl Pool for OrphanPool{fn all(&self)->&MempoolTransactionCollection{&self.all_orphans}fn chained(&self)->&TransactionsEdges{&self.chained_orphans}}
include!("orphan_methods.rs");
#[derive(Clone)]
struct Frontier(Vec<MempoolTransaction>);
impl Frontier{fn ascending_iter(&self)->impl Iterator<Item=&MempoolTransaction>{self.0.iter()}}
#[derive(Clone)]
struct TransactionsPool{config:Config,all_transactions:MempoolTransactionCollection,chained_transactions:TransactionsEdges,ready_transactions:Frontier,last_expire_scan_daa_score:u64,last_expire_scan_time:u64,estimated_size:usize}
impl Pool for TransactionsPool{fn all(&self)->&MempoolTransactionCollection{&self.all_transactions}fn chained(&self)->&TransactionsEdges{&self.chained_transactions}}
include!("main_methods.rs");
#[derive(Clone)]
struct AcceptedTransactions{config:Config,transactions:BTreeMap<TransactionId,u64>,last_expire_scan_daa_score:u64,last_expire_scan_time:u64}
impl AcceptedTransactions{fn remove(&mut self,i:&TransactionId)->bool{self.transactions.remove(i).is_some()}}
include!("cache_methods.rs");
fn id(h:&str)->TransactionId{std::array::from_fn(|i|u8::from_str_radix(&h[i*2..i*2+2],16).unwrap())}
fn entry(i:&str,points:Vec<(&str,u32)>,outputs:usize,added:u64,high:bool,fee:u64,mass:u64,bytes:usize)->MempoolTransaction{
 let ins:Vec<_>=points.into_iter().map(|(h,j)|Input{previous_outpoint:TransactionOutpoint::new(id(h),j)}).collect();
 let tx=MutableTransaction{entries:vec![None;ins.len()],tx:Tx{id:id(i),inputs:ins,outputs:vec![();outputs]},fee,mass,bytes,calculated_non_contextual_masses:Some(Mass(mass))};
 MempoolTransaction::new(tx,if high{Priority::High}else{Priority::Low},added)
}
fn config(a:[u64;8],cap:u64,mc:usize,mb:usize,ml:u64)->Config{Config{
 transaction_expire_interval_daa_score:a[0],transaction_expire_scan_interval_daa_score:a[1],transaction_expire_scan_interval_milliseconds:a[2],
 orphan_expire_interval_daa_score:a[3],orphan_expire_scan_interval_daa_score:a[4],
 accepted_transaction_expire_interval_daa_score:a[5],accepted_transaction_expire_scan_interval_daa_score:a[6],accepted_transaction_expire_scan_interval_milliseconds:a[7],
 maximum_orphan_transaction_count:cap,maximum_orphan_transaction_normalized_mass:ml,maximum_transaction_count:mc,mempool_size_limit:mb,mempool_mass_cofactors:()
}}
fn pools(c:Config,main:Vec<MempoolTransaction>,orph:Vec<MempoolTransaction>,cache:Vec<(&str,u64)>,clock:[u64;5])->(TransactionsPool,OrphanPool,AcceptedTransactions){
 let all_transactions:MempoolTransactionCollection=main.iter().map(|t|(t.id(),t.clone())).collect();
 let mut chained_transactions:TransactionsEdges=HashMap::new();
 let mut ready:Vec<_>=main.iter().filter(|t|!t.mtx.tx.inputs.iter().any(|p|all_transactions.contains_key(&p.previous_outpoint.transaction_id))).cloned().collect();
 for t in &main{for p in &t.mtx.tx.inputs{if all_transactions.contains_key(&p.previous_outpoint.transaction_id){chained_transactions.entry(p.previous_outpoint.transaction_id).or_default().insert(t.id());}}}
 ready.sort_by(|a,b|a.feerate(&()).powi(3).total_cmp(&b.feerate(&()).powi(3)).then(a.mtx.fee.cmp(&b.mtx.fee)).then(a.id().cmp(&b.id())));
 let main=TransactionsPool{config:c,all_transactions,chained_transactions,ready_transactions:Frontier(ready),last_expire_scan_daa_score:clock[0],last_expire_scan_time:clock[1],estimated_size:main.iter().map(|x|x.mtx.bytes).sum()};
 let mut orphans=OrphanPool{config:c,all_orphans:BTreeMap::new(),chained_orphans:HashMap::new(),outpoint_owner_id:HashMap::new(),last_expire_scan:clock[2]};
 for o in orph {orphans.add_orphan(o.added_at_daa_score,o.mtx,o.priority).unwrap();}
 let cache=AcceptedTransactions{config:c,transactions:cache.into_iter().map(|(x,d)|(id(x),d)).collect(),last_expire_scan_daa_score:clock[3],last_expire_scan_time:clock[4]};
 (main,orphans,cache)
}
fn hx(x:TransactionId)->String{x.iter().map(|b|format!("{b:02x}")).collect()}
fn ids(v:impl IntoIterator<Item=TransactionId>)->String{let mut x:Vec<_>=v.into_iter().collect();x.sort_unstable();x.into_iter().map(hx).collect::<Vec<_>>().join(",")}
fn seq(v:impl IntoIterator<Item=TransactionId>)->String{v.into_iter().map(hx).collect::<Vec<_>>().join(",")}
fn scan(tag:&str,main:&mut TransactionsPool,orph:&mut OrphanPool,cache:&mut AcceptedTransactions,daa:u64,ms:u64){
 NOW.store(ms,Ordering::Relaxed);
 let before_o=orph.all_orphans.keys().copied().collect::<Vec<_>>();let before_cache=cache.transactions.keys().copied().collect::<Vec<_>>();
 orph.expire_low_priority_transactions(daa).unwrap();cache.expire(daa);
 let direct=main.collect_expired_low_priority_transactions(daa);
 // Same union as manager's per-root remove_redeemers closure. Exact
 // original BFS is used on the pre-scan relation graph. No real UTXOs.
 let mut gone:HashSet<_>=direct.iter().copied().collect();for d in &direct{gone.extend(main.get_redeemer_ids_in_pool(d))}
 for i in &gone{main.all_transactions.remove(i);}
 let oo=before_o.into_iter().filter(|id|!orph.all_orphans.contains_key(id));let cc=before_cache.into_iter().filter(|id|!cache.transactions.contains_key(id));
 println!("{}|{}|{}|{}|{}|{}|{}|{}|{},{},{},{},{}",tag,ids(direct),ids(gone),ids(oo),ids(cc),ids(main.all_transactions.keys().copied()),ids(orph.all_orphans.keys().copied()),ids(cache.transactions.keys().copied()),main.last_expire_scan_daa_score,main.last_expire_scan_time,orph.last_expire_scan,cache.last_expire_scan_daa_score,cache.last_expire_scan_time)
}
fn orphan_insert(tag:&str,o:&mut OrphanPool,new:MempoolTransaction){
 let before=o.all_orphans.keys().copied().collect::<Vec<_>>();let n=new.id();
 let result=o.try_add_orphan(new.added_at_daa_score,new.mtx,new.priority);
 let code=match result{Ok(())=>if o.config.maximum_orphan_transaction_count>0&&o.all_orphans.contains_key(&n){"Inserted"}else{"Disabled"},Err(RuleError::RejectOrphanPoolIsFull(..))=>"Full",Err(RuleError::RejectDuplicateOrphan(..))=>"Duplicate",Err(RuleError::RejectBadOrphanMass(..))=>"Mass",Err(RuleError::RejectDoubleSpendOrphan(..))=>"DoubleSpend",Err(e)=>panic!("{e:?}")};
 println!("{}|{}|{}|{}",tag,code,ids(before.into_iter().filter(|x|!o.all_orphans.contains_key(x))),ids(o.all_orphans.keys().copied()));
}
fn main_room(tag:&str,m:&TransactionsPool,p:MempoolTransaction){
 let s=m.limit_transaction_count(&p.mtx,p.mtx.bytes);let mut left=m.all_transactions.clone();let mut removed=HashSet::new();
 let select=match s{Ok(v)=>{for x in &v{if left.contains_key(x){let mut gone=m.get_redeemer_ids_in_pool(x);gone.push(*x);for g in gone{if left.remove(&g).is_some(){removed.insert(g);}}}let b:usize=left.values().map(|x|x.mtx.bytes).sum();if left.len()<m.config.maximum_transaction_count&&b+p.mtx.bytes<=m.config.mempool_size_limit{break}}Some(v)},Err(RuleError::RejectMempoolIsFull)=>None,Err(e)=>panic!("{e:?}")};
 println!("{}|{}|{}|{}|{}|{}",tag,select.is_some(),seq(select.unwrap_or_default()),ids(removed),ids(left.keys().copied()),left.values().map(|x|x.mtx.bytes).sum::<usize>());
}
include!("cases.rs");
