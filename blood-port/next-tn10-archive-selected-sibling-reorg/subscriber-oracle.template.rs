use std::io::{self,BufRead};
use std::sync::Arc;
type Hash=String;
#[derive(Clone,Debug)]
struct TxEntry{ordinal:u32,id:Hash}
#[derive(Clone,Debug)]
struct Source{block:Hash,txs:Vec<TxEntry>}
type AcceptanceData=Vec<Source>;
#[derive(Clone,Debug)]
enum Notification{VirtualChainChanged(VirtualChainChangedNotification),Other}
#[derive(Clone,Debug)]
/*NOTIFY*/
struct VirtualChainChangedSubscription{active:bool,include:bool}
impl VirtualChainChangedSubscription{
 fn active(&self)->bool{self.active}
 fn include_accepted_transaction_ids(&self)->bool{self.include}
}
struct SubscriptionContext;
impl Notification{
/*FILTER*/
}
fn join(v:&[Hash])->String{v.join(",")}
fn fmt(p:Option<Notification>)->String{
 match p{None=>"none".into(),Some(Notification::Other)=>"other".into(),
 Some(Notification::VirtualChainChanged(n))=>{
 let a=n.added_chain_blocks_acceptance_data.iter().map(|r|r.iter().map(|s|format!("{}:{}",s.block,s.txs.iter().map(|t|format!("{}@{}",t.id,t.ordinal)).collect::<Vec<_>>().join(","))).collect::<Vec<_>>().join(";")).collect::<Vec<_>>().join("/");
 format!("{}|{}|{}",join(&n.added_chain_block_hashes),join(&n.removed_chain_block_hashes),a)
 }}
}
fn main(){
 let std=io::stdin();let mut lines=std.lock().lines().map(|x|x.unwrap());let line=lines.next().unwrap();let mut w=line.split_whitespace();
 let added:Hash=w.next().unwrap().into();let removed:Hash=w.next().unwrap().into();
 let count:usize=w.next().unwrap().parse().unwrap();let mut data=vec![];
 for _ in 0..count{let block=w.next().unwrap().into();let n:usize=w.next().unwrap().parse().unwrap();let mut txs=vec![];
 for _ in 0..n{let id=w.next().unwrap().into();let ordinal=w.next().unwrap().parse().unwrap();txs.push(TxEntry{ordinal,id})};data.push(Source{block,txs})}
 assert!(w.next().is_none());
 let a=Arc::new(vec![added]);let r=Arc::new(vec![removed]);let n=Notification::VirtualChainChanged(VirtualChainChangedNotification::new(a.clone(),r.clone(),Arc::new(vec![Arc::new(data)])));
 let empty=Notification::VirtualChainChanged(VirtualChainChangedNotification::new(a,r,Arc::new(vec![])));
 for (pub_exists,source) in [(true,n),(false,empty)]{for active in [false,true]{for include in [false,true]{
 let sub=VirtualChainChangedSubscription{active,include};println!("{} {} {} {}",pub_exists as u8,active as u8,include as u8,fmt(source.apply_virtual_chain_changed_subscription(&sub,&SubscriptionContext)));
 }}}
 for active in [false,true]{let sub=VirtualChainChangedSubscription{active,include:false};println!("other {} {}",active as u8,fmt(Notification::Other.apply_virtual_chain_changed_subscription(&sub,&SubscriptionContext)));}
}
