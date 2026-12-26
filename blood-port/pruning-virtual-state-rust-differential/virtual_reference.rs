// New model for original virtual calculation. Previous original public
// tx validation remains in the root module; no actual database.
mod calc{
 use super::*;use std::{sync::Arc,ops::Deref,iter::once,collections::{HashSet,hash_map::Entry::Vacant}};
 mod field{include!("field.rs");}use field::U3072;
 blake2b_hasher!{struct MuHashElementHash=>b"MuHashElement",struct MuHashFinalizeHash=>b"MuHashFinalize"}
 #[link(name="libsodium.so.23",kind="dylib",modifiers="+verbatim")]unsafe extern "C"{fn crypto_stream_chacha20(out:*mut u8,n:u64,nonce:*const u8,key:*const u8)->i32;}
 struct ChaCha20Rng([u8;32]);impl ChaCha20Rng{fn from_seed(x:[u8;32])->Self{Self(x)}fn fill_bytes(&mut self,b:&mut[u8]){let nonce=[0;8];assert_eq!(unsafe{crypto_stream_chacha20(b.as_mut_ptr(),b.len()as u64,nonce.as_ptr(),self.0.as_ptr())},0)}}
 const ELEMENT_BYTE_SIZE:usize=384;const SERIALIZED_MUHASH_SIZE:usize=384;#[derive(Debug)]struct OverflowError;
 impl TransactionOutpoint{fn new(transaction_id:Hash,index:u32)->Self{Self{transaction_id,index}}}
 impl UtxoEntry{fn new(amount:u64,script_public_key:ScriptPublicKey,block_daa_score:u64,is_coinbase:bool,covenant_id:Option<Hash>)->Self{Self{amount,script_public_key,block_daa_score,is_coinbase,covenant_id}}}
 impl<'a> ValidatedTransaction<'a>{fn new_coinbase(tx:&'a Transaction)->Self{Self::new(PopulatedTransaction::new(tx,vec![]),0)}}
 include!("muhash.rs");
 type UtxoCollection=HashMap<TransactionOutpoint,UtxoEntry>;
 #[derive(Debug)]enum UtxoAlgebraError{DuplicateRemovePoint(TransactionOutpoint),DuplicateAddPoint(TransactionOutpoint),DoubleRemoveCall(TransactionOutpoint),DoubleAddCall(TransactionOutpoint)}
 type UtxoResult<T>=Result<T,UtxoAlgebraError>;
 include!("diff.rs");
 fn full_root(rows:&UtxoMap)->MuHash{let mut m=MuHash::new();for(p,r)in rows{m.add_utxo(p,r)}m}
 fn apply(rows:&UtxoMap,d:&UtxoDiff)->UtxoMap{let mut out=rows.clone();for(p,r)in &d.remove{let old=out.remove(p).unwrap();let mut a=MuHash::from_utxo(p,&old);let mut b=MuHash::from_utxo(p,r);assert_eq!(a.finalize(),b.finalize())}for(p,r)in &d.add{assert!(out.insert(*p,r.clone()).is_none())}out}
 #[derive(Clone,Debug)]struct GhostdagData{selected_parent:Hash,blue_score:u64,mergeset:Vec<Hash>}
 impl GhostdagData{fn mergeset_size(&self)->usize{self.mergeset.len()}fn consensus_ordered_mergeset_without_selected_parent<'a>(&'a self,_:&())->impl Iterator<Item=Hash>+'a{self.mergeset.iter().skip(1).copied()}}
 struct GhostdagManager{gd:GhostdagData}impl GhostdagManager{fn ghostdag(&self,p:&[Hash])->GhostdagData{assert_eq!(p,self.gd.mergeset);self.gd.clone()}}
 type Refs<'a,T>=&'a T;
 type BlockHashMap<T>=HashMap<Hash,T>;type BlockHashSet=HashSet<Hash>;
 #[derive(Clone,Debug)]struct AcceptedTxEntry{transaction_id:Hash,index_within_block:u32}
 #[derive(Clone,Debug)]struct MergesetBlockAcceptanceData{block_hash:Hash,accepted_transactions:Vec<AcceptedTxEntry>}
 #[derive(Clone,Debug)]struct BlockRewardData{subsidy:u64,fee:u64,script:ScriptPublicKey}
 impl BlockRewardData{fn new(subsidy:u64,fee:u64,script:ScriptPublicKey)->Self{Self{subsidy,fee,script}}}
 struct MinerData{script_public_key:ScriptPublicKey}
 struct CoinbaseData{subsidy:u64,miner_data:MinerData}
 struct CoinbaseManager;impl CoinbaseManager{fn deserialize_coinbase_payload(&self,p:&[u8])->Result<CoinbaseData,()>{if p.len()<19||p.len()<19+p[18]as usize{return Err(())};Ok(CoinbaseData{subsidy:u64::from_le_bytes(p[8..16].try_into().unwrap()),miner_data:MinerData{script_public_key:ScriptPublicKey{version:u16::from_le_bytes(p[16..18].try_into().unwrap()),script:p[19..19+p[18]as usize].to_vec()}}})}}
 impl HeaderStore{fn get_daa_score(&self,h:Hash)->Result<u64,()>{self.get_header(h).map(|x|x.daa_score).ok_or(())}}
 #[derive(Clone,Copy,Debug,Eq,PartialEq)]enum RuleError{DaaWindow,MedianWindow}
 #[derive(Debug,Eq,PartialEq)]enum PruningImportError{NewPruningPointTxErrors,Rule(RuleError)}
 impl From<RuleError> for PruningImportError{fn from(x:RuleError)->Self{Self::Rule(x)}}type PruningImportResult<T>=Result<T,PruningImportError>;
 #[derive(Clone)]struct DaaWindow{daa_score:u64,mergeset_non_daa:BlockHashSet}
 #[derive(Clone)]struct Context{row:u64,daa:u64,bits:u32,pmt:u64,blue:u64,before_count:usize,after_count:usize,add:usize,remove:usize,fee:u64,root:Hash,sequence:Hash,before_serial:[u8;384],after_serial:[u8;384],ids:Vec<Hash>}
 struct WindowManager{c:Context,fail:Option<RuleError>}
 impl WindowManager{
  fn block_daa_window(&self,g:&GhostdagData)->Result<DaaWindow,RuleError>{assert_eq!(g.blue_score,self.c.blue);if self.fail==Some(RuleError::DaaWindow){return Err(RuleError::DaaWindow)};Ok(DaaWindow{daa_score:self.c.daa,mergeset_non_daa:HashSet::new()})}
  fn calculate_difficulty_bits(&self,_:&GhostdagData,_:&DaaWindow)->u32{self.c.bits}
  fn calc_past_median_time(&self,_:&GhostdagData)->Result<(u64,()),RuleError>{if self.fail==Some(RuleError::MedianWindow){return Err(RuleError::MedianWindow)};Ok((self.c.pmt,()))}
 }
 #[derive(Clone,Copy)]struct SeqCommit(Hash);
 #[derive(Clone)]struct VirtualUtxoSet{rows:UtxoMap}
 impl UtxoView for VirtualUtxoSet{fn get(&self,o:&TransactionOutpoint)->Option<UtxoEntry>{UtxoView::get(&self.rows,o)}}
 struct Composed<'a,V:UtxoView>{base:&'a V,d:&'a UtxoDiff}
 impl<V:UtxoView> UtxoView for Composed<'_,V>{fn get(&self,o:&TransactionOutpoint)->Option<UtxoEntry>{if let Some(x)=self.d.add.get(o){Some(x.clone())}else if self.d.remove.contains_key(o){None}else{self.base.get(o)}}}
 trait Compose:UtxoView+Sized{fn compose<'a>(&'a self,d:&'a UtxoDiff)->Composed<'a,Self>{Composed{base:self,d}}}
 impl<V:UtxoView> Compose for V{}
 #[derive(Clone)]struct VirtualStores{utxo_set:VirtualUtxoSet,state:VirtualStore}
 impl VirtualStores{fn upgradable_read(&self)->RwLockUpgradableReadGuard<'_,Self>{RwLockUpgradableReadGuard(self)}}
 struct RwLockUpgradableReadGuard<'a,T>(&'a T);impl<T> Deref for RwLockUpgradableReadGuard<'_,T>{type Target=T;fn deref(&self)->&T{self.0}}
 impl<T:Clone> RwLockUpgradableReadGuard<'_,T>{fn upgrade(x:Self)->T{x.0.clone()}}
 #[derive(Clone)]struct VirtualStore;
 #[derive(Clone,Default,Debug)]struct ChainPath{added:Vec<Hash>,removed:Vec<Hash>}
 struct SelectedChainStore;struct SelectedWrite;impl SelectedChainStore{fn write(&self)->SelectedWrite{SelectedWrite}}
 #[derive(Clone)]enum Change{PartialMultiset(Hash,Hash),PartialStatus(Hash),VirtualDiff(UtxoDiff),VirtualState(Arc<VirtualState>),Chain(ChainPath)}
 #[derive(Default)]struct WriteBatch(Vec<Change>);
 impl VirtualUtxoSet{fn write_diff_batch(&mut self,b:&mut WriteBatch,d:&UtxoDiff)->Result<(),()>{b.0.push(Change::VirtualDiff(d.clone()));Ok(())}}
 impl VirtualStore{fn set_batch(&mut self,b:&mut WriteBatch,v:Arc<VirtualState>)->Result<(),()>{b.0.push(Change::VirtualState(v));Ok(())}}
 impl SelectedWrite{fn apply_changes(&mut self,b:&mut WriteBatch,c:&ChainPath)->Result<(),()>{b.0.push(Change::Chain(c.clone()));Ok(())}}
 struct Multisets;impl Multisets{fn set_batch(&self,b:&mut WriteBatch,h:Hash,mut m:MuHash)->Result<(),()>{b.0.push(Change::PartialMultiset(h,m.finalize()));Ok(())}}
 struct Statuses;struct Guard;impl Statuses{fn set_batch(&self,b:&mut WriteBatch,h:Hash,_:StatusUTXOValid)->Result<Guard,()>{b.0.push(Change::PartialStatus(h));Ok(Guard)}}
 struct DiskImage{rows:UtxoMap,virtual_state:Option<Arc<VirtualState>>,partial:Option<(Hash,Hash)>,history:Vec<&'static str>}
 struct Db{state:RefCell<DiskImage>,fail_virtual:bool}
 impl Db{
  fn write(&self,b:WriteBatch)->Result<(),()>{
   let mut st=self.state.borrow_mut();
   match b.0.as_slice(){
    [Change::PartialMultiset(p,m),Change::PartialStatus(q)]=>{assert_eq!(p,q);st.partial=Some((*p,*m));st.history.push("partial committed");Ok(())}
    [Change::VirtualDiff(d),Change::VirtualState(v),Change::Chain(c)]=>{
     assert!(c.added.is_empty()&&c.removed.is_empty());let candidate=apply(&st.rows,d);let mut root=full_root(&candidate);let mut expected=v.multiset.clone();assert_eq!(root.finalize(),expected.finalize());
     if self.fail_virtual{st.history.push("virtual batch attempted, refused");return Err(())}
     st.rows=candidate;st.virtual_state=Some(v.clone());st.history.push("virtual batch committed");Ok(())
    }
    _=>panic!("unexpected modeled batch order")
   }
  }
 }
 struct CalcProcessor{
  prior:VirtualStateProcessor,headers_store:HeaderStore,block_transactions_store:TxStore,virtual_stores:VirtualStores,
  window_manager:WindowManager,thread_pool:ThreadPool,ghostdag_store:Arc<()>,ghostdag_manager:GhostdagManager,
  coinbase_manager:CoinbaseManager,db:Db,selected_chain_store:SelectedChainStore,utxo_multisets_store:Multisets,statuses_store:Statuses,
 }
 impl CalcProcessor{
  fn validate_transaction_in_utxo_context<'a>(&self,t:&'a Transaction,v:&impl UtxoView,p:u64,b:u64,f:TxValidationFlags,s:Hash)->TxResult<ValidatedTransaction<'a>>{self.prior.validate_transaction_in_utxo_context(t,v,p,b,f,s)}
  fn validate_transactions_in_parallel<'a,V:UtxoView+Sync>(&self,t:&'a Vec<Transaction>,v:&V,p:u64,b:u64,f:TxValidationFlags,s:Hash)->Vec<(ValidatedTransaction<'a>,u32)>{self.prior.validate_transactions_in_parallel(t,v,p,b,f,s)}
  // Explicit independently computed actual snapshot/shortcut/acceptance
  // KIP21 result, not the original full SMT processor. Validate all
  // original selected replay outputs before consuming that evidence.
  fn compute_seq_commit(&self,ctx:&UtxoProcessingContext,g:&GhostdagData,daa:u64)->Hash{
   let c=&self.window_manager.c;assert_eq!(daa,c.daa);assert_eq!(g.selected_parent,ctx.selected_parent());
   assert_eq!(ctx.mergeset_diff.add.len(),c.add);assert_eq!(ctx.mergeset_diff.remove.len(),c.remove);
   assert_eq!(ctx.mergeset_acceptance_data.len(),1);let a=&ctx.mergeset_acceptance_data[0];assert_eq!(a.block_hash,g.selected_parent);
   assert_eq!(a.accepted_transactions.iter().map(|v|v.transaction_id).collect::<Vec<_>>(),c.ids);
   assert!(a.accepted_transactions.iter().enumerate().all(|(i,v)|v.index_within_block==i as u32));
   assert_eq!(ctx.mergeset_rewards[&g.selected_parent].fee,c.fee);
   let mut m=ctx.multiset_hash.clone();assert_eq!(m.serialize(),c.after_serial);assert_eq!(m.finalize(),c.root);c.sequence
  }
 }
 include!("selected_utxo.rs");include!("virtual_methods.rs");include!("post_copy.rs");
 fn context(it:&mut std::str::SplitWhitespace<'_>)->Context{
  Context{row:num(it),daa:num(it),bits:num(it)as u32,pmt:num(it),blue:num(it),before_count:num(it)as usize,
   after_count:num(it)as usize,add:num(it)as usize,remove:num(it)as usize,fee:num(it),root:hash(it),sequence:hash(it),
   before_serial:bytes(it).try_into().unwrap(),after_serial:bytes(it).try_into().unwrap(),ids:{let n=num(it);(0..n).map(|_|hash(it)).collect()}}
 }
 fn make(f:&Fixture,c:&Context,rows:UtxoMap,mode:Option<RuleError>,fail_virtual:bool)->CalcProcessor{
  let h=Header{direct_parents:vec![f.parent],daa_score:f.daa};let gd=GhostdagData{selected_parent:f.point,blue_score:c.blue,mergeset:vec![f.point]};
  CalcProcessor{prior:processor(f,rows.clone(),f.txs.clone()),headers_store:HeaderStore(f.point,h),block_transactions_store:TxStore(f.point,f.txs.clone()),virtual_stores:VirtualStores{utxo_set:VirtualUtxoSet{rows:rows.clone()},state:VirtualStore},
    window_manager:WindowManager{c:c.clone(),fail:mode},thread_pool:ThreadPool,ghostdag_store:Arc::new(()),ghostdag_manager:GhostdagManager{gd},coinbase_manager:CoinbaseManager,
    db:Db{state:RefCell::new(DiskImage{rows,virtual_state:None,partial:None,history:vec![]}),fail_virtual},selected_chain_store:SelectedChainStore,utxo_multisets_store:Multisets,statuses_store:Statuses}
 }
 fn check_unchanged(p:&CalcProcessor,f:&Fixture,c:&Context,history:Vec<&'static str>){
  let st=p.db.state.borrow();assert_eq!(st.history,history);assert_eq!(st.partial,Some((f.point,f.root)));assert!(st.virtual_state.is_none());assert_eq!(st.rows.len(),c.before_count);assert_eq!(full_root(&st.rows).finalize(),f.root)
 }
 pub fn run(){
  let args:Vec<_>=std::env::args().collect();assert_eq!(args.len(),3);let tx=std::fs::read_to_string(&args[1]).unwrap();let v=std::fs::read_to_string(&args[2]).unwrap();let mut it=tx.split_whitespace();let mut vt=v.split_whitespace();assert_eq!(next(&mut it),"KBPTX001");assert_eq!(num(&mut it),2);assert_eq!(next(&mut vt),"KBVIRT01");assert_eq!(num(&mut vt),2);
  for _ in 0..2{
   let mut f=read(&mut it);let c=context(&mut vt);assert_eq!(f.row,c.row);assert_eq!(f.txs.len(),c.ids.len());for(t,id)in f.txs.iter_mut().zip(&c.ids){t.id=*id}
   let mut m=full_root(&f.rows);assert_eq!(m.serialize(),c.before_serial);assert_eq!(m.finalize(),f.root);assert_eq!(f.rows.len(),c.before_count);
   let p=make(&f,&c,f.rows.clone(),None,false);assert!(p.post_copy(f.point,m.clone()).is_ok());
   let st=p.db.state.borrow();assert_eq!(st.history,["partial committed","virtual batch committed"]);assert_eq!(st.partial,Some((f.point,f.root)));assert_eq!(st.rows.len(),c.after_count);assert_eq!(full_root(&st.rows).finalize(),c.root);
   let s=st.virtual_state.as_ref().unwrap();assert_eq!(s.parents,[f.point]);assert_eq!(s.daa_score,c.daa);assert_eq!(s.bits,c.bits);assert_eq!(s.past_median_time,c.pmt);assert_eq!(s.seq_commit.0,c.sequence);assert_eq!(s.utxo_diff.add.len(),c.add);assert_eq!(s.utxo_diff.remove.len(),c.remove);
   println!("ACTUAL {} {} {} {} {} {} {} {} {} {}",f.row,c.daa,c.bits,c.pmt,c.before_count,c.after_count,c.add,c.remove,c.root,c.sequence);drop(st);
   for fail in [RuleError::DaaWindow,RuleError::MedianWindow]{
    let a=make(&f,&c,f.rows.clone(),Some(fail),false);assert_eq!(a.post_copy(f.point,m.clone()),Err(PruningImportError::Rule(fail)));check_unchanged(&a,&f,&c,vec!["partial committed"]);println!("CONTROL {} {:?} after partial before virtual",f.row,fail);
   }
   let a=make(&f,&c,f.rows.clone(),None,true);let previous_hook=std::panic::take_hook();std::panic::set_hook(Box::new(|_|{}));let failed=std::panic::catch_unwind(std::panic::AssertUnwindSafe(||a.post_copy(f.point,m.clone())));std::panic::set_hook(previous_hook);assert!(failed.is_err());check_unchanged(&a,&f,&c,vec!["partial committed","virtual batch attempted, refused"]);println!("CONTROL {} virtual db failure panics, partial retained/model virtual unchanged",f.row);
   if f.txs.len()>1{
    let mut rows=f.rows.clone();rows.remove(&f.txs[1].inputs[0].previous_outpoint);let bad=make(&f,&c,rows,None,false);assert_eq!(bad.post_copy(f.point,m.clone()),Err(PruningImportError::NewPruningPointTxErrors));assert!(bad.db.state.borrow().partial.is_none()&&bad.db.state.borrow().virtual_state.is_none());println!("CONTROL {} missing own input refuses before partial",f.row);
   }
  }
  assert!(it.next().is_none()&&vt.next().is_none());
 }
}
fn main(){calc::run()}
