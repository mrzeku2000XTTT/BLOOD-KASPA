// Deterministic in-memory cache backing only; actual typed wrapper
// methods extracted unchanged (model omits original random size policy).
#[derive(Clone)]struct MockBacking{data:Arc<RwLock<HashMap<Hash,Arc<BlockWindowHeap>>>>,probes:Arc<std::sync::Mutex<Vec<Hash>>>}
impl MockBacking{
 fn new()->Self{Self{data:Arc::new(RwLock::new(HashMap::new())),probes:Arc::new(std::sync::Mutex::new(vec![]))}}
 fn contains_key(&self,key:&Hash)->bool{self.data.read().unwrap().contains_key(key)}
 fn get(&self,key:&Hash)->Option<Arc<BlockWindowHeap>>{self.probes.lock().unwrap().push(*key);self.data.read().unwrap().get(key).cloned()}
 fn remove(&self,key:&Hash)->Option<Arc<BlockWindowHeap>>{self.data.write().unwrap().remove(key)}
 fn insert(&self,key:Hash,w:Arc<BlockWindowHeap>){self.data.write().unwrap().insert(key,w);}
}
#[derive(Clone)]struct Cache{inner:MockBacking}
impl Cache{
 fn new()->Self{Self{inner:MockBacking::new()}}
 fn peek(&self,h:Hash)->Option<Arc<BlockWindowHeap>>{self.inner.data.read().unwrap().get(&h).cloned()}
 fn count(&self)->u64{self.inner.data.read().unwrap().len()as u64}
 fn probes(&self,ix:&HashMap<Hash,u64>)->Vec<u64>{self.inner.probes.lock().unwrap().drain(..).map(|h|ix[&h]).collect()}
}
include!("cache_wrapper.rs");
