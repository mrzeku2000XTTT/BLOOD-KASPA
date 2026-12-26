// Local std fixtures only; original policy functions are compiled in scratch.
#[derive(Clone,Debug,PartialEq,Eq)]
struct ScriptPublicKey{version:u16,script:Vec<u8>}
#[derive(Clone,Copy)]
struct Covenant{covenant_id:[u8;32]}
#[derive(Clone)]
struct Output{value:u64,script_public_key:ScriptPublicKey,covenant:Option<Covenant>}
#[derive(Clone,Debug,PartialEq,Eq)]
struct UtxoEntry{value:u64,script_public_key:ScriptPublicKey,daa:u64,coinbase:bool,covenant_id:Option<[u8;32]>}
impl UtxoEntry{
 fn new(value:u64,script_public_key:ScriptPublicKey,daa:u64,coinbase:bool,covenant_id:Option<[u8;32]>)->Self{Self{value,script_public_key,daa,coinbase,covenant_id}}
}
const UNACCEPTED_DAA_SCORE:u64=u64::MAX;
#[derive(Debug,PartialEq,Eq)]
enum PopulateError{ImpossibleOutpoint}
macro_rules! info{($($t:tt)*)=>{}}
include!("population_methods.rs");
fn output(v:u64,version:u16,script:Vec<u8>,cov:Option<&str>)->Output{Output{value:v,script_public_key:ScriptPublicKey{version,script},covenant:cov.map(|s|Covenant{covenant_id:id(s)})}}
fn slot(o:Output,daa:u64,coinbase:bool)->UtxoEntry{UtxoEntry::new(o.value,o.script_public_key,daa,coinbase,o.covenant.map(|v|v.covenant_id))}
fn pc(name:&str,points:Vec<(&str,u32)>,outputs:Vec<Output>,slots:Vec<Option<UtxoEntry>>,high:bool)->MempoolTransaction{
 let mut p=entry(name,points,outputs.len(),0,high,1,100,10);
 Arc::make_mut(&mut p.mtx.tx).outputs=outputs;
 p.mtx.entries=slots;p
}
fn enc(s:&Option<UtxoEntry>)->String{
 if let Some(v)=s{std::format!("{}:{}:{}:{}:{}:{}",v.value,v.script_public_key.version,v.script_public_key.script.iter().map(|x|std::format!("{x:02x}")).collect::<String>(),v.daa,v.coinbase,v.covenant_id.map(hx).unwrap_or_else(||"-".into()))}else{"-".into()}
}
fn row(t:&MempoolTransaction)->String{std::format!("{}={}",hx(t.id()),t.mtx.entries.iter().map(enc).collect::<Vec<_>>().join(";"))}
fn snapshot(m:&Mempool)->String{m.orphan_pool.all_orphans.values().map(row).collect::<Vec<_>>().join(",")}
fn run_populate(tag:&str,m:&Mempool,mut p:MempoolTransaction){
 let status=if m.populate_mempool_entries(&mut p.mtx).is_ok(){"Pass"}else{"ImpossibleOutpoint"};
 println!("{tag}|{status}|{}",row(&p))
}
fn run_notification(tag:&str,m:&mut Mempool,p:MempoolTransaction){
 let before=m.clone();let released=m.get_unorphaned_transactions_after_accepted_transaction(&p.mtx.tx);
 let mut dropped=vec![];
 for (id,_) in &before.orphan_pool.all_orphans{
  if !m.orphan_pool.all_orphans.contains_key(id)&&!released.iter().any(|x|x.id()==*id){
   let mut clone=before.clone();let result=clone.unorphan_transaction(id);
   let status=match result{Err(RuleError::RejectAlreadyAccepted(_))=>"DroppedAlreadyAccepted",Err(RuleError::RejectDoubleSpendInMempool(..))=>"DroppedForbiddenConflict",_=>panic!("unexpected drop")};
   dropped.push(std::format!("{}:{status}",hx(*id)))
  }
 }
 println!("{tag}|{}|{}|{}",released.iter().map(row).collect::<Vec<_>>().join(","),dropped.join(","),snapshot(m))
}
fn run_remove_main(tag:&str,m:&mut Mempool,p:TransactionId,cascade:bool){
 let t=m.transaction_pool.remove_transaction(&p).unwrap();
 let removed=m.orphan_pool.update_orphans_after_transaction_removed(&t,cascade).unwrap();
 println!("{tag}|{}|{}",ids(removed.iter().map(|t|t.id())),snapshot(m))
}
fn run_remove_orphan(tag:&str,m:&mut Mempool,id:TransactionId,cascade:bool){
 let removed=m.orphan_pool.remove_orphan(&id,cascade,TxRemovalReason::MakingRoom,"").unwrap();
 println!("{tag}|{}|{}",ids(removed.iter().map(|t|t.id())),snapshot(m))
}
fn run_room(tag:&str,m:&mut Mempool,cap:u64){
 let pre=m.orphan_pool.all_orphans.keys().copied().collect::<Vec<_>>();
 m.orphan_pool.config.maximum_orphan_transaction_count=cap;
 let status=if cap==0{"Disabled"}else{match m.orphan_pool.limit_orphan_pool_size(){Ok(())=>"Room",Err(RuleError::RejectOrphanPoolIsFull(..))=>"Full",Err(e)=>panic!("{e:?}")}};
 println!("{tag}|{status}|{}|{}",ids(pre.into_iter().filter(|k|!m.orphan_pool.all_orphans.contains_key(k))),snapshot(m))
}
include!("population_cases.rs");
