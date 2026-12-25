use std::{collections::HashMap,sync::Arc,cell::RefCell,iter::once,ops::Deref,io::{self,BufRead}};
type Hash=[u8;32];
fn hash(s:&str)->Hash{let mut h=[0;32];for i in 0..32{h[i]=u8::from_str_radix(&s[i*2..i*2+2],16).unwrap()}h}
fn hx(h:&Hash)->String{h.iter().map(|b|format!("{b:02x}")).collect()}
#[derive(Clone)]struct Transaction{id:Hash,accept:bool,fee:u64,payload:Vec<u8>}
struct ValidatedTransaction<'a>{tx:&'a Transaction,calculated_fee:u64}
impl<'a> ValidatedTransaction<'a>{fn new_coinbase(tx:&'a Transaction)->Self{Self{tx,calculated_fee:0}}fn id(&self)->Hash{self.tx.id}}
#[derive(Default)]struct UtxoDiff{ids:Vec<Hash>}
impl UtxoDiff{fn add_transaction(&mut self,tx:&ValidatedTransaction<'_>,_:u64)->Result<(),()>{self.ids.push(tx.id());Ok(())}}
#[derive(Default)]struct MuHash;
impl MuHash{fn add_transaction(&mut self,_:&ValidatedTransaction<'_>,_:u64){}fn combine(&mut self,_:&Self){}}
struct AcceptedTxEntry{transaction_id:Hash,index_within_block:u32}
struct MergesetBlockAcceptanceData{block_hash:Hash,accepted_transactions:Vec<AcceptedTxEntry>}
struct BlockRewardData{fee:u64}
impl BlockRewardData{fn new(_:u64,fee:u64,_:())->Self{Self{fee}}}
struct MinerData{script_public_key:()}
struct CoinbaseData{subsidy:u64,miner_data:MinerData}
struct CoinbaseManager;impl CoinbaseManager{fn deserialize_coinbase_payload(&self,_:&[u8])->Result<CoinbaseData,()>{Ok(CoinbaseData{subsidy:0,miner_data:MinerData{script_public_key:()}})}}
struct GhostdagData{selected_parent:Hash,rest:Vec<Hash>}
impl GhostdagData{fn consensus_ordered_mergeset_without_selected_parent<'a>(&'a self,_:&())->impl Iterator<Item=Hash>+'a{self.rest.iter().copied()}}
struct UtxoProcessingContext {
 ghostdag_data:GhostdagData,multiset_hash:MuHash,mergeset_diff:UtxoDiff,mergeset_rewards:HashMap<Hash,BlockRewardData>,mergeset_acceptance_data:Vec<MergesetBlockAcceptanceData>
}
impl UtxoProcessingContext{fn selected_parent(&self)->Hash{self.ghostdag_data.selected_parent}}
struct BlockStore(HashMap<Hash,Arc<Vec<Transaction>>>);
impl BlockStore{fn get(&self,h:Hash)->Result<Arc<Vec<Transaction>>,()>{Ok(self.0.get(&h).unwrap().clone())}}
struct HeaderStore(HashMap<Hash,u64>);
impl HeaderStore{fn get_daa_score(&self,h:Hash)->Result<u64,()>{Ok(self.0[&h])}}
#[derive(Clone,Copy,Debug)]enum TxValidationFlags{SkipScriptChecks,Full}
#[derive(Clone)]struct View{before:Vec<Hash>}
trait UtxoView{fn compose(&self,d:&UtxoDiff)->View;}
impl UtxoView for View{fn compose(&self,d:&UtxoDiff)->View{let mut x=self.before.clone();x.extend_from_slice(&d.ids);View{before:x}}}
struct Call{pov:u64,daa:u64,flag:TxValidationFlags,selected:Hash,before:Vec<Hash>}
struct VirtualStateProcessor{block_transactions_store:BlockStore,ghostdag_store:Arc<()>,headers_store:HeaderStore,coinbase_manager:CoinbaseManager,calls:RefCell<Vec<Call>>}
impl VirtualStateProcessor{
fn validate_transactions_with_muhash_in_parallel<'a>(&self,txs:&'a Vec<Transaction>,view:&View,pov:u64,daa:u64,flags:TxValidationFlags,selected:Hash)->(Vec<(ValidatedTransaction<'a>,u32)>,MuHash){
 self.calls.borrow_mut().push(Call{pov,daa,flag:flags,selected,before:view.before.clone()});
 (txs.iter().enumerate().skip(1).filter(|(_,t)|t.accept).map(|(i,t)|(ValidatedTransaction{tx:t,calculated_fee:t.fee},i as u32)).collect(),MuHash)
}
/*CALCULATE*/
}
fn main(){
 for line in io::stdin().lock().lines(){let line=line.unwrap();let mut f=line.split_whitespace();let pov:u64=f.next().unwrap().parse().unwrap();
 let mut ids=vec![];let mut txs=HashMap::new();let mut daa=HashMap::new();
 while let Some(id)=f.next(){let id=hash(id);ids.push(id);daa.insert(id,f.next().unwrap().parse().unwrap());let len:usize=f.next().unwrap().parse().unwrap();
 let mut v=vec![];for _ in 0..len{v.push(Transaction{id:hash(f.next().unwrap()),accept:f.next().unwrap()=="1",fee:f.next().unwrap().parse().unwrap(),payload:vec![]})}txs.insert(id,Arc::new(v));}
 let proc=VirtualStateProcessor{block_transactions_store:BlockStore(txs),ghostdag_store:Arc::new(()),headers_store:HeaderStore(daa),coinbase_manager:CoinbaseManager,calls:RefCell::new(vec![])};
 let mut ctx=UtxoProcessingContext{ghostdag_data:GhostdagData{selected_parent:ids[0],rest:ids[1..].to_vec()},multiset_hash:MuHash,mergeset_diff:UtxoDiff::default(),mergeset_rewards:HashMap::new(),mergeset_acceptance_data:vec![]};
 proc.calculate_utxo_state(&mut ctx,&View{before:vec![]},pov);
 let calls=proc.calls.borrow();assert_eq!(calls.len(),ctx.mergeset_acceptance_data.len());
 for (i,a) in ctx.mergeset_acceptance_data.iter().enumerate(){let c=&calls[i];
 println!("{} {} {} {} {} {} {} {}",hx(&a.block_hash),c.daa,c.pov,if matches!(c.flag,TxValidationFlags::SkipScriptChecks){0u8}else{1u8},hx(&c.selected),
 c.before.iter().map(hx).collect::<Vec<_>>().join(","),a.accepted_transactions.iter().map(|r|format!("{}:{}",r.index_within_block,hx(&r.transaction_id))).collect::<Vec<_>>().join(","),ctx.mergeset_rewards[&a.block_hash].fee);}
 println!("DIFF {}",ctx.mergeset_diff.ids.iter().map(hx).collect::<Vec<_>>().join(","));
 }
}
