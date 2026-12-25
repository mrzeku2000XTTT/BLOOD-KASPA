use std::{collections::BTreeMap,sync::Arc,io::{self,BufRead}};
type Hash=[u8;32];type U64Key=u64;type StoreResult<T>=Result<T,()>;
#[derive(Clone,Debug,PartialEq,Eq)]struct ChainPath{added:Vec<Hash>,removed:Vec<Hash>}
trait Itertools:Iterator+Sized{fn collect_vec(self)->Vec<Self::Item>{self.collect()}}
impl<T:Iterator> Itertools for T{}
struct Reach{parents:BTreeMap<Hash,Hash>}
impl Reach{
 fn ancestors(&self,mut x:Hash)->Vec<Hash>{let mut p=vec![x];while let Some(&v)=self.parents.get(&x){x=v;p.push(x)}p}
 fn default_backward_chain_iterator(&self,x:Hash)->impl Iterator<Item=Hash>{self.ancestors(x).into_iter()}
 fn is_chain_ancestor_of(&self,a:Hash,b:Hash)->bool{self.ancestors(b).contains(&a)}
 fn backward_chain_iterator(&self,from:Hash,end:Hash,inclusive:bool)->impl Iterator<Item=Hash>{let mut a=self.ancestors(from);let i=a.iter().position(|h|*h==end).unwrap();a.truncate(i+usize::from(inclusive));a.into_iter()}
 fn forward_chain_iterator(&self,from:Hash,to:Hash,inclusive:bool)->impl Iterator<Item=Hash>{let mut a=self.ancestors(to);let i=a.iter().position(|h|*h==from).unwrap();a.truncate(i+usize::from(inclusive));a.reverse();a.into_iter()}
 /*PATH*/
}
#[derive(Default,Debug)]struct WriteBatch{events:Vec<String>}
struct BatchDbWriter<'a>(&'a mut WriteBatch);
impl<'a> BatchDbWriter<'a>{fn new(b:&'a mut WriteBatch)->Self{Self(b)}}
fn hx(h:Hash)->String{h.iter().map(|x|format!("{x:02x}")).collect()}
fn unhex(s:&str)->Hash{std::array::from_fn(|i|u8::from_str_radix(&s[i*2..i*2+2],16).unwrap())}
#[derive(Default)]struct Reverse(BTreeMap<Hash,u64>);
impl Reverse{
 fn read(&self,h:Hash)->StoreResult<u64>{self.0.get(&h).copied().ok_or(())}
 fn delete(&mut self,b:BatchDbWriter,h:Hash)->StoreResult<()>{let i=self.0.remove(&h).ok_or(())?;b.0.events.push(format!("DR:{i}:{}",hx(h)));Ok(())}
 fn write(&mut self,b:BatchDbWriter,h:Hash,v:u64)->StoreResult<()>{assert!(self.0.insert(h,v).is_none());b.0.events.push(format!("WR:{v}:{}",hx(h)));Ok(())}
}
#[derive(Default)]struct Forward(BTreeMap<U64Key,Hash>);
impl Forward{
 fn delete(&mut self,b:BatchDbWriter,i:U64Key)->StoreResult<()>{let h=self.0.remove(&i).ok_or(())?;b.0.events.push(format!("DF:{i}:{}",hx(h)));Ok(())}
 fn write(&mut self,b:BatchDbWriter,i:U64Key,h:Hash)->StoreResult<()>{assert!(self.0.insert(i,h).is_none());b.0.events.push(format!("WF:{i}:{}",hx(h)));Ok(())}
}
struct Highest(u64);
impl Highest{fn read(&self)->StoreResult<u64>{Ok(self.0)}fn write(&mut self,b:BatchDbWriter,v:&u64)->StoreResult<()>{self.0=*v;b.0.events.push(format!("H:{v}"));Ok(())}}
struct DbSelectedChainStore{access_index_by_hash:Reverse,access_hash_by_index:Forward,access_highest_index:Highest}
impl DbSelectedChainStore{
 /*APPLY*/
}
struct VirtualState;struct UtxoDiff;
struct UtxoSet;impl UtxoSet{fn write_diff_batch(&self,b:&mut WriteBatch,_:&UtxoDiff)->StoreResult<()>{b.events.push("UTXO".into());Ok(())}}
struct State;impl State{fn set_batch(&self,b:&mut WriteBatch,_:Arc<VirtualState>)->StoreResult<()>{b.events.push("STATE".into());Ok(())}}
struct VirtualStores{utxo_set:UtxoSet,state:State}
struct RwLockUpgradableReadGuard<'a,T>(&'a mut T);
impl<'a,T> RwLockUpgradableReadGuard<'a,T>{fn upgrade(r:Self)->&'a mut T{r.0}}
struct ChainLock(std::cell::RefCell<DbSelectedChainStore>);
impl ChainLock{fn write(&self)->std::cell::RefMut<'_,DbSelectedChainStore>{self.0.borrow_mut()}}
struct Db(std::cell::RefCell<Vec<String>>);
impl Db{fn write(&self,b:WriteBatch)->StoreResult<()>{*self.0.borrow_mut()=b.events;Ok(())}}
struct Processor{selected_chain_store:ChainLock,db:Db}
impl Processor{
 /*COMMIT*/
}
fn main(){
 let stdin=io::stdin();let mut l=stdin.lock().lines();let n:usize=l.next().unwrap().unwrap().parse().unwrap();let mut parents=BTreeMap::new();
 for _ in 0..n{let s=l.next().unwrap().unwrap();let mut a=s.split_whitespace();parents.insert(unhex(a.next().unwrap()),unhex(a.next().unwrap()));}
 let svc=Reach{parents};
 for line in l{let line=line.unwrap();let x:Vec<_>=line.split_whitespace().collect();if x.is_empty(){continue}
  let from=unhex(x[0]);let to=unhex(x[1]);let lim=if x[2]=="all"{None}else{Some(x[2].parse().unwrap())};let first:u64=x[3].parse().unwrap();let lower=unhex(x[4]);
  let path=svc.calculate_chain_path(from,to,lim);
  let mut ids=svc.ancestors(from);ids.truncate(ids.iter().position(|h|*h==lower).unwrap()+1);ids.reverse();
  let store=DbSelectedChainStore{access_index_by_hash:Reverse(ids.iter().enumerate().map(|(i,h)|(*h,first+i as u64)).collect()),access_hash_by_index:Forward(ids.iter().enumerate().map(|(i,h)|(first+i as u64,*h)).collect()),access_highest_index:Highest(first+ids.len()as u64-1)};
  let p=Processor{selected_chain_store:ChainLock(std::cell::RefCell::new(store)),db:Db(std::cell::RefCell::new(vec![]))};
  let mut v=VirtualStores{utxo_set:UtxoSet,state:State};
  p.commit_virtual_state(RwLockUpgradableReadGuard(&mut v),Arc::new(VirtualState),&UtxoDiff,&path);
  let s=p.selected_chain_store.0.borrow();assert_eq!(s.access_index_by_hash.0.len(),s.access_hash_by_index.0.len());
  for (i,h) in s.access_hash_by_index.0.iter(){assert_eq!(s.access_index_by_hash.0.get(h),Some(i));}
  let out=s.access_hash_by_index.0.iter().map(|(i,h)|format!("{i}:{}",hx(*h))).collect::<Vec<_>>().join(",");
  println!("{}|{}|{}|{}|{}",path.removed.iter().map(|x|hx(*x)).collect::<Vec<_>>().join(","),path.added.iter().map(|x|hx(*x)).collect::<Vec<_>>().join(","),p.db.0.borrow().join(","),s.access_highest_index.0,out);
 }
}
