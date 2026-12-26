const HASH_SIZE:usize=32;
mod utxo_batch{
 use super::{Hash,MuHash,MuHashExtensions,TransactionOutpoint,UtxoEntry,ScriptPublicKey,Fixture,Bytes,write_utxo,VirtualProcessor,HasherBase,le,blob,put,read_case,next,num};
 use std::{collections::{HashMap,BTreeMap,VecDeque},sync::Arc,cell::{RefCell,Cell},fmt,ops::Deref,path::Path,error::Error,future::Future,task::{Context,Poll,Waker}};
 type TransactionId=Hash;type TransactionIndexType=u32;const HASH_SIZE:usize=32;const UTXO_KEY_SIZE:usize=HASH_SIZE+size_of::<TransactionIndexType>();
 impl TransactionOutpoint{fn new(transaction_id:Hash,index:u32)->Self{Self{transaction_id,index}}}
 impl ScriptPublicKey{fn from_vec(version:u16,script:Vec<u8>)->Self{Self{version,script}}}
 impl UtxoEntry{fn new(amount:u64,script_public_key:ScriptPublicKey,block_daa_score:u64,is_coinbase:bool,covenant_id:Option<Hash>)->Self{Self{amount,script_public_key,block_daa_score,is_coinbase,covenant_id}}}
 include!("utxo_key.rs");
 // Exact key trimming/write operations. Semantic DB records bytes and
 // sequential direct operations, no real database or crash claims.
 #[derive(Clone,Debug,PartialEq,Eq)]enum Event{Put(Vec<u8>,Vec<u8>),Batch(Vec<(Vec<u8>,Vec<u8>)>),Clear(u8)}
 #[derive(Clone,Debug)]struct DbError;
 #[derive(Clone,Debug)]enum StoreError{Missing,Other}
 impl From<DbError> for StoreError{fn from(_:DbError)->Self{Self::Other}}
 type StoreResult<T>=Result<T,StoreError>;
 trait StoreResultExt<T>{fn optional(self)->StoreResult<Option<T>>;}
 impl<T> StoreResultExt<T> for StoreResult<T>{fn optional(self)->StoreResult<Option<T>>{match self{Ok(x)=>Ok(Some(x)),Err(StoreError::Missing)=>Ok(None),Err(e)=>Err(e)}}}
 #[derive(Default)]struct WriteBatch(Vec<(Vec<u8>,Vec<u8>)>,Vec<(Vec<u8>,Vec<u8>)>);
 impl WriteBatch{fn delete_range<K:AsRef<[u8]>>(&mut self,a:K,b:K){self.1.push((a.as_ref().to_vec(),b.as_ref().to_vec()))}}
 #[derive(Default)]struct DB{rows:RefCell<BTreeMap<Vec<u8>,Vec<u8>>>,events:RefCell<Vec<Event>>}
 impl DB{
  fn put<K:AsRef<[u8]>,V:AsRef<[u8]>>(&self,k:K,v:V)->Result<(),DbError>{let k=k.as_ref().to_vec();let v=v.as_ref().to_vec();self.events.borrow_mut().push(Event::Put(k.clone(),v.clone()));self.rows.borrow_mut().insert(k,v);Ok(())}
  fn delete<K:AsRef<[u8]>>(&self,k:K)->Result<(),DbError>{self.rows.borrow_mut().remove(k.as_ref());Ok(())}
  fn write(&self,b:WriteBatch)->Result<(),DbError>{let mut a=self.rows.borrow_mut();for(k,v)in &b.0{a.insert(k.clone(),v.clone());}if !b.0.is_empty(){self.events.borrow_mut().push(Event::Batch(b.0));}for(l,r)in b.1{a.retain(|k,_|!(k>=&l&&k<&r));self.events.borrow_mut().push(Event::Clear(l[0]));}Ok(())}
 }
 trait DbWriter{fn put<K:AsRef<[u8]>,V:AsRef<[u8]>>(&mut self,k:K,v:V)->Result<(),DbError>;fn delete<K:AsRef<[u8]>>(&mut self,k:K)->Result<(),DbError>;fn delete_range<K:AsRef<[u8]>>(&mut self,a:K,b:K)->Result<(),DbError>;}
 struct DirectDbWriter<'a>{db:&'a DB}impl<'a> DirectDbWriter<'a>{fn new(db:&'a DB)->Self{Self{db}}}
 include!("db_writer.rs");
 struct BatchDbWriter<'a>(&'a mut WriteBatch);impl<'a> BatchDbWriter<'a>{fn new(b:&'a mut WriteBatch)->Self{Self(b)}}
 impl DbWriter for BatchDbWriter<'_>{fn put<K:AsRef<[u8]>,V:AsRef<[u8]>>(&mut self,k:K,v:V)->Result<(),DbError>{self.0.0.push((k.as_ref().to_vec(),v.as_ref().to_vec()));Ok(())}fn delete<K:AsRef<[u8]>>(&mut self,_:K)->Result<(),DbError>{unimplemented!()}fn delete_range<K:AsRef<[u8]>>(&mut self,a:K,b:K)->Result<(),DbError>{self.0.delete_range(a,b);Ok(())}}
 struct DbKey(Vec<u8>);impl DbKey{fn new<K:AsRef<[u8]>>(prefix:&[u8],key:K)->Self{Self([prefix,key.as_ref()].concat())}fn add_suffix<const N:usize>(&mut self,k:[u8;N]){self.0.extend(k)}}impl AsRef<[u8]> for DbKey{fn as_ref(&self)->&[u8]{&self.0}}
 // Explicit independently pinned current bincode layout adapter,
 // not the external bincode/serde crate or a physical DB encoding proof.
 trait Serialize{fn serialize(&self)->Vec<u8>;}
 impl Serialize for Arc<UtxoEntry>{fn serialize(&self)->Vec<u8>{let mut b=vec![];le(&mut b,self.amount);b.extend(self.script_public_key.version.to_le_bytes());blob(&mut b,&self.script_public_key.script);le(&mut b,self.block_daa_score);b.push(self.is_coinbase as u8);match self.covenant_id{Some(h)=>{b.push(1);put(&mut b,h)},None=>b.push(0)}b}}
 impl Serialize for Hash{fn serialize(&self)->Vec<u8>{self.0.to_vec()}}
 impl Serialize for bool{fn serialize(&self)->Vec<u8>{vec![*self as u8]}}
 mod bincode{use super::*;pub fn serialize<T:Serialize>(x:&T)->StoreResult<Vec<u8>>{Ok(x.serialize())}}
 fn decode_entry(b:&[u8])->Arc<UtxoEntry>{let mut p=0;let mut take=|n:usize|{let r=&b[p..p+n];p+=n;r};let amount=u64::from_le_bytes(take(8).try_into().unwrap());let version=u16::from_le_bytes(take(2).try_into().unwrap());let n=u64::from_le_bytes(take(8).try_into().unwrap());let script=take(n as usize).to_vec();let block_daa_score=u64::from_le_bytes(take(8).try_into().unwrap());let is_coinbase=take(1)[0]!=0;let cv=take(1)[0];let covenant_id=if cv==1{Some(Hash(take(32).try_into().unwrap()))}else{assert_eq!(cv,0);None};assert_eq!(p,b.len());Arc::new(UtxoEntry{amount,block_daa_score,is_coinbase,script_public_key:ScriptPublicKey{version,script},covenant_id})}
 struct Cache<K,V>(RefCell<HashMap<K,V>>);
 impl<K:Eq+std::hash::Hash,V> Cache<K,V>{fn insert_many(&self,it:&mut impl Iterator<Item=(K,V)>){self.0.borrow_mut().extend(it)}fn remove_all(&self){self.0.borrow_mut().clear()}}
 struct CachedDbAccess<TKey,TData>{db:Arc<DB>,prefix:Vec<u8>,version_suffix:Option<u8>,cache:Cache<TKey,TData>}
 include!("db_access.rs");
 impl CachedDbAccess<UtxoKey,Arc<UtxoEntry>>{
  fn new(db:Arc<DB>,prefix:u8)->Self{Self{db,prefix:vec![prefix],version_suffix:None,cache:Cache(RefCell::new(HashMap::new()))}}
  fn iterator(&self)->impl Iterator<Item=Result<(Vec<u8>,Arc<UtxoEntry>),Box<dyn std::error::Error>>>{let a=self.db.rows.borrow();let prefix=self.prefix[0];a.iter().filter(|(k,_)|k[0]==prefix).map(|(k,v)|Ok((k[1..].to_vec(),decode_entry(v)))).collect::<Vec<_>>().into_iter()}
  fn seek_iterator(&self,_a:Option<()>,seek:Option<UtxoKey>,_b:Option<()>,n:usize,skip:bool)->impl Iterator<Item=Result<(Vec<u8>,Arc<UtxoEntry>),Box<dyn std::error::Error>>>{let rows=self.iterator().map(|x|x.unwrap()).filter(|(k,_)|match seek{None=>true,Some(z)=>if skip{k.as_slice()>z.as_ref()}else{k.as_slice()>=z.as_ref()}}).take(n).map(Ok).collect::<Vec<_>>();rows.into_iter()}
  fn delete_all(&self,mut writer:DirectDbWriter)->StoreResult<()>{self.cache.remove_all();writer.delete_range(self.prefix.clone(),vec![self.prefix[0]+1])?;Ok(())}
 }
 struct RwLock<T>(std::sync::RwLock<T>);impl<T> RwLock<T>{fn new(x:T)->Self{Self(std::sync::RwLock::new(x))}fn read(&self)->std::sync::RwLockReadGuard<'_,T>{self.0.read().unwrap()}fn write(&self)->std::sync::RwLockWriteGuard<'_,T>{self.0.write().unwrap()}}
 struct CachedDbItem<T>{live_key:Vec<u8>,cached_item:Arc<RwLock<Option<T>>>}
 impl<T:Clone> CachedDbItem<T>{fn new(k:u8,val:Option<T>)->Self{Self{live_key:vec![k],cached_item:Arc::new(RwLock::new(val))}}fn read(&self)->StoreResult<T>{self.cached_item.read().clone().ok_or(StoreError::Missing)}}
 include!("item.rs");
 type UtxoCollectionIterator<'a>=Box<dyn Iterator<Item=Result<(TransactionOutpoint,UtxoEntry),Box<dyn std::error::Error>>>+'a>;
 struct DbUtxoSetStore{db:Arc<DB>,access:CachedDbAccess<UtxoKey,Arc<UtxoEntry>>}
 impl DbUtxoSetStore{fn new(db:Arc<DB>,prefix:u8)->Self{Self{db:db.clone(),access:CachedDbAccess::new(db,prefix)}}}
 include!("utxo_store.rs");
 struct PruningMetaStores{utxo_set:DbUtxoSetStore,utxoset_position_access:CachedDbItem<Hash>,utxoset_stable_flag_access:CachedDbItem<bool>}
 include!("meta.rs");
 struct VirtualStores{utxo_set:DbUtxoSetStore}
 struct PointStore(Hash);impl PointStore{fn pruning_point(&self)->StoreResult<Hash>{Ok(self.0)}}
 #[derive(Clone)]struct Header{utxo_commitment:Hash}
 struct HeaderStore(Hash,Hash);impl HeaderStore{fn get_header(&self,h:Hash)->StoreResult<Header>{if h!=self.0{return Err(StoreError::Missing)}Ok(Header{utxo_commitment:self.1})}}
 #[derive(Debug,Eq,PartialEq)]enum PruningImportError{UnexpectedPruningPoint{expected:Hash,actual:Hash},ImportedMultisetHashMismatch(Hash,Hash)}
 type PruningImportResult<T>=Result<T,PruningImportError>;
 #[derive(Debug)]enum ConsensusError{UnexpectedPruningPoint}
 type ConsensusResult<T>=Result<T,ConsensusError>;
 struct UtxoReference{db:Arc<DB>,pruning_meta_stores:RwLock<PruningMetaStores>,virtual_stores:RwLock<VirtualStores>,pruning_point_store:RwLock<PointStore>,headers_store:HeaderStore,virtual_processor:VirtualProcessor}
 impl UtxoReference{fn new(point:Hash,root:Hash)->Self{let db=Arc::new(DB::default());Self{db:db.clone(),pruning_meta_stores:RwLock::new(PruningMetaStores{utxo_set:DbUtxoSetStore::new(db.clone(),11),utxoset_position_access:CachedDbItem::new(12,None),utxoset_stable_flag_access:CachedDbItem::new(60,None)}),virtual_stores:RwLock::new(VirtualStores{utxo_set:DbUtxoSetStore::new(db.clone(),27)}),pruning_point_store:RwLock::new(PointStore(point)),headers_store:HeaderStore(point,root),virtual_processor:VirtualProcessor}}}
 macro_rules! info{($($arg:tt)*)=>{}}
 struct Parallel<'a,T>(&'a [T]);struct MapPar<'a,T,F>(&'a [T],F);
 trait ParIter<T>{fn par_iter(&self)->Parallel<'_,T>;}
 impl<T> ParIter<T> for [T]{fn par_iter(&self)->Parallel<'_,T>{Parallel(self)}}
 impl<'a,T> Parallel<'a,T>{fn map<U,F:FnMut(&T)->U>(self,f:F)->MapPar<'a,T,F>{MapPar(self.0,f)}}
 impl<T,U,F:FnMut(&T)->U> MapPar<'_,T,F>{fn reduce(self,identity:impl Fn()->U,op:impl Fn(U,U)->U)->U{self.0.iter().map(self.1).fold(identity(),op)}}
 struct Chunks<T>(Vec<Vec<T>>);trait IterChunks:Iterator+Sized{fn chunks(self,n:usize)->Chunks<Self::Item>{let mut v=vec![];let mut buf=vec![];for x in self{buf.push(x);if buf.len()==n{v.push(std::mem::take(&mut buf))}}if !buf.is_empty(){v.push(buf)}Chunks(v)}}
 impl<I:Iterator> IterChunks for I{}
 impl<T:Clone> IntoIterator for &Chunks<T>{type Item=Vec<T>;type IntoIter=std::vec::IntoIter<Vec<T>>;fn into_iter(self)->Self::IntoIter{self.0.clone().into_iter()}}
 include!("consensus.rs");
 // Original protowire typed conversions on independently decoded prior
 // observed public protobuf. No new prost decoder or live transport.
 #[derive(Debug)]pub enum ConversionError{NoneValue,Invalid}
 impl From<std::array::TryFromSliceError> for ConversionError{fn from(_:std::array::TryFromSliceError)->Self{Self::Invalid}}
 impl From<std::num::TryFromIntError> for ConversionError{fn from(_:std::num::TryFromIntError)->Self{Self::Invalid}}
 mod protowire{
  #[derive(Clone)]pub struct Hash{pub bytes:Vec<u8>}
  #[derive(Clone)]pub struct TransactionId{pub bytes:Vec<u8>}
  #[derive(Clone)]pub struct Outpoint{pub transaction_id:Option<TransactionId>,pub index:u32}
  #[derive(Clone)]pub struct ScriptPublicKey{pub version:u32,pub script:Vec<u8>}
  #[derive(Clone)]pub struct UtxoEntry{pub amount:u64,pub block_daa_score:u64,pub is_coinbase:bool,pub script_public_key:Option<ScriptPublicKey>,pub covenant_id:Option<Hash>}
  #[derive(Clone)]pub struct OutpointAndUtxoEntryPair{pub outpoint:Option<Outpoint>,pub utxo_entry:Option<UtxoEntry>}
  #[derive(Clone)]pub struct PruningPointUtxoSetChunkMessage{pub outpoint_and_utxo_entry_pairs:Vec<OutpointAndUtxoEntryPair>}
 }
 include!("convert.rs");
 fn wire(rows:&[(TransactionOutpoint,UtxoEntry)])->protowire::PruningPointUtxoSetChunkMessage{protowire::PruningPointUtxoSetChunkMessage{outpoint_and_utxo_entry_pairs:rows.iter().map(|(o,e)|protowire::OutpointAndUtxoEntryPair{outpoint:Some(protowire::Outpoint{transaction_id:Some(protowire::TransactionId{bytes:o.transaction_id.0.to_vec()}),index:o.index}),utxo_entry:Some(protowire::UtxoEntry{amount:e.amount,block_daa_score:e.block_daa_score,is_coinbase:e.is_coinbase,script_public_key:Some(protowire::ScriptPublicKey{version:e.script_public_key.version as u32,script:e.script_public_key.script.clone()}),covenant_id:e.covenant_id.map(|x|protowire::Hash{bytes:x.0.to_vec()})})}).collect()}}
 // Deterministic ready-future adapter for original async receiver. No
 // sockets, actual timeout, peer or scheduling reproduced.
 type UtxosetChunk=Vec<(TransactionOutpoint,UtxoEntry)>;
 struct Router(Cell<usize>);impl Router{async fn enqueue(&self,_:Msg)->Result<(),ProtocolError>{self.0.set(self.0.get()+1);Ok(())}}
 struct IncomingRoute(VecDeque<Msg>);impl IncomingRoute{async fn recv(&mut self)->Option<Msg>{self.0.pop_front()}}
 struct Msg{payload:Option<Payload>}
 enum Payload{PruningPointUtxoSetChunk(protowire::PruningPointUtxoSetChunkMessage),DonePruningPointUtxoSetChunks(()),UnexpectedPruningPoint(()),RequestNextPruningPointUtxoSetChunk(RequestNextPruningPointUtxoSetChunkMessage)}
 impl From<&Payload> for u32{fn from(_: &Payload)->Self{0}}
 struct RequestNextPruningPointUtxoSetChunkMessage{}
 #[derive(Debug)]enum ProtocolError{ConsensusError(ConsensusError),UnexpectedMessage(&'static str,Option<u32>),ConnectionClosed,Timeout(u64),Convert(ConversionError)}
 impl From<ConversionError> for ProtocolError{fn from(x:ConversionError)->Self{Self::Convert(x)}}
 const DEFAULT_TIMEOUT:u64=120000;const IBD_BATCH_SIZE:usize=99;
 async fn timeout<T>(_:u64,x:impl Future<Output=T>)->Result<T,()>{Ok(x.await)}
 macro_rules! make_message{($p:path,$x:expr)=>{Msg{payload:Some($p($x))}}}
 fn block_on<T>(f:impl Future<Output=T>)->T{let mut f=std::pin::pin!(f);let mut c=Context::from_waker(Waker::noop());match f.as_mut().poll(&mut c){Poll::Ready(x)=>x,Poll::Pending=>panic!("ready-only semantic receiver")}}
 include!("chunk_stream.rs");
 fn received(chunks:&[Vec<(TransactionOutpoint,UtxoEntry)>])->(Vec<Vec<(TransactionOutpoint,UtxoEntry)>>,usize){
  let router=Router(Cell::new(0));let mut route=IncomingRoute(chunks.iter().map(|c|Msg{payload:Some(Payload::PruningPointUtxoSetChunk(wire(c)))}).chain([Msg{payload:Some(Payload::DonePruningPointUtxoSetChunks(()))}]).collect());
  let mut s=PruningPointUtxosetChunkStream::new(&router,&mut route);let mut out=vec![];while let Some(rows)=block_on(s.next()).unwrap(){out.push(rows)}
  assert_eq!(s.i,chunks.len());assert_eq!(s.utxo_count,chunks.iter().map(Vec::len).sum::<usize>());(out,router.0.get())
 }
 fn physical(c:&UtxoReference,prefix:u8)->Vec<u8>{let a=c.db.rows.borrow();let mut b=vec![];let r:Vec<_>=a.iter().filter(|(k,_)|k[0]==prefix).collect();le(&mut b,r.len()as u64);for(k,v)in r{blob(&mut b,&k[1..]);blob(&mut b,v)}b}
 fn canonical(rows:&[(TransactionOutpoint,UtxoEntry)])->Vec<(TransactionOutpoint,UtxoEntry)>{let mut a=rows.to_vec();a.sort_by_key(|(p,_)|UtxoKey::from(*p).as_ref().to_vec());a}
 fn product(rows:&[(TransactionOutpoint,UtxoEntry)])->MuHash{let mut m=MuHash::new();for(p,e)in rows{m.combine(&MuHash::from_utxo(p,e))}m}
 fn prefix(w:&mut Vec<u8>,s:&UtxoReference,m:&MuHash,count:usize){let mut x=m.clone();le(w,count as u64);put(w,x.finalize());blob(w,&x.serialize());blob(w,&physical(s,11))}
 fn verify_position(c:&UtxoReference,mut m:MuHash,point:Hash,root:Hash,n:usize){assert_eq!(m.finalize(),root);assert!(!c.is_pruning_utxoset_stable());assert!(c.pruning_meta_stores.read().utxoset_position().is_err());
  c.import_pruning_point_utxo_set(point,m).unwrap();assert_eq!(c.pruning_meta_stores.read().utxoset_position().unwrap(),point);assert!(!c.is_pruning_utxoset_stable());
  assert_eq!(physical(c,11),physical(c,27));
  let ev=c.db.events.borrow();assert_eq!(ev[0],Event::Batch(vec![(vec![60],vec![0])]));assert_eq!(ev[1],Event::Clear(11));assert_eq!(ev[2+n],Event::Batch(vec![(vec![12],point.0.to_vec())]));assert_eq!(ev[3+n],Event::Clear(27));assert!(ev[2..2+n].iter().all(|x|matches!(x,Event::Put(k,_) if k[0]==11)));assert!(ev[4+n..].iter().all(|x|matches!(x,Event::Put(k,_) if k[0]==27)));assert_eq!(ev.len(),2*n+4);
 }
 fn new_stage(point:Hash,root:Hash)->UtxoReference{let c=UtxoReference::new(point,root);assert!(c.is_pruning_utxoset_stable());c.clear_pruning_utxo_set();assert!(!c.is_pruning_utxoset_stable());c}
 fn actual(w:&mut Vec<u8>,f:Fixture){
  let rows=canonical(&f.utxos);assert_eq!(rows.iter().map(|(p,_)|p.transaction_id).collect::<Vec<_>>(),f.utxos.iter().map(|(p,_)|p.transaction_id).collect::<Vec<_>>());
  // Original observed capture really was one short chunk + Done.
  let(chunks,acks)=received(&[rows.clone()]);assert_eq!(acks,0);let c=new_stage(f.point,f.utxo);let mut m=MuHash::new();c.append_imported_pruning_point_utxos(&chunks[0],&mut m);
  le(w,f.row);put(w,f.point);put(w,f.utxo);le(w,rows.len()as u64);prefix(w,&c,&m,rows.len());verify_position(&c,m,f.point,f.utxo,rows.len());
  let seek=c.get_pruning_point_utxos(f.point,None,1000,false).unwrap();assert_eq!(seek.len(),rows.len());assert_eq!(seek.iter().map(|(p,e)|{let mut t=Bytes::default();write_utxo(&mut t,e,p);t.0}).collect::<Vec<_>>(),rows.iter().map(|(p,e)|{let mut t=Bytes::default();write_utxo(&mut t,e,p);t.0}).collect::<Vec<_>>());
  // Same genuine row bytes independently repartitioned. Diagnostic
  // fragmentation only, NOT the original fixed-1000 sender transcript.
  let parts=if f.row==206{vec![1,32,64,101]}else{vec![100,250,500,137]};assert_eq!(parts.iter().sum::<usize>(),rows.len());
  let c=new_stage(f.point,f.utxo);let mut m=MuHash::new();let mut p=0;le(w,parts.len()as u64);
  for size in parts{let v=rows[p..p+size].to_vec();let converted:Vec<_>=wire(&v).try_into().unwrap();c.append_imported_pruning_point_utxos(&converted,&mut m);p+=size;le(w,size as u64);prefix(w,&c,&m,p)}
  verify_position(&c,m,f.point,f.utxo,rows.len());
  // The original receiver/importer never enforces sorted row order.
  let mut reversed=rows.clone();reversed.reverse();let c=new_stage(f.point,f.utxo);let mut m=MuHash::new();let(chunks,_)=received(&[reversed]);c.append_imported_pruning_point_utxos(&chunks[0],&mut m);verify_position(&c,m,f.point,f.utxo,rows.len());w.push(1);
  // Duplicate within a chunk: physical key overwrite, multiset counts
  // every wire record and original final preflight refuses.
  let mut dup=rows.clone();dup.push(rows[0].clone());let(chunks,_)=received(&[dup]);let c=new_stage(f.point,f.utxo);let mut m=MuHash::new();c.append_imported_pruning_point_utxos(&chunks[0],&mut m);assert_eq!(c.get_pruning_point_utxos(f.point,None,1000,false).unwrap().len(),rows.len());assert!(matches!(c.import_pruning_point_utxo_set(f.point,m),Err(PruningImportError::ImportedMultisetHashMismatch(..))));assert!(c.pruning_meta_stores.read().utxoset_position().is_err()&&!c.is_pruning_utxoset_stable());assert!(c.db.rows.borrow().keys().all(|k|k[0]!=27));w.push(1);
  // Duplicate across chunk boundary, same original physical/multiset
  // mismatch and no position or virtual-copy marker.
  let(chunks,_)=received(&[rows.clone(),vec![rows[0].clone()]]);let c=new_stage(f.point,f.utxo);let mut m=MuHash::new();for z in chunks{c.append_imported_pruning_point_utxos(&z,&mut m)}assert!(matches!(c.import_pruning_point_utxo_set(f.point,m),Err(PruningImportError::ImportedMultisetHashMismatch(..))));assert!(c.pruning_meta_stores.read().utxoset_position().is_err()&&!c.is_pruning_utxoset_stable());w.push(1);
  let c=new_stage(f.point,f.utxo);let mut m=MuHash::new();c.append_imported_pruning_point_utxos(&rows,&mut m);assert!(matches!(c.import_pruning_point_utxo_set(Hash([0xab;32]),m),Err(PruningImportError::UnexpectedPruningPoint{..})));assert!(c.pruning_meta_stores.read().utxoset_position().is_err());w.push(1);
  // Explicit partial download (no Done or final import): partial staged
  // store remains unstable, no eligible position or virtual state.
  let c=new_stage(f.point,f.utxo);let mut m=MuHash::new();c.append_imported_pruning_point_utxos(&rows[..1],&mut m);assert!(!c.is_pruning_utxoset_stable()&&c.pruning_meta_stores.read().utxoset_position().is_err()&&c.db.rows.borrow().keys().all(|k|k[0]!=27));w.push(1);
  // Actual source row malformed typed wire: missing required outpoint,
  // wrong script-public-key width and wrong nested covenant hash.
  let mut z=wire(&rows[..1]);z.outpoint_and_utxo_entry_pairs[0].outpoint=None;assert!(Vec::<(TransactionOutpoint,UtxoEntry)>::try_from(z).is_err());w.push(1);
  let mut z=wire(&rows[..1]);z.outpoint_and_utxo_entry_pairs[0].utxo_entry.as_mut().unwrap().script_public_key.as_mut().unwrap().version=65536;assert!(Vec::<(TransactionOutpoint,UtxoEntry)>::try_from(z).is_err());w.push(1);
  let mut z=wire(&rows[..1]);z.outpoint_and_utxo_entry_pairs[0].utxo_entry.as_mut().unwrap().covenant_id=Some(protowire::Hash{bytes:vec![0;31]});assert!(Vec::<(TransactionOutpoint,UtxoEntry)>::try_from(z).is_err());w.push(1);
  println!("original actual p{} rows{} one received chunk/{} arithmetic partitions: exact accumulator/position+copy preflight, no stable state, order/duplicates measured",f.row,rows.len(),4);
 }
 fn synthetic(w:&mut Vec<u8>,f:Fixture){
  // Separately synthetic exact 1000 boundary from 987 public archived
  // rows plus thirteen explicitly artificial distinct entries.
  let mut rows=f.utxos.clone();assert_eq!(rows.len(),987);
  for (i,index)in [0u32,1,2,255,256,257,65535,65536,65537,16777216,16777217,u32::MAX-1,u32::MAX].into_iter().enumerate(){
   let p=TransactionOutpoint::new(Hash([0xab;32]),index);let e=UtxoEntry::new(100+i as u64,ScriptPublicKey::from_vec(0,vec![81,i as u8]),f.daa,false,if i==12{Some(Hash([0x5a;32]))}else{None});rows.push((p,e))
  }
  let rows=canonical(&rows);assert_eq!(rows.len(),1000);assert!(rows.windows(2).all(|z|UtxoKey::from(z[0].0).as_ref()<UtxoKey::from(z[1].0).as_ref()));
  let point=Hash([0x44;32]);let root=product(&rows).finalize();let c=new_stage(point,root);let mut m=MuHash::new();let(chunks,ack)=received(&[rows.clone(),vec![]]);assert_eq!((chunks.len(),ack),(2,0));for x in &chunks{c.append_imported_pruning_point_utxos(x,&mut m)}
  assert_eq!(c.get_pruning_point_utxos(point,None,1000,false).unwrap().len(),1000);assert!(c.get_pruning_point_utxos(point,Some(rows[999].0),1000,true).unwrap().is_empty());out_synthetic(w,point,root,&c,&m,1000);
  verify_position(&c,m,point,root,1000);
  // Original receiver accepts Done immediately after a full chunk even
  // without the honest sender's mandatory explicit empty short chunk.
  let(chunks,ack)=received(&[rows]);assert_eq!((chunks.len(),ack),(1,0));w.push(1);
  // Original receive counter recognizes ACK on 99th received chunk
  // even with deliberately noncanonical short fragmentation.
  let(chunks,ack)=received(&vec![vec![];99]);assert_eq!((chunks.len(),ack),(99,1));w.push(1);
  println!("synthetic exact 1000 boundary/empty seek and 99 receiver flow-control counter; no archive state");
 }
 fn out_synthetic(w:&mut Vec<u8>,p:Hash,r:Hash,c:&UtxoReference,m:&MuHash,count:usize){w.extend(b"KBUTXSYN");put(w,p);put(w,r);prefix(w,c,m,count);}
 pub fn run(){
  let args:Vec<_>=std::env::args().collect();assert_eq!(args.len(),3);let t=std::fs::read_to_string(&args[1]).unwrap();let mut it=t.split_whitespace();assert_eq!(next(&mut it),"KBSMTR01");assert_eq!(num(&mut it),2);
  let mut w=b"KBUTXCH1".to_vec();le(&mut w,2);
  let a=read_case(&mut it);actual(&mut w,a);let b=read_case(&mut it);actual(&mut w,b.clone());synthetic(&mut w,b);assert!(it.next().is_none());std::fs::write(&args[2],w).unwrap();
 }
}
fn main(){utxo_batch::run()}
