use std::io::{self,BufRead};
type Hash=usize;
struct Header{pruning_point:Hash}
struct Headers{scores:Vec<u64>,points:Vec<Hash>}
impl Headers{fn get_blue_score(&self,h:Hash)->Option<u64>{self.scores.get(h).copied()}fn get_header(&self,h:Hash)->Option<Header>{self.points.get(h).map(|x|Header{pruning_point:*x})}}
struct Samples(Vec<Hash>);impl Samples{fn pruning_sample_from_pov(&self,h:Hash)->Option<Hash>{self.0.get(h).copied()}}
struct CompactGhostdagData{selected_parent:Hash,blue_score:u64}
struct PruningPointReply{pruning_sample:Hash,pruning_point:Hash}
struct Processor{pruning_depth:u64,finality_depth:u64,pruning_samples_steps:u64,genesis_hash:Hash,headers_store:Headers,pruning_samples_store:Samples}
impl Processor{/*METHODS*/}
fn main(){
 let l=io::stdin().lock().lines().map(|s|{let s=s.unwrap();let x:Vec<_>=s.split_whitespace().map(|n|n.parse::<u64>().unwrap()).collect();(x[0],x[1]as usize,x[2]as usize)}).collect::<Vec<_>>();
 let mut p=Processor{pruning_depth:450,finality_depth:200,pruning_samples_steps:3,genesis_hash:0,headers_store:Headers{scores:l.iter().map(|x|x.0).collect(),points:l.iter().map(|x|x.2).collect()},pruning_samples_store:Samples(vec![0])};
 for i in 1..l.len(){let r=p.expected_header_pruning_point(CompactGhostdagData{selected_parent:l[i].1,blue_score:l[i].0});assert_eq!(r.pruning_point,l[i].2);println!("{} {}",r.pruning_sample,r.pruning_point);p.pruning_samples_store.0.push(r.pruning_sample)}
}
