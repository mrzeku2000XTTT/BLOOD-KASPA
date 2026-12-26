// Read-only original VaryingWindow and hashrate differential adapter.
#[derive(Debug,Eq,PartialEq)]pub enum DifficultyError{UnderMinWindowSizeAllowed(usize,usize),InsufficientWindowData(usize),EmptyTimestampRange}
pub type DifficultyResult<T>=Result<T,DifficultyError>;
struct Values<T>(Option<(T,T)>);impl<T> Values<T>{fn into_option(self)->Option<(T,T)>{self.0}}
trait Extrema:Iterator+Sized{
 fn minmax(self)->Values<Self::Item>where Self::Item:Ord+Clone{
  let mut i=self;let Some(x)=i.next()else{return Values(None)};let(mut lo,mut hi)=(x.clone(),x);
  for x in i{if x<lo{lo=x.clone()}if x>hi{hi=x}}Values(Some((lo,hi)))
 }
}
impl<I:Iterator> Extrema for I{}
#[derive(Debug,Eq,PartialEq)]enum RpcError{WindowSizeExceedingMaximum(u32,u32),WindowSizeExceedingPruningDepth(u32,u64)}
struct Request{window_size:u32,start_hash:Option<Hash>}
struct RpcConfig{unsafe_rpc:bool,depth:u64}
impl RpcConfig{fn pruning_depth(&self)->u64{self.depth}}
struct RpcGate{config:RpcConfig}
include!("rpc_selected.rs");
fn err_rate(r:DifficultyResult<u64>)->(u64,u64){
 match r{Ok(x)=>(0,x),Err(DifficultyError::UnderMinWindowSizeAllowed(_,1000))=>(2,0),Err(DifficultyError::EmptyTimestampRange)=>(3,0),Err(DifficultyError::InsufficientWindowData(_))=>(1,0),_=>panic!()}
}
fn main(){
 let args:Vec<_>=std::env::args().collect();let text=std::fs::read_to_string(&args[1]).unwrap();let mut i=text.split_whitespace();assert_eq!(i.next(),Some("KBVWREF1"));let n=num(&mut i);assert_eq!(n,2);
 let mut out=b"KBVWOUT1".to_vec();le(&mut out,n);
 for _ in 0..n{
  let count=num(&mut i);let dsize=num(&mut i);let sample=num(&mut i);let depth=num(&mut i);
  struct Input{h:Header,sp:u64,b:Vec<u64>,r:Vec<u64>}
  let mut keys=vec![];let mut source=vec![];
  for row in 0..count{
   let id=Hash(behex(i.next().unwrap()));keys.push(id);let work=Uint192::from_be_bytes(behex(i.next().unwrap()));let score=num(&mut i);let timestamp=num(&mut i);let daa=num(&mut i);let bits=num(&mut i)as u32;let sp=num(&mut i);let b=vecn(&mut i,count);let r=vecn(&mut i,count);
   assert!(b.iter().chain(r.iter()).all(|q|*q<row));source.push(Input{h:Header{hash:id,timestamp,bits,score,work,daa,pruning_point:Hash([0;32]),parents:vec![]},sp,b,r});
  }
  let ix:HashMap<_,_>=keys.iter().copied().enumerate().map(|(i,h)|(h,i as u64)).collect();let s=Store::new();for x in &source{
   let sp=if x.sp==65535{ORIGIN}else{keys[x.sp as usize]};s.add(x.h.clone(),GhostdagData{blue_score:x.h.score,blue_work:x.h.work,selected_parent:sp,mergeset_blues:Arc::new(ids(&x.b,&keys)),mergeset_reds:Arc::new(ids(&x.r,&keys)),blues_anticone_sizes:Arc::new(HashMap::new())});
  }
  let genesis=GenesisBlock{hash:keys[0],bits:source[0].h.bits,timestamp:source[0].h.timestamp};let a=Arc::new(s.clone());let dc=Cache::new();let pc=Cache::new();
  // Deliberately poison only DAA/PMT caches: original VaryingWindow never
  // reuses them even at a known selected parent.
  for k in &keys{dc.insert(*k,Arc::new(BlockWindowHeap::new()));pc.insert(*k,Arc::new(BlockWindowHeap::new()));}
  let wm=WM::new(&genesis,a.clone(),a.clone(),a.clone(),Arc::new(dc),Arc::new(pc),Uint256::from_u64(1),1000,dsize as usize,16,sample,27,10);
  let nc=num(&mut i);le(&mut out,nc);
  for _ in 0..nc{
   let at=num(&mut i);let cap=num(&mut i);let gd=s.get_data(keys[at as usize]).unwrap();
   match wm.block_window(&gd,processes::window::WindowType::VaryingWindow(cap as usize)){
    Err(RuleError::InsufficientDaaWindowSize(k))=>{for z in [at,cap,1,1,k as u64,0,0,0,0]{le(&mut out,z)}},
    Ok(w)=>{let rows=window_rows(&w,&ix);let(ratecode,rate)=err_rate(wm.hashrate_reference(&w));
     let (min,max)=if rows.len()<1000{(0,0)}else{let ts:Vec<_>=rows.iter().map(|q|source[*q as usize].h.timestamp).collect();(*ts.iter().min().unwrap(),*ts.iter().max().unwrap())};
     for z in [at,cap,0,ratecode,rows.len()as u64,min,max,rate]{le(&mut out,z)}list(&mut out,&rows)
    }
   }
  }
 }
 let direct=num(&mut i);le(&mut out,direct);
 for k in 0..direct{
  let n=num(&mut i);let mi=num(&mut i);let ma=num(&mut i);let lo=Uint192::from_be_bytes(behex(i.next().unwrap()));let hi=Uint192::from_be_bytes(behex(i.next().unwrap()));
  let s=Store::new();let g=Hash([0xcc;32]);let mut w=BlockWindowHeap::new();
  for j in 0..n{let mut id=[0u8;32];id[..8].copy_from_slice(&j.to_le_bytes());let h=Hash(id);let ts=if j==0{mi}else{ma};let bw=if j==0{hi}else{lo};
   s.add(Header{hash:h,timestamp:ts,bits:0x1e7fffff,score:j,work:bw,daa:j,pruning_point:g,parents:vec![]},GhostdagData{blue_score:j,blue_work:bw,selected_parent:ORIGIN,mergeset_blues:Arc::new(vec![]),mergeset_reds:Arc::new(vec![]),blues_anticone_sizes:Arc::new(HashMap::new())});w.push(Reverse(SortableBlock::new(h,bw)));
  }
  let a=Arc::new(s);let dm=SampledDifficultyManager::new(a.clone(),a,g,0x1e7fffff,Uint256::from_u64(1),661,150,40,100);let(code,rate)=err_rate(dm.estimate_network_hashes_per_second(&w));le(&mut out,code);le(&mut out,rate)
 }
 assert!(i.next().is_none());
 // Same source RPC cap ordering and legacy virtual sentinel normalization.
 for (unsafe_rpc,depth,size,expected,legacy) in [(false,450,10001,1,true),(true,450,10001,2,true),(false,450,451,2,true),(false,1080000,10000,0,true),(false,1080000,10001,1,false),(true,1080000,10001,0,false),(true,1080000,1080001,2,false)]{
  let gate=RpcGate{config:RpcConfig{unsafe_rpc,depth}};let h=if legacy{Hash([255;32])}else{Hash([1;32])};
  let x=gate.bounds_reference(Request{window_size:size,start_hash:Some(h)});
  let code=match x{Ok(q)=>{assert_eq!(q,if legacy{None}else{Some(h)});0},Err(RpcError::WindowSizeExceedingMaximum(_,10000))=>1,Err(RpcError::WindowSizeExceedingPruningDepth(_,d))if d==depth=>2,_=>panic!()};assert_eq!(code,expected);le(&mut out,code)
 }
 // Explicit synthetic controls: true non-DAA eligibility in varying
 // mode and full safe-RPC capacity. Not claimed historical graph.
 for (n,capacity,ds,rate) in [(7u64,10usize,1usize,2u64),(10002,10000,661,40)]{
  let s=Store::new();let keys:Vec<_>=(0..n).map(|j|{let mut b=[0u8;32];b[..8].copy_from_slice(&j.to_le_bytes());Hash(b)}).collect();
  let g=GenesisBlock{hash:keys[0],bits:0x1e7fffff,timestamp:0};
  for j in 0..n{
   let mut sp=if j==0{ORIGIN}else{keys[(j-1)as usize]};let mut score=j;let mut weight=j;let mut daa=j.saturating_sub(1);let mut red=vec![];
   if n==7&&j==5{sp=keys[1];score=2;weight=2;daa=1}
   if n==7&&j==6{sp=keys[4];score=5;daa=4;red.push(keys[5])}
   let h=keys[j as usize];let work=Uint192::from_u64(weight);
   s.add(Header{hash:h,timestamp:j*1000,bits:0x1e7fffff,score,work,daa,pruning_point:g.hash,parents:vec![]},GhostdagData{blue_score:score,blue_work:work,selected_parent:sp,mergeset_blues:Arc::new(if j==0{vec![]}else{vec![sp]}),mergeset_reds:Arc::new(red),blues_anticone_sizes:Arc::new(HashMap::new())});
  }
  let ix:HashMap<_,_>=keys.iter().copied().enumerate().map(|(j,h)|(h,j as u64)).collect();let a=Arc::new(s.clone());
  let wm=WM::new(&g,a.clone(),a.clone(),a,Arc::new(Cache::new()),Arc::new(Cache::new()),Uint256::from_u64(1),100,ds,1,rate,27,100);
  let gd=s.get_data(keys[(n-1)as usize]).unwrap();let w=wm.varying_reference(&gd,capacity).unwrap();let rows=window_rows(&w,&ix);
  if n==7{assert_eq!(rows,vec![1,2,3,4])}else{assert_eq!(rows,(1..10001).collect::<Vec<_>>());assert_eq!(wm.hashrate_reference(&w).unwrap(),1)}
  list(&mut out,&rows);
 }
 std::fs::write(&args[2],out).unwrap()
}
