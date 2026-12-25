// Upstream marked sections are replaced verbatim by verify.py after pin checks.
// The backing store is a test double, not Kaspa's database.
use std::io::{self,BufRead};
type Hash=usize;
type Result<T>=std::result::Result<T,()>;
#[derive(Debug,Clone,Copy)]
struct Interval{start:u64,end:u64}
impl Interval{
/*UPSTREAM_CONTAINS*/
}
trait ReachabilityStoreReader {
    fn get_interval(&self,id:Hash)->Result<Interval>;
    fn get_future_covering_set(&self,id:Hash)->Result<&Vec<Hash>>;
}
struct Store{ranges:Vec<Interval>,cover:Vec<Hash>}
impl ReachabilityStoreReader for Store{
    fn get_interval(&self,id:Hash)->Result<Interval>{self.ranges.get(id).copied().ok_or(())}
    fn get_future_covering_set(&self,id:Hash)->Result<&Vec<Hash>>{if id==0 {Ok(&self.cover)} else {Err(())}}
}
/*UPSTREAM_CHAIN*/
/*UPSTREAM_DAG*/
/*UPSTREAM_SEARCH*/
fn main(){
    for line in io::stdin().lock().lines(){
        let words:Vec<u64>=line.unwrap().split_whitespace().map(|s|s.parse().unwrap()).collect();
        assert!(words.len()>=4 && words.len()%2==0);
        let ranges:Vec<Interval>=words.chunks_exact(2).map(|x|Interval{start:x[0],end:x[1]}).collect();
        let store=Store{cover:(2..ranges.len()).collect(), ranges};
        println!("{}",if is_dag_ancestor_of(&store,0,1).unwrap(){1}else{0});
    }
}
