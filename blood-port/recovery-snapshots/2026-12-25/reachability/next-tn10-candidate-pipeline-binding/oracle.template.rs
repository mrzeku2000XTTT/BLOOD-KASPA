use std::{collections::HashMap, sync::{Arc, Mutex, MutexGuard}, io::{self, BufRead}};
type Hash=[u8;32];
/*STATUS*/
use BlockStatus::StatusInvalid;
#[derive(Debug)] enum RuleError { InvalidParent(Hash), MissingParents(Vec<Hash>) }
type BlockProcessResult<T> = Result<T,RuleError>;
struct Header { parents:Vec<Hash> }
impl Header { fn direct_parents(&self)->&[Hash]{&self.parents} }
struct Block { header:Arc<Header> }
struct Store(HashMap<Hash,BlockStatus>);
struct Lookup(Option<BlockStatus>);
impl Lookup { fn optional(self)->Result<Option<BlockStatus>,()> { Ok(self.0) } }
impl Store {
 fn read(&self)->&Self{self}
 fn get(&self,hash:Hash)->Lookup{Lookup(self.0.get(&hash).copied())}
}
struct HeaderProcessor { statuses_store:Store }
impl HeaderProcessor {
/*HEADER*/
}
struct BlockBodyProcessor { statuses_store:Store }
impl BlockBodyProcessor {
/*BODY*/
}
type TaskId=Hash;
struct BlockTask { block:Block }
impl BlockTask {fn block(&self)->&Block{&self.block}}
struct InternalTask { task:Option<BlockTask> }
struct Group { tasks:Vec<InternalTask>, dependent_tasks:Vec<Hash> }
struct Pending(Mutex<HashMap<Hash,Group>>);
impl Pending { fn lock(&self)->MutexGuard<'_,HashMap<Hash,Group>> {self.0.lock().unwrap()} }
struct BlockTaskDependencyManager { pending:Pending }
trait Front<T>{fn front(&self)->Option<&T>;fn front_mut(&mut self)->Option<&mut T>;}
impl<T> Front<T> for Vec<T>{fn front(&self)->Option<&T>{self.first()}fn front_mut(&mut self)->Option<&mut T>{self.first_mut()}}
impl BlockTaskDependencyManager {
/*TRY_BEGIN*/
}
fn hash(s:&str)->Hash {let mut x=[0u8;32];for i in 0..32{x[i]=u8::from_str_radix(&s[i*2..i*2+2],16).unwrap()};x}
fn mask(ids:&[Hash],v:&[Hash])->u64{ids.iter().enumerate().fold(0,|a,(i,h)|if v.contains(h){a|(1<<i)}else{a})}
fn main(){
 for line in io::stdin().lock().lines(){let line=line.unwrap();let mut f=line.split_whitespace();
 let mut parents=vec![];let mut statuses=HashMap::new();let mut pending=HashMap::new();
 let id=[255;32];
 while let Some(h)=f.next(){let h=hash(h);let code:u8=f.next().unwrap().parse().unwrap();let p=f.next().unwrap()=="1";parents.push(h);
 let s=match code{0=>None,1=>Some(BlockStatus::StatusInvalid),2=>Some(BlockStatus::StatusUTXOValid),3=>Some(BlockStatus::StatusUTXOPendingVerification),4=>Some(BlockStatus::StatusDisqualifiedFromChain),5=>Some(BlockStatus::StatusHeaderOnly),_=>panic!()};
 if let Some(s)=s{statuses.insert(h,s);}
 if p{pending.insert(h,Group{tasks:vec![],dependent_tasks:vec![]});}
 }
 let header=Arc::new(Header{parents:parents.clone()});
 let hp=HeaderProcessor{statuses_store:Store(statuses.clone())};let bp=Arc::new(BlockBodyProcessor{statuses_store:Store(statuses)});
 let hg=hp.check_parents_exist(&header);
 let (hc,hm,iv)=match hg{Ok(())=>(0,0,0),Err(RuleError::MissingParents(v))=>(1,mask(&parents,&v),0),Err(RuleError::InvalidParent(v))=>(2,0,parents.iter().position(|x|*x==v).unwrap()+1)};
 let bg=bp.check_parent_bodies_exist(&Block{header:header.clone()});
 let bm=match bg{Ok(())=>0,Err(RuleError::MissingParents(v))=>mask(&parents,&v),_=>panic!()};
 pending.insert(id,Group{tasks:vec![InternalTask{task:Some(BlockTask{block:Block{header:header.clone()}})}],dependent_tasks:vec![]});
 let manager=BlockTaskDependencyManager{pending:Pending(Mutex::new(pending))};
 let task=manager.try_begin(id);
 let state=manager.pending.lock();let w=parents.iter().position(|h|state.get(h).is_some_and(|g|g.dependent_tasks.contains(&id))).map_or(0,|i|i+1);
 assert_eq!(task.is_some(),w==0);
 println!("{} {} {} {} {}",hc,hm,iv,bm,w);
 }
}
