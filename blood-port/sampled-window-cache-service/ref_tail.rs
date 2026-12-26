fn main(){
 let args:Vec<_>=std::env::args().collect();let t=std::fs::read_to_string(&args[1]).unwrap();let mut i=t.split_whitespace();assert_eq!(i.next(),Some("KBSWCREF"));let n=num(&mut i);assert_eq!(n,321);
 struct Input{h:Header,sp:u64,b:Vec<u64>,r:Vec<u64>}
 let mut keys=vec![];let mut src=vec![];
 for row in 0..n{
  let hash=Hash(behex(i.next().unwrap()));keys.push(hash);let work=Uint192::from_be_bytes(behex(i.next().unwrap()));let score=num(&mut i);let timestamp=num(&mut i);let daa=num(&mut i);let bits=num(&mut i)as u32;let sp=num(&mut i);let b=vecn(&mut i,n);let r=vecn(&mut i,n);assert!(b.iter().chain(r.iter()).all(|q|*q<row));src.push(Input{h:Header{hash,work,score,timestamp,daa,bits,pruning_point:Hash([0;32]),parents:vec![]},sp,b,r});
 }
 let ix:HashMap<_,_>=keys.iter().copied().enumerate().map(|(i,h)|(h,i as u64)).collect();let s=Store::new();
 for x in &src{let sp=if x.sp==65535{ORIGIN}else{keys[x.sp as usize]};s.add(x.h.clone(),GhostdagData{blue_score:x.h.score,blue_work:x.h.work,selected_parent:sp,mergeset_blues:Arc::new(ids(&x.b,&keys)),mergeset_reds:Arc::new(ids(&x.r,&keys)),blues_anticone_sizes:Arc::new(HashMap::new())});}
 let genesis=GenesisBlock{hash:keys[0],bits:src[0].h.bits,timestamp:src[0].h.timestamp};let a=Arc::new(s.clone());let dc=Cache::new();let pc=Cache::new();let max=Uint256::from_be_bytes({let mut v=[255;32];v[0]=127;v});let wm=WM::new(&genesis,a.clone(),a.clone(),a,Arc::new(dc.clone()),Arc::new(pc.clone()),max,1000,32,16,2,27,10);
 let n=num(&mut i);let mut out=b"KBSWCOUT".to_vec();le(&mut out,n);
 for _ in 0..n{
  let op=num(&mut i);let row=num(&mut i);let kind=num(&mut i);let old=num(&mut i);let id=keys[row as usize];let gd=s.get_data(id).unwrap();let bank=if kind==0{&dc}else{&pc};let mut payload=vec![];
  match op {
   0|1=>{
    let prev=bank.peek(gd.selected_parent);let (w,num,nd)=wm.query_exact(&gd,kind);
    let reuse=prev.as_ref().is_some_and(|p|Arc::ptr_eq(p,&w));
    le(&mut payload,num);le(&mut payload,reuse as u64);list(&mut payload,&window_rows(&w,&ix));let mut non:Vec<_>=nd.iter().map(|h|ix[h]).collect();non.sort_unstable();list(&mut payload,&non);
    if op==0{bank.insert(id,w)}
   },
   2=>{let a=dc.remove(&id).is_some();let b=pc.remove(&id).is_some();le(&mut payload,(a||b)as u64);},
   3=>{let x=wm.known_exact(id);le(&mut payload,x)},
   4=>{let before=[dc.contains_key(&id),pc.contains_key(&id)];wm.sink_exact(id,keys[old as usize],&Box::new(gd));let after=[dc.contains_key(&id),pc.contains_key(&id)];let done:Vec<u64>=(0..2).filter(|j|!before[*j]&&after[*j]).map(|j|j as u64).collect();list(&mut payload,&done)},
   _=>panic!()
  }
  for x in [op,row,kind,old,dc.count(),pc.count()]{le(&mut out,x)}out.extend(payload);
  list(&mut out,&dc.probes(&ix));list(&mut out,&pc.probes(&ix));
 }
 assert!(i.next().is_none());std::fs::write(&args[2],out).unwrap()
}
