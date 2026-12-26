// Exact original post-validation order, original helpers from pinned source.
// Local descriptor-only adapters, no external peers or signatures generated.
#[derive(Copy,Clone,Debug,PartialEq,Eq)]
enum Orphan{Allowed,Forbidden}
#[derive(Default)]
struct TransactionPostValidation{removed:Option<Arc<Transaction>>,accepted:Option<Arc<Transaction>>}
#[derive(Default)]
struct Counters{tx_evicted_counts:AtomicU64}
const MAX_SOMPI:u64=2900000000000000000;
const MAX_STANDARD_P2SH_SIG_OPS:u16=15;
fn p2sh_sig_scanner(s:&SigScript,_:&ScriptPublicKey)->u64{s.1}
struct FeerateTransactionKey;
impl FeerateTransactionKey{fn from_tx(t:&MempoolTransaction,_:&())->MempoolTransaction{t.clone()}}
impl Frontier{
 fn insert(&mut self,t:MempoolTransaction){self.0.push(t);self.0.sort_by(|a,b|a.feerate(&()).powi(3).total_cmp(&b.feerate(&()).powi(3)).then(a.mtx.fee.cmp(&b.mtx.fee)).then(a.id().cmp(&b.id())));}
 fn remove(&mut self,t:&MempoolTransaction){self.0.retain(|a|a.id()!=t.id());}
}
macro_rules! trace{($($t:tt)*)=>{}}
include!("postflight_methods.rs");
fn post_entry(k:&str,points:Vec<(&str,u32)>,outputs:usize,added:u64,high:bool,fee:u64,mass:u64,bytes:usize,compute:u64,transient:u64,storage:u64,classes:Vec<(u8,u64)>)->MempoolTransaction{
 let mut t=entry(k,points,outputs,added,high,fee,mass,bytes);t.mtx.calculated_fee=Some(fee);t.mtx.calculated_non_contextual_masses=Some(Mass::new(compute,transient));
 let tx=Arc::make_mut(&mut t.mtx.tx);tx.storage=storage;
 let mut slots=vec![];
 for (i,(cl,sigs)) in classes.iter().enumerate(){
  let sc=match cl{0=>vec![0x51],1=>{let mut s=vec![32];s.extend([1u8;32]);s.push(0xac);s},2=>{let mut s=vec![33];s.extend([2u8;33]);s.push(0xab);s},3=>{let mut s=vec![0xaa,32];s.extend([3u8;32]);s.push(0x87);s},_=>panic!()};
  slots.push(Some(slot(output(1000,0,sc,None),1,false)));tx.inputs[i].signature_script.1=*sigs;
 }
 t.mtx.entries=slots;t
}
fn run_post(tag:&str,m:&mut Mempool,mut p:MempoolTransaction,validation:u8,orphan:Orphan,rbf:RbfPolicy,daa:u64,missing:&[&str]){
 for i in missing{m.transaction_pool.all_transactions.get_mut(&id(i)).unwrap().mtx.rate_present=false}
 let before_main=m.transaction_pool.all_transactions.keys().copied().collect::<Vec<_>>();
 let before_orphan=m.orphan_pool.all_orphans.keys().copied().collect::<Vec<_>>();
 let key=p.id();let pri=p.priority;
 let cons=ConsensusFixture{core:ConsensusMass{config:MassConfig{params:Params{max_tx_inputs:1000,max_tx_outputs:1000}},services:MassServices{mass_calculator:MassCalculator{mass_per_tx_byte:1,mass_per_script_pub_key_byte:10}}},observed:Cell::new(None),daa};
 if validation==1&&!p.mtx.entries.is_empty(){p.mtx.entries[0]=None;}
 let vr=match validation{0=>Ok(()),1=>Err(RuleError::RejectMissingOutpoint),2=>Err(RuleError::InjectedOther),_=>panic!()};
 let r=m.post_validate_and_insert_transaction(&cons,vr,p.mtx,pri,orphan,rbf);
 let mut accepted_out=String::new();let mut removed_out=String::new();let mut bad=String::new();let mut fee=String::new();let mut owner=String::new();
 let status=match r{
  Ok(r)=>{accepted_out=r.accepted.as_ref().map(|t|hx(t.id())).unwrap_or_default();removed_out=r.removed.as_ref().map(|t|hx(t.id())).unwrap_or_default();
   if r.accepted.is_some(){"InsertedMain"}else if m.config.maximum_orphan_transaction_count==0{"DisabledOrphan"}else if m.orphan_pool.has(&key){"StoredOrphan"}else{"DisabledOrphan"}},
  Err(e)=>match e{
   RuleError::RejectAlreadyAccepted(_)=>"AlreadyAccepted",RuleError::RejectDuplicate(_)=>"Duplicate",RuleError::RejectDisallowedOrphan(_)=>"DisallowedOrphan",
   RuleError::InjectedOther=>"ConsensusError",RuleError::RejectStorageMass(..)=>"StorageLimit",
   RuleError::NonStandard(NonStandardError::RejectInputScriptClass(_,i))=>{bad=i.to_string();"InputNonStandard"},
   RuleError::NonStandard(NonStandardError::RejectSignatureCount(_,i,..))=>{bad=i.to_string();"SignatureCount"},
   RuleError::NonStandard(NonStandardError::RejectInsufficientComputeFee(_,_,m,..))=>{fee=m.to_string();"ComputeFee"},
   RuleError::NonStandard(NonStandardError::RejectInsufficientTransientFee(_,_,m,..))=>{fee=m.to_string();"TransientFee"},
   RuleError::RejectRbfNoDoubleSpend=>"RbfNoOwner",RuleError::RejectRbfTooManyDoubleSpendingTransactions=>"RbfTooManyOwners",
   RuleError::RejectDoubleSpendInMempool(_,o)=>{owner=hx(o);if rbf==RbfPolicy::Forbidden{"RbfForbidden"}else if !m.transaction_pool.get(&o).unwrap().mtx.rate_present{"RbfMissingRate"}else{"RbfRate"}},
   RuleError::RejectDuplicateOrphan(_)=>"OrphanDuplicate",RuleError::RejectBadOrphanMass(..)=>"OrphanMass",
   RuleError::RejectDoubleSpendOrphan(..)=>"OrphanConflict",RuleError::RejectOrphanPoolIsFull(..)=>"OrphanFull",RuleError::RejectMempoolIsFull=>"MainFull",_=>panic!("unexpected {e:?}")
  }
 };
 let rm=ids(before_main.iter().copied().filter(|i|!m.transaction_pool.has(i)));
 let ro=ids(before_orphan.iter().copied().filter(|i|!m.orphan_pool.has(i)));
 let row_main=m.transaction_pool.all_transactions.values().map(|x|format!("{}:{}:{}:{}:{}",hx(x.id()),x.mtx.fee,x.mtx.mass,x.mtx.bytes,x.added_at_daa_score)).collect::<Vec<_>>().join(",");
 let row_orphan=m.orphan_pool.all_orphans.values().map(|x|format!("{}:{}:{}",hx(x.id()),x.mtx.calculated_non_contextual_masses.unwrap().normalized_max(&()),x.added_at_daa_score)).collect::<Vec<_>>().join(",");
 println!("{tag}|{status}|{accepted_out}|{removed_out}|{owner}|{bad}|{fee}|{rm}|{ro}|{}|{}|{row_main}|{row_orphan}|{}",m.counters.tx_evicted_counts.load(Ordering::Relaxed),m.transaction_pool.estimated_size,seq(m.transaction_pool.ready_transactions.0.iter().map(|x|x.id())));
}
include!("postflight_cases.rs");
