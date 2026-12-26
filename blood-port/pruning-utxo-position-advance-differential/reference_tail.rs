// In-memory exact selected-pruning diff storage semantics. All original
// methods below are separately extracted from pinned upstream source.
mod pruning_advance{
use super::{Hash,MuHash,MuHashExtensions,TransactionOutpoint,UtxoEntry,ScriptPublicKey,Bytes,HasherBase,write_utxo};
use std::{collections::{BTreeMap,HashMap},cell::{Cell,RefCell},rc::Rc,sync::Arc,ops::Deref,fmt,error::Error,sync::atomic::Ordering};
const HASH_SIZE:usize=32;const UTXO_KEY_SIZE:usize=36;type TransactionId=Hash;type TransactionIndexType=u32;
impl TransactionOutpoint{fn new(transaction_id:Hash,index:u32)->Self{Self{transaction_id,index}}}
include!("utxo_key.rs");
type Rows=BTreeMap<TransactionOutpoint,UtxoEntry>;
type Physical=BTreeMap<Vec<u8>,Vec<u8>>;
#[derive(Clone,Debug)]struct UtxoDiff{add:Rows,remove:Rows}
trait ImmutableUtxoDiff{fn added(&self)->&Rows;fn removed(&self)->&Rows;}
impl ImmutableUtxoDiff for UtxoDiff{fn added(&self)->&Rows{&self.add}fn removed(&self)->&Rows{&self.remove}}
trait Serialize{fn bytes(&self)->Vec<u8>;}
impl Serialize for Hash{fn bytes(&self)->Vec<u8>{self.0.to_vec()}}
impl Serialize for Arc<UtxoEntry>{fn bytes(&self)->Vec<u8>{let mut b=self.amount.to_le_bytes().to_vec();b.extend(self.script_public_key.version.to_le_bytes());blob(&mut b,&self.script_public_key.script);le(&mut b,self.block_daa_score);b.push(self.is_coinbase as u8);b.push(0);b}}
mod bincode{use super::*;pub fn serialize<T:Serialize>(v:&T)->StoreResult<Vec<u8>>{Ok(v.bytes())}}
fn le(b:&mut Vec<u8>,n:u64){b.extend(n.to_le_bytes())}fn blob(b:&mut Vec<u8>,x:&[u8]){le(b,x.len()as u64);b.extend(x)}
#[derive(Debug,Clone)]struct DbError;
#[derive(Debug,Clone)]struct StoreError;impl From<DbError> for StoreError{fn from(_:DbError)->Self{Self}}
type StoreResult<T>=Result<T,StoreError>;
#[derive(Clone,Debug)]enum Op{Put(Vec<u8>,Vec<u8>),Delete(Vec<u8>),Range(Vec<u8>,Vec<u8>)}
#[derive(Default)]struct WriteBatch(Vec<Op>);
impl WriteBatch{
 fn put<K:AsRef<[u8]>,V:AsRef<[u8]>>(&mut self,k:K,v:V){self.0.push(Op::Put(k.as_ref().to_vec(),v.as_ref().to_vec()))}
 fn delete<K:AsRef<[u8]>>(&mut self,k:K){self.0.push(Op::Delete(k.as_ref().to_vec()))}
 fn delete_range<K:AsRef<[u8]>>(&mut self,a:K,b:K){self.0.push(Op::Range(a.as_ref().to_vec(),b.as_ref().to_vec()))}
}
trait DbWriter{fn put<K:AsRef<[u8]>,V:AsRef<[u8]>>(&mut self,k:K,v:V)->Result<(),DbError>;fn delete<K:AsRef<[u8]>>(&mut self,k:K)->Result<(),DbError>;fn delete_range<K:AsRef<[u8]>>(&mut self,a:K,b:K)->Result<(),DbError>;}
include!("writer.rs");
struct DbKey(Vec<u8>);impl DbKey{fn new<K:AsRef<[u8]>>(p:&[u8],k:K)->Self{Self([p,k.as_ref()].concat())}fn add_suffix<const N:usize>(&mut self,s:[u8;N]){self.0.extend(s)}}
impl AsRef<[u8]> for DbKey{fn as_ref(&self)->&[u8]{&self.0}}
#[derive(Clone)]struct Cache<K,V>(Rc<RefCell<HashMap<K,V>>>);
impl<K:Eq+std::hash::Hash+Clone,V:Clone> Cache<K,V>{
 fn new()->Self{Self(Rc::new(RefCell::new(HashMap::new())))}
 fn insert(&self,k:K,v:V){self.0.borrow_mut().insert(k,v);}
 fn insert_many(&self,it:&mut impl Iterator<Item=(K,V)>){for(k,v)in it{self.insert(k,v)}}
 fn remove(&self,k:&K){self.0.borrow_mut().remove(k);}
 fn remove_many(&self,it:&mut impl Iterator<Item=K>){for k in it{self.remove(&k)}}
}
#[derive(Clone)]struct CachedDbAccess<TKey,TData>{db:Rc<Db>,cache:Cache<TKey,TData>,prefix:Vec<u8>,version_suffix:Option<u8>}
impl<K:Eq+std::hash::Hash+Clone,V:Clone> CachedDbAccess<K,V>{fn new(db:Rc<Db>,prefix:u8)->Self{Self{db,cache:Cache::new(),prefix:vec![prefix],version_suffix:None}}}
impl CachedDbAccess<UtxoKey,Arc<UtxoEntry>>{
 fn iterator(&self)->impl Iterator<Item=Result<(Vec<u8>,Arc<UtxoEntry>),Box<dyn Error>>>{self.db.rows.borrow().iter().filter(|(k,_)|k[0]==11).map(|(k,v)|Ok((k[1..].to_vec(),Arc::new(entry(v))))).collect::<Vec<_>>().into_iter()}
}
include!("access.rs");
struct RwLock<T>(RefCell<T>);impl<T> RwLock<T>{fn write(&self)->std::cell::RefMut<'_,T>{self.0.borrow_mut()}}
#[derive(Clone)]struct CachedDbItem<T>{live_key:Vec<u8>,cached_item:Rc<RwLock<Option<T>>>}
impl<T:Clone> CachedDbItem<T>{fn new(key:Vec<u8>,v:T)->Self{Self{live_key:key,cached_item:Rc::new(RwLock(RefCell::new(Some(v))))}}fn read(&self)->StoreResult<T>{self.cached_item.0.borrow().clone().ok_or(StoreError)}}
include!("item.rs");
#[derive(Clone)]struct DbUtxoSetStore{access:CachedDbAccess<UtxoKey,Arc<UtxoEntry>>}
include!("utxo_store.rs");
#[derive(Clone)]struct PruningMetaStores{utxo_set:DbUtxoSetStore,utxoset_position_access:CachedDbItem<Hash>,db:Rc<Db>,transition_at:usize}
impl PruningMetaStores{
 fn read(&self)->Self{self.clone()}fn upgradable_read(&self)->Self{self.clone()}
 fn is_in_transitional_ibd_state(&self)->bool{self.db.commits.get()>=self.transition_at}
}
struct RwLockUpgradableReadGuard;impl RwLockUpgradableReadGuard{fn upgrade<T>(v:T)->T{v}}
include!("meta.rs");
#[derive(Clone)]struct Header{utxo_commitment:Hash}
struct HeaderStore(HashMap<Hash,(Hash,u64)>);impl HeaderStore{fn get_header(&self,h:Hash)->StoreResult<Header>{Ok(Header{utxo_commitment:self.0.get(&h).ok_or(StoreError)?.0})}}
struct Reach{parent:HashMap<Hash,Hash>}
impl Reach{fn forward_chain_iterator(&self,from:Hash,to:Hash,inclusive:bool)->std::vec::IntoIter<Hash>{
 let mut p=vec![];let mut x=to;while x!=from{p.push(x);x=self.parent[&x]}if inclusive{p.push(from)}p.reverse();p.into_iter()
}}
struct DiffStore(HashMap<Hash,Arc<UtxoDiff>>);impl DiffStore{fn get(&self,h:Hash)->StoreResult<Arc<UtxoDiff>>{self.0.get(&h).cloned().ok_or(StoreError)}}
struct Stop{db:Rc<Db>,after:usize}impl Stop{fn load(&self,_:Ordering)->bool{self.db.commits.get()>=self.after}}
struct Params;impl Params{fn pruning_depth(&self)->u64{450}}
struct Config{enable_sanity_checks:bool,params:Params}
struct Ghostdag{blue_score:u64}
struct Vstate{ghostdag_data:Ghostdag}
struct Vstore{state:Vscore}
struct Vscore(u64);impl Vscore{fn get(&self)->StoreResult<Vstate>{Ok(Vstate{ghostdag_data:Ghostdag{blue_score:self.0}})}}
impl Vstore{fn read(&self)->&Self{self}}
impl HeaderStore{fn get_blue_score(&self,h:Hash)->StoreResult<u64>{Ok(self.0.get(&h).ok_or(StoreError)?.1)}}
struct PruningProcessor{db:Rc<Db>,pruning_meta_stores:PruningMetaStores,reachability_service:Reach,headers_store:HeaderStore,utxo_diffs_store:DiffStore,is_consensus_exiting:Stop,config:Config,virtual_stores:Vstore}
macro_rules! info{($($x:tt)*)=>{}}
include!("advance.rs");
#[link(name="crypto")]unsafe extern "C"{fn SHA256(p:*const u8,n:usize,d:*mut u8)->*mut u8;}
fn sha(b:&[u8])->Hash{let mut h=[0;32];assert!(!unsafe{SHA256(b.as_ptr(),b.len(),h.as_mut_ptr())}.is_null());Hash(h)}
fn raw(p:&TransactionOutpoint,r:&UtxoEntry)->Vec<u8>{let mut b=Bytes::default();write_utxo(&mut b,r,p);b.0}
fn record_bytes(rs:&Rows)->Vec<u8>{let mut v:Vec<_>=rs.iter().map(|(p,r)|raw(p,r)).collect();v.sort_by(|a,b|a[..36].cmp(&b[..36]));let mut b=vec![];le(&mut b,v.len()as u64);for r in v{blob(&mut b,&r)}b}
fn physical_pin(p:&Physical)->Hash{let mut b=vec![];le(&mut b,p.len()as u64);for(k,v)in p{blob(&mut b,k);blob(&mut b,v)}sha(&b)}
fn physical(rows:&Rows,p:Hash)->Physical{let mut out=Physical::new();for(k,v)in rows{out.insert([&[11],UtxoKey::from(*k).as_ref()].concat(),Arc::new(v.clone()).bytes());}out.insert(vec![12],p.bytes());out.insert(vec![60],vec![1]);out}
fn u(b:&[u8])->u64{let mut v=[0;8];v[..b.len()].copy_from_slice(b);u64::from_le_bytes(v)}
fn entry(b:&[u8])->UtxoEntry{let n=u(&b[10..18])as usize;assert_eq!(b.len(),28+n);assert_eq!(b[27+n],0);UtxoEntry{amount:u(&b[..8]),script_public_key:ScriptPublicKey{version:u(&b[8..10])as u16,script:b[18..18+n].to_vec()},block_daa_score:u(&b[18+n..26+n]),is_coinbase:b[26+n]!=0,covenant_id:None}}
fn decode(b:&[u8])->(TransactionOutpoint,UtxoEntry){assert!(b.len()>=63&&u(&b[55..63])as usize==b.len()-63);(TransactionOutpoint{transaction_id:Hash(b[..32].try_into().unwrap()),index:u(&b[32..36])as u32},UtxoEntry{block_daa_score:u(&b[36..44]),amount:u(&b[44..52]),is_coinbase:b[52]!=0,script_public_key:ScriptPublicKey{version:u(&b[53..55])as u16,script:b[63..].to_vec()},covenant_id:None})}
fn typed_rows(p:&Physical)->Rows{p.iter().filter(|(k,_)|k[0]==11).map(|(k,v)|(UtxoKey::try_from(&k[1..]).unwrap().into(),entry(v))).collect()}
fn root(rows:&Rows)->Hash{let mut m=MuHash::new();for(k,v)in rows{m.add_utxo(k,v)}m.finalize()}
#[derive(Clone)]struct Expected{row:usize,point:Hash,parent:Hash,count:usize,state:Hash,physical:Hash,root:Hash,ops:usize}
struct Db{rows:RefCell<Physical>,commits:Cell<usize>,attempt:RefCell<Vec<Op>>,fail_at:usize,expected:HashMap<Hash,Expected>,verify_each:bool,trace:RefCell<Vec<(usize,Hash,Hash,Hash,usize)>>}
impl Db{fn write(&self,b:WriteBatch)->Result<(),DbError>{
 *self.attempt.borrow_mut()=b.0.clone();let Some(Op::Put(k,v))=b.0.last()else{panic!("position marker missing")};assert_eq!(k,&vec![12]);let point=Hash(v.as_slice().try_into().unwrap());
 let exp=&self.expected[&point];assert_eq!(b.0.len(),exp.ops);let old=Hash(self.rows.borrow()[&vec![12]].as_slice().try_into().unwrap());assert_eq!(old,exp.parent);
 let mut added=false;
 for op in &b.0[..b.0.len()-1]{match op{Op::Put(k,_)=>{assert_eq!(k[0],11);added=true},Op::Delete(k)=>{assert_eq!(k[0],11);assert!(!added)},Op::Range(..)=>panic!("no range operations")}}
 if self.commits.get()==self.fail_at{return Err(DbError)}
 let mut copy=self.rows.borrow().clone();for op in b.0{match op{Op::Put(k,v)=>{copy.insert(k,v);},Op::Delete(k)=>{copy.remove(&k);},Op::Range(..)=>unreachable!()}}
 *self.rows.borrow_mut()=copy;self.commits.set(self.commits.get()+1);
 if self.verify_each{let data=self.rows.borrow();let rs=typed_rows(&data);let st=sha(&record_bytes(&rs));let ph=physical_pin(&data);let rt=root(&rs);assert_eq!((rs.len(),st,ph,rt),(exp.count,exp.state,exp.physical,exp.root));self.trace.borrow_mut().push((exp.row,st,ph,rt,exp.ops));}
 Ok(())
}}
fn build(rows:Physical,expected:&HashMap<Hash,Expected>,ds:&HashMap<Hash,Arc<UtxoDiff>>,parents:&HashMap<Hash,Hash>,headers:&HashMap<Hash,(Hash,u64)>,virtual_blue:u64,fail:usize,stop:usize,ibd:usize,verify_each:bool,sanity:bool)->PruningProcessor{
 let typed=typed_rows(&rows);let point=Hash(rows[&vec![12]].as_slice().try_into().unwrap());let d=Rc::new(Db{rows:RefCell::new(rows),commits:Cell::new(0),attempt:RefCell::new(vec![]),fail_at:fail,expected:expected.clone(),verify_each,trace:RefCell::new(vec![])});
 let utxo=DbUtxoSetStore{access:CachedDbAccess::new(d.clone(),11)};for (k,v)in typed{utxo.access.cache.insert(k.into(),Arc::new(v))}
 PruningProcessor{db:d.clone(),pruning_meta_stores:PruningMetaStores{utxo_set:utxo,utxoset_position_access:CachedDbItem::new(vec![12],point),db:d.clone(),transition_at:ibd},reachability_service:Reach{parent:parents.clone()},headers_store:HeaderStore(headers.clone()),utxo_diffs_store:DiffStore(ds.clone()),is_consensus_exiting:Stop{db:d,after:stop},config:Config{enable_sanity_checks:sanity,params:Params},virtual_stores:Vstore{state:Vscore(virtual_blue)}}
}
fn next<'a>(i:&mut std::str::SplitWhitespace<'a>)->&'a str{i.next().unwrap()}fn num(i:&mut std::str::SplitWhitespace<'_>)->usize{next(i).parse().unwrap()}
fn hx(s:&str)->Vec<u8>{assert_eq!(s.len()%2,0);(0..s.len()/2).map(|i|u8::from_str_radix(&s[2*i..2*i+2],16).unwrap()).collect()}fn hash(i:&mut std::str::SplitWhitespace<'_>)->Hash{Hash(hx(next(i)).try_into().unwrap())}
fn check_cache(p:&PruningProcessor,expected:&Physical){
 let point=Hash(expected[&vec![12]].as_slice().try_into().unwrap());assert_eq!(p.pruning_meta_stores.utxoset_position().unwrap(),point);let rows=typed_rows(expected);let cache=p.pruning_meta_stores.utxo_set.access.cache.0.borrow();assert_eq!(cache.len(),rows.len());for(k,v)in rows{assert_eq!(*cache[&UtxoKey::from(k)],v)}
}
fn caught(f:impl FnOnce())->bool{let old=std::panic::take_hook();std::panic::set_hook(Box::new(|_|{}));let r=std::panic::catch_unwind(std::panic::AssertUnwindSafe(f)).is_err();std::panic::set_hook(old);r}
pub fn run(input:&str,out:&str){
 let raw=std::fs::read_to_string(input).unwrap();let mut it=raw.split_whitespace();assert_eq!(next(&mut it),"KBPPREF1");let n=num(&mut it);let mut ids=vec![];let mut par=HashMap::new();let mut headers=HashMap::new();
 for i in 0..n{let h=hash(&mut it);let p=num(&mut it);let root=hash(&mut it);let score=num(&mut it)as u64;if i>0{par.insert(h,ids[p]);}ids.push(h);headers.insert(h,(root,score));}
 let base=num(&mut it);let sz=num(&mut it);let rows:Rows=(0..sz).map(|_|decode(&hx(next(&mut it)))).collect();assert_eq!(rows.len(),sz);assert_eq!(root(&rows),headers[&ids[base]].0);let initial=physical(&rows,ids[base]);let n=num(&mut it);let mut expected=HashMap::new();let mut ds=HashMap::new();let mut points=vec![base];let mut truth=HashMap::from([(ids[base],initial.clone())]);let mut cur=rows;
 for _ in 0..n{let p=num(&mut it);let r=num(&mut it);let add=num(&mut it);let rem=num(&mut it);let count=num(&mut it);let state=hash(&mut it);let ph=hash(&mut it);let root=hash(&mut it);assert_eq!(*points.last().unwrap(),p);assert_eq!(par[&ids[r]],ids[p]);let a:Rows=(0..add).map(|_|decode(&hx(next(&mut it)))).collect();let d:Rows=(0..rem).map(|_|decode(&hx(next(&mut it)))).collect();assert_eq!((a.len(),d.len()),(add,rem));
  for(k,v)in &d{assert_eq!(cur.remove(k),Some(v.clone()));}for(k,v)in &a{assert!(cur.insert(*k,v.clone()).is_none());}let f=physical(&cur,ids[r]);assert_eq!(cur.len(),count);assert_eq!(sha(&record_bytes(&cur)),state);assert_eq!(physical_pin(&f),ph);assert_eq!(headers[&ids[r]].0,root);
  truth.insert(ids[r],f);expected.insert(ids[r],Expected{row:r,point:ids[r],parent:ids[p],count,state,physical:ph,root,ops:add+rem+1});ds.insert(ids[r],Arc::new(UtxoDiff{add:a,remove:d}));points.push(r);
 }
 assert!(it.next().is_none());let max=usize::MAX;let mid=points.iter().position(|&r|r==402).unwrap();let end=*points.last().unwrap();assert_eq!(end,602);
 let v=headers[&ids[1052]].1+1;let mut result=b"KBPPRO01".to_vec();
 // Complete genuine two-stage route, original final sanity uses exact root.
 let p=build(initial.clone(),&expected,&ds,&par,&headers,v,max,max,max,true,true);
 assert!(p.advance_pruning_utxoset(ids[base],ids[402]));assert_eq!(p.db.commits.get(),mid);assert_eq!(*p.db.rows.borrow(),truth[&ids[402]]);check_cache(&p,&truth[&ids[402]]);
 assert!(p.advance_pruning_utxoset(ids[402],ids[602]));assert_eq!(p.db.commits.get(),n);assert_eq!(*p.db.rows.borrow(),truth[&ids[602]]);check_cache(&p,&truth[&ids[602]]);
 le(&mut result,n as u64);for(row,st,ph,rt,ops)in p.db.trace.borrow().iter(){le(&mut result,*row as u64);result.extend(st.0);result.extend(ph.0);result.extend(rt.0);le(&mut result,*ops as u64);}
 println!("ACTUAL original selected-pruning diff+position batches {} then {}, all physical rows/roots exact",mid,n-mid);
 // Inject irreversible database write error before physical batch in the
 // first or second leg, recover from exact durable old image.
 for at in [0usize,2,mid,mid+3,n-1]{
  let p=build(initial.clone(),&expected,&ds,&par,&headers,v,at,max,max,false,true);
  assert!(caught(||{p.advance_pruning_utxoset(ids[base],ids[end]);}));let old=ids[points[at]];let attempted=ids[points[at+1]];
  assert_eq!(p.db.commits.get(),at);assert_eq!(*p.db.rows.borrow(),truth[&old]);check_cache(&p,&truth[&attempted]);
  let r=build(p.db.rows.borrow().clone(),&expected,&ds,&par,&headers,v,max,max,max,false,true);
  assert!(r.advance_pruning_utxoset(old,ids[end]));assert_eq!(r.db.commits.get(),n-at);assert_eq!(*r.db.rows.borrow(),truth[&ids[end]]);check_cache(&r,&truth[&ids[end]]);
  le(&mut result,at as u64);le(&mut result,points[at]as u64);le(&mut result,points[at+1]as u64);le(&mut result,(n-at)as u64);println!("CONTROL failed write at {} old row{} new cache row{} exact cold resume",at,points[at],points[at+1]);
 }
 // Stop and transitional check before staging next batch; marker/cache coherent.
 for mode in [0,1]{let at=mid+1;let p=build(initial.clone(),&expected,&ds,&par,&headers,v,max,if mode==0{at}else{max},if mode==1{at}else{max},false,true);
  assert!(!p.advance_pruning_utxoset(ids[base],ids[end]));let old=ids[points[at]];assert_eq!(*p.db.rows.borrow(),truth[&old]);check_cache(&p,&truth[&old]);let r=build(p.db.rows.borrow().clone(),&expected,&ds,&par,&headers,v,max,max,max,false,true);assert!(r.advance_pruning_utxoset(old,ids[end]));assert_eq!(*r.db.rows.borrow(),truth[&ids[end]]);le(&mut result,points[at]as u64);println!("CONTROL interrupted {} at exact durable row{}",mode,points[at]);}
 // Exact original check refuses insufficient virtual depth before any write.
 let p=build(initial.clone(),&expected,&ds,&par,&headers,headers[&ids[end]].1+449,max,max,max,false,true);assert!(!p.advance_pruning_utxoset(ids[base],ids[end]));assert_eq!(p.db.commits.get(),0);assert_eq!(*p.db.rows.borrow(),initial);result.push(1);
 // Missing diff expectation before staging current next position.
 let mut missing=ds.clone();missing.remove(&ids[points[1]]);let p=build(initial.clone(),&expected,&missing,&par,&headers,v,max,max,max,false,true);assert!(caught(||{p.advance_pruning_utxoset(ids[base],ids[end]);}));assert_eq!(p.db.commits.get(),0);result.push(1);
 // Corrupt trusted diff amount on final actual 402 edge. Original writes
 // physical rows AND position first, then terminal MuHash sanity panics.
 let before=points[mid-1];let target=ids[402];let mut bad=ds.clone();let mut d=(*bad[&target]).clone();d.add.values_mut().next().unwrap().amount+=1;bad.insert(target,Arc::new(d));
 let p=build(truth[&ids[before]].clone(),&expected,&bad,&par,&headers,v,max,max,max,false,true);
 assert!(caught(||{p.advance_pruning_utxoset(ids[before],target);}));assert_eq!(p.db.commits.get(),1);assert_eq!(p.pruning_meta_stores.utxoset_position().unwrap(),target);assert_ne!(root(&typed_rows(&p.db.rows.borrow())),headers[&target].0);result.push(1);println!("CONTROL original corrupt trusted diff commits position then terminal root sanity panics");
 std::fs::write(out,result).unwrap();
}
}
fn main(){let a:Vec<_>=std::env::args().collect();assert_eq!(a.len(),3);pruning_advance::run(&a[1],&a[2]);}
