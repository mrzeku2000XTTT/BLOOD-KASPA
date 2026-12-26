// Exact original block-notification and acceptance-cache method bodies are
// extracted in scratch. This std fixture contains no real key/signer.
struct Stopwatch<const N:u64>;
impl<const N:u64> Stopwatch<N>{fn with_threshold(_: &str)->Self{Self}}
impl Frontier{fn len(&self)->usize{self.0.len()}}
include!("block_event_methods.rs");
fn notice(k:&str,points:Vec<(&str,u32)>,outputs:Vec<Output>)->Transaction{
 let t=pc(k,points.clone(),outputs,vec![None;points.len()],false);(*t.mtx.tx).clone()
}
fn mainrows(m:&Mempool)->String{m.transaction_pool.all_transactions.values().map(row).collect::<Vec<_>>().join(",")}
fn cacherows(m:&Mempool)->String{m.accepted_transactions.transactions.iter().map(|(i,d)|format!("{}:{d}",hx(*i))).collect::<Vec<_>>().join(",")}
fn ctr(m:&Mempool)->String{
 let c=&m.counters;[&c.block_tx_counts,&c.tx_accepted_counts,&c.input_counts,&c.output_counts,&c.txs_sample,&c.ready_txs_sample,&c.orphans_sample,&c.accepted_sample].into_iter().map(|v|v.load(Ordering::Relaxed).to_string()).collect::<Vec<_>>().join(",")
}
fn run_block(tag:&str,m:&mut Mempool,daa:u64,block:Vec<Transaction>){
 let bm=m.transaction_pool.all_transactions.keys().copied().collect::<Vec<_>>();let bo=m.orphan_pool.all_orphans.keys().copied().collect::<Vec<_>>();
 let z=m.handle_new_block_transactions(daa,&block).unwrap();
 let rm=ids(bm.into_iter().filter(|k|!m.transaction_pool.has(k)));let ro=ids(bo.into_iter().filter(|k|!m.orphan_pool.has(k)));
 println!("{tag}|block|{rm}|{ro}|{}|{}|{}|{}|{}",z.iter().map(row).collect::<Vec<_>>().join(","),mainrows(m),snapshot(m),cacherows(m),ctr(m));
}
fn run_cache(tag:&str,m:&mut Mempool,daa:u64,ms:u64){
 let before=m.accepted_transactions.transactions.keys().copied().collect::<Vec<_>>();NOW.store(ms,Ordering::Relaxed);m.accepted_transactions.expire(daa);
 println!("{tag}|expire|{}|{}|{},{}|{}",ids(before.into_iter().filter(|k|!m.accepted_transactions.has(k))),cacherows(m),m.accepted_transactions.last_expire_scan_daa_score,m.accepted_transactions.last_expire_scan_time,ctr(m));
}
fn run_filter(tag:&str,m:&Mempool,values:Vec<TransactionId>){
 println!("{tag}|filter|{}|{}",seq(m.unaccepted_transactions(values.clone())),seq(m.unknown_transactions(values)));
}
include!("block_event_cases.rs");
