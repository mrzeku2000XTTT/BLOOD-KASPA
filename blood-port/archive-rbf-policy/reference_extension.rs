// Std-only RBF extension to the prior pinned reference fixture adapter.
// All inserts/removals here are descriptor model operations, not a node.
type Transaction=Tx;
#[derive(Copy,Clone,Debug,Eq,PartialEq)]
enum RbfPolicy{Forbidden,Allowed,Mandatory}
#[derive(Clone,Debug)]
struct DoubleSpend{outpoint:TransactionOutpoint,owner_id:TransactionId}
impl DoubleSpend{fn new(outpoint:TransactionOutpoint,owner_id:TransactionId)->Self{Self{outpoint,owner_id}}}
impl From<DoubleSpend> for RuleError{fn from(x:DoubleSpend)->Self{Self::RejectDoubleSpendInMempool(x.outpoint,x.owner_id)}}
impl From<&DoubleSpend> for RuleError{fn from(x:&DoubleSpend)->Self{Self::RejectDoubleSpendInMempool(x.outpoint,x.owner_id)}}
#[derive(Clone)]
struct MempoolOutpointSpenders{outpoint_owner_id:OutpointIndex}
include!("spenders_methods.rs");
impl TransactionsPool{
 fn remove_transaction(&mut self,id:&TransactionId)->RuleResult<MempoolTransaction>{
  let tx=self.all_transactions.remove(id).ok_or(RuleError::RejectDuplicate(*id))?;
  self.spenders.remove_transaction(&tx.mtx);
  self.chained_transactions.remove(id);
  for chains in self.chained_transactions.values_mut(){chains.remove(id);}
  self.estimated_size-=tx.mtx.bytes;
  let mut ready:Vec<_>=self.all_transactions.values().filter(|t|!t.mtx.tx.inputs.iter().any(|p|self.all_transactions.contains_key(&p.previous_outpoint.transaction_id))).cloned().collect();
  ready.sort_by(|a,b|a.feerate(&()).powi(3).total_cmp(&b.feerate(&()).powi(3)).then(a.mtx.fee.cmp(&b.mtx.fee)).then(a.id().cmp(&b.id())));
  self.ready_transactions=Frontier(ready);Ok(tx)
 }
}
impl AcceptedTransactions{fn has(&self,i:&TransactionId)->bool{self.transactions.contains_key(i)}}
struct Mempool{config:Config,transaction_pool:TransactionsPool,orphan_pool:OrphanPool,accepted_transactions:AcceptedTransactions}
macro_rules! format {("by {}", $value:expr)=>{std::format!("by {}",hx($value))};($($args:tt)*)=>{std::format!($($args)*)};}
include!("rbf_methods.rs");
fn code(e:RuleError)->String{match e{
 RuleError::RejectAlreadyAccepted(_)=>"AlreadyAccepted".into(),
 RuleError::RejectDuplicate(_)=>"Duplicate".into(),
 RuleError::RejectRbfNoDoubleSpend=>"NoDoubleSpend".into(),
 RuleError::RejectRbfTooManyDoubleSpendingTransactions=>"TooManyOwners".into(),
 RuleError::RejectDoubleSpendInMempool(_,owner)=>format!("DoubleSpend:{}",hx(owner)),
 _=>panic!("{e:?}")
}}
fn run_rbf(tag:&str,m:&mut Mempool,mut pending:MempoolTransaction,policy:RbfPolicy,known:bool,missing:&[&str],context_ok:bool,room:bool){
 let before=m.transaction_pool.all_transactions.keys().copied().collect::<Vec<_>>();
 for h in missing{m.transaction_pool.all_transactions.get_mut(&id(h)).unwrap().mtx.rate_present=false;}
 pending.mtx.rate_present=known;
 let dup=m.validate_transaction_unacceptance(pending.id()).and_then(|_|m.validate_transaction_not_duplicate(pending.id()));
 let (pre,count,exec,owners,threshold,ret)=if let Err(e)=dup{
  let s=code(e);(s.clone(),s.clone(),s,String::new(),String::new(),String::new())
 }else{
  let ds=m.transaction_pool.get_double_spend_transaction_ids(&pending.mtx);
  let owners=ds.iter().map(|d|format!("{}:{}:{}",hx(d.owner_id),hx(d.outpoint.transaction_id),d.outpoint.index)).collect::<Vec<_>>().join(",");
  let (pre,threshold)=match m.get_replace_by_fee_constraint(&pending.mtx,policy){Ok(x)=>("Pass".into(),x.map(|v|v.to_bits().to_string()).unwrap_or_default()),Err(e)=>(code(e),String::new())};
  let count=match m.validate_replace_by_fee_policy_constraints(&pending.mtx,policy){Ok(())=>"Pass".into(),Err(e)=>code(e)};
  let (exec,ret)=if !context_ok{("ContextBlocked".into(),String::new())}else{match m.execute_replace_by_fee(&pending.mtx,policy){Ok(x)=>("Pass".into(),x.map(|t|hx(t.id())).unwrap_or_default()),Err(e)=>(code(e),String::new())}};
  (pre,count,exec,owners,threshold,ret)
 };
 let removed=ids(before.iter().copied().filter(|x|!m.transaction_pool.all_transactions.contains_key(x)));
 let cap=if room&&exec=="Pass"{match m.transaction_pool.limit_transaction_count(&pending.mtx,pending.mtx.bytes){Ok(x)=>format!("Pass:{}",seq(x)),Err(RuleError::RejectMempoolIsFull)=>"Full".into(),Err(e)=>panic!("{e:?}")}}else{String::new()};
 println!("{}|{}|{}|{}|{}|{}|{}|{}|{}|{}|{}",tag,pre,count,exec,owners,threshold,ret,removed,ids(m.transaction_pool.all_transactions.keys().copied()),ids(m.orphan_pool.all_orphans.keys().copied()),cap);
}
include!("rbf_cases.rs");
