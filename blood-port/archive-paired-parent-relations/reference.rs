use std::{sync::Arc,collections::BTreeMap,cell::RefCell,io::{self,BufRead}};
type Hash=[u8;32];type BlockHashes=Arc<Vec<Hash>>;type BlockLevel=u8;type CachePolicy=();type StoreError=();type StoreResult<T>=Result<T,StoreError>;
const ORIGIN:Hash=[0xfe;32];const SEPARATOR:u8=255;
#[repr(u8)]enum DatabaseStorePrefixes{RelationsParents=18,ReachabilityRelations=17}
// EXTRACT_ENUM
trait CollectVec:Iterator+Sized{fn collect_vec(self)->Vec<Self::Item>{self.collect()}}
impl<T:Iterator> CollectVec for T{}
trait PushIfEmpty{fn push_if_empty(self,hash:Hash)->Self;}
impl PushIfEmpty for Vec<Hash>{fn push_if_empty(mut self,hash:Hash)->Self{if self.is_empty(){self.push(hash)}self}}
struct DB;
struct DbChildrenStore;
impl DbChildrenStore{fn new(_:Arc<DB>,_:BlockLevel,_:CachePolicy)->Self{Self}fn with_prefix(_:Arc<DB>,_:&[u8],_:CachePolicy)->Self{Self}}
trait DbWriter{}impl DbWriter for (){}
struct CachedDbAccess{prefix:Vec<u8>,state:RefCell<BTreeMap<Hash,BlockHashes>>}
impl CachedDbAccess{
 fn new(_:Arc<DB>,_:CachePolicy,prefix:Vec<u8>)->Self{Self{prefix,state:RefCell::new(BTreeMap::new())}}
 fn write(&self,_:impl DbWriter,hash:Hash,data:BlockHashes)->StoreResult<()>{self.state.borrow_mut().insert(hash,data);Ok(())}
 fn read(&self,hash:Hash)->StoreResult<BlockHashes>{self.state.borrow().get(&hash).cloned().ok_or(())}
 fn has(&self,hash:Hash)->StoreResult<bool>{Ok(self.state.borrow().contains_key(&hash))}
 fn key(&self,hash:Hash)->Vec<u8>{self.prefix.iter().copied().chain(hash).collect()}
}
struct DbRelationsStore{db:Arc<DB>,children_store:DbChildrenStore,parents_access:CachedDbAccess}
impl DbRelationsStore{fn has(&self,h:Hash)->Result<bool,StoreError>{self.parents_access.has(h)}}
struct Lock<T>(T);impl<T> Lock<T>{fn read(&self)->&T{&self.0}}
struct Header{parents:Vec<Hash>}impl Header{fn direct_parents(&self)->&[Hash]{&self.parents}}
struct HeaderProcessor{relations_store:Lock<DbRelationsStore>}
// EXTRACT_METHODS
// EXTRACT_COLLECT
fn hash(x:&str)->Hash{let mut a=[0;32];for(i,b)in a.iter_mut().enumerate(){*b=u8::from_str_radix(&x[i*2..i*2+2],16).unwrap()}a}
fn hx(x:&[u8])->String{x.iter().map(|b|format!("{:02x}",b)).collect()}
fn main(){
 let mut lines=io::stdin().lock().lines();let input=lines.next().unwrap().unwrap();
 let db=Arc::new(DB);let mut rel=DbRelationsStore::new(db.clone(),0,(),());for x in input.split_ascii_whitespace(){rel.set_parents((),hash(x),Arc::new(vec![])).unwrap()}
 let hp=HeaderProcessor{relations_store:Lock(rel)};
 let mut out=DbRelationsStore::new(db.clone(),0,(),());let mut reach=DbRelationsStore::with_prefix(db,&[DatabaseStorePrefixes::ReachabilityRelations as u8],(),());
 for l in lines{let l=l.unwrap();let mut i=l.split_ascii_whitespace();let id=hash(i.next().unwrap());let p=Header{parents:i.map(hash).collect()};let known=hp.collect_known_direct_parents(&p);out.set_parents((),id,known.clone()).unwrap();reach.set_parents((),id,known.clone()).unwrap();let read=out.get_parents(id).unwrap();assert_eq!(read,reach.get_parents(id).unwrap());let mut v=(read.len()as u64).to_le_bytes().to_vec();for x in read.iter(){v.extend(x)}println!("{} {} {}",hx(&out.parents_access.key(id)),hx(&reach.parents_access.key(id)),hx(&v));}
}
