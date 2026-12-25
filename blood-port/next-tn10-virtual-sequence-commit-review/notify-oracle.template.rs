use std::{sync::Arc,collections::BTreeMap,cell::RefCell,io::{self,BufRead}};
type Hash=[u8;32];type TransactionId=Hash;
trait Itertools:Iterator+Sized{fn collect_vec(self)->Vec<Self::Item>{self.collect()}}
impl<T:Iterator> Itertools for T{}
/*ACCEPTANCE*/
/*VC_NOTIFY*/
struct NewBlockTemplateNotification{}
struct UtxosChangedNotification;impl UtxosChangedNotification{fn new(_:Arc<UtxoDiff>,_:Arc<Vec<Hash>>)->Self{Self}}
struct SinkBlueScoreChangedNotification;impl SinkBlueScoreChangedNotification{fn new(_:u64)->Self{Self}}
struct VirtualDaaScoreChangedNotification;impl VirtualDaaScoreChangedNotification{fn new(_:u64)->Self{Self}}
enum Notification{NewBlockTemplate(NewBlockTemplateNotification),UtxosChanged(UtxosChangedNotification),SinkBlueScoreChanged(SinkBlueScoreChangedNotification),VirtualDaaScoreChanged(VirtualDaaScoreChangedNotification),VirtualChainChanged(VirtualChainChangedNotification)}
enum EventType{VirtualChainChanged}
struct UtxoDiff;
struct Sink{blue_score:u64}
#[derive(Clone)]struct VirtualState{parents:Vec<Hash>,daa_score:u64}
struct ChainPath{added:Vec<Hash>,removed:Vec<Hash>}
fn hx(h:Hash)->String{h.iter().map(|x|format!("{x:02x}")).collect()}
fn unhex(s:&str)->Hash{std::array::from_fn(|i|u8::from_str_radix(&s[2*i..i*2+2],16).unwrap())}
struct Root{subscribed:bool,out:RefCell<Vec<String>>}
impl Root{
 fn has_subscription(&self,_:EventType)->bool{self.subscribed}
 fn notify(&self,n:Notification)->Result<(),()>{
  let s=match n{
  Notification::NewBlockTemplate(_)=>"0".into(),Notification::UtxosChanged(_)=>"1".into(),Notification::SinkBlueScoreChanged(_)=>"2".into(),Notification::VirtualDaaScoreChanged(_)=>"3".into(),
  Notification::VirtualChainChanged(v)=>{
   let mut x=vec![String::from("4"),v.added_chain_block_hashes.iter().map(|x|hx(*x)).collect::<Vec<_>>().join(","),v.removed_chain_block_hashes.iter().map(|x|hx(*x)).collect::<Vec<_>>().join(",")];
   for d in v.added_chain_blocks_acceptance_data.iter(){x.push(d.iter().map(|s|hx(s.block_hash)+":"+&s.accepted_transactions.iter().map(|a|format!("{}@{}",hx(a.transaction_id),a.index_within_block)).collect::<Vec<_>>().join(",")).collect::<Vec<_>>().join(";"))}
   x.join("|")
  }};
  self.out.borrow_mut().push(s);Ok(())
 }
}
struct Store{data:BTreeMap<Hash,Arc<AcceptanceData>>,reads:RefCell<Vec<Hash>>}
impl Store{fn get(&self,h:Hash)->Option<Arc<AcceptanceData>>{self.reads.borrow_mut().push(h);self.data.get(&h).cloned()}}
struct Processor{notification_root:Root,acceptance_data_store:Store}
impl Processor{
 fn events(&self,chain_path:ChainPath, accumulated_diff:UtxoDiff,new_virtual_state:VirtualState,compact_sink_ghostdag_data:Sink) {
 /*EVENTS*/
 }
}
fn main(){
 let stdin=io::stdin();
 for l in stdin.lock().lines(){let l=l.unwrap();let mut x=l.split_whitespace();let sub=x.next().unwrap()=="1";let a:usize=x.next().unwrap().parse().unwrap();let mut added=vec![];for _ in 0..a{added.push(unhex(x.next().unwrap()))}
  let r:usize=x.next().unwrap().parse().unwrap();let mut removed=vec![];for _ in 0..r{removed.push(unhex(x.next().unwrap()))}
  let n:usize=x.next().unwrap().parse().unwrap();let mut data=BTreeMap::new();for _ in 0..n{let h=unhex(x.next().unwrap());let s:usize=x.next().unwrap().parse().unwrap();let mut src=vec![];
   for _ in 0..s{let h=unhex(x.next().unwrap());let c:usize=x.next().unwrap().parse().unwrap();let mut txs=vec![];for _ in 0..c{txs.push(AcceptedTxEntry{transaction_id:unhex(x.next().unwrap()),index_within_block:x.next().unwrap().parse().unwrap()})}
    src.push(MergesetBlockAcceptanceData{block_hash:h,accepted_transactions:txs})}data.insert(h,Arc::new(src));}
  let p=Processor{notification_root:Root{subscribed:sub,out:RefCell::new(vec![])},acceptance_data_store:Store{data,reads:RefCell::new(vec![])}};
  p.events(ChainPath{added,removed},UtxoDiff,VirtualState{parents:vec![],daa_score:0},Sink{blue_score:0});
  println!("{}#{}",p.notification_root.out.borrow().join("/"),p.acceptance_data_store.reads.borrow().iter().map(|x|hx(*x)).collect::<Vec<_>>().join(","));
 }
}
