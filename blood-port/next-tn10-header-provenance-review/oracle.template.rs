// Actual upstream method bodies inserted without modification; bounded
// selected-parent one-edge archive context, unavailable actual windows.
use std::io::{self,BufRead};
type Hash=[u8;32];
#[derive(Debug,Eq,PartialEq)]enum RuleError{UnexpectedHeaderBlueScore(u64,u64),UnexpectedHeaderBlueWork(u64,u64),TimeTooOld(u64,u64),UnexpectedHeaderDaaScore(u64,u64),UnexpectedDifficulty(Hash,u32,u32),PruningViolation(Hash),MissingWindow}
type BlockProcessResult<T>=Result<T,RuleError>;
struct Header{hash:Hash,blue_score:u64,blue_work:u64,timestamp:u64,daa_score:u64,bits:u32}
struct Gd{blue_score:u64,blue_work:u64}
struct HeaderProcessingContext{gd:Gd,known_direct_parents:Vec<Hash>,pruning_point:Hash,block_window_for_past_median_time:Option<Vec<Hash>>,mergeset_non_daa:Option<Vec<Hash>>,block_window_for_difficulty:Option<Vec<Hash>>}
impl HeaderProcessingContext{fn ghostdag_data(&self)->&Gd{&self.gd}}
struct DaaWindow{daa_score:u64,mergeset_non_daa:Vec<Hash>,window:Vec<Hash>}
struct WindowManager;
impl WindowManager{
 fn calc_past_median_time(&self,_:&Gd)->Result<(u64,Vec<Hash>),RuleError>{Err(RuleError::MissingWindow)}
 fn block_daa_window(&self,_:&Gd)->Result<DaaWindow,RuleError>{Err(RuleError::MissingWindow)}
 fn calculate_difficulty_bits(&self,_:&Gd,_:&DaaWindow)->u32{panic!("must not use missing window")}
}
struct Reachability{known:Hash}
impl Reachability{fn is_dag_ancestor_of_any(&self,a:Hash,b:&mut impl Iterator<Item=Hash>)->bool{a==self.known&&b.any(|p|p==self.known)}}
struct HeaderProcessor{window_manager:WindowManager,reachability_service:Reachability}
impl HeaderProcessor{/*BLUE*/ /*MEDIAN*/ /*PRE*/}
fn h(s:&str)->Hash{(0..64).step_by(2).map(|i|u8::from_str_radix(&s[i..i+2],16).unwrap()).collect::<Vec<_>>().try_into().unwrap()}
fn main(){for l in io::stdin().lock().lines(){
 let l=l.unwrap();let mut w=l.split_whitespace();let parent=h(w.next().unwrap());let child=h(w.next().unwrap());let ps=w.next().unwrap().parse::<u64>().unwrap();let pw=w.next().unwrap().parse::<u64>().unwrap();let own=w.next().unwrap().parse::<u64>().unwrap();let score=w.next().unwrap().parse::<u64>().unwrap();let work=w.next().unwrap().parse::<u64>().unwrap();let timestamp=w.next().unwrap().parse::<u64>().unwrap();let daa=w.next().unwrap().parse::<u64>().unwrap();let bits=w.next().unwrap().parse::<u32>().unwrap();
 let mut header=Header{hash:child,blue_score:score,blue_work:work,timestamp,daa_score:daa,bits};
 let p=HeaderProcessor{window_manager:WindowManager,reachability_service:Reachability{known:parent}};
 let mut c=HeaderProcessingContext{gd:Gd{blue_score:ps+1,blue_work:pw+own},known_direct_parents:vec![parent],pruning_point:parent,block_window_for_past_median_time:None,mergeset_non_daa:None,block_window_for_difficulty:None};
 assert_eq!(p.check_blue_score(&mut c,&header),Ok(()));assert_eq!(p.check_blue_work(&mut c,&header),Ok(()));
 assert_eq!(p.check_pruning_violation(&c),Ok(()));
 assert_eq!(p.check_difficulty_and_daa_score(&mut c,&header),Err(RuleError::MissingWindow));
 assert_eq!(p.check_median_timestamp(&mut c,&header),Err(RuleError::MissingWindow));
 header.blue_score+=1;assert!(matches!(p.check_blue_score(&mut c,&header),Err(RuleError::UnexpectedHeaderBlueScore(_, _))));
 header.blue_work+=1;assert!(matches!(p.check_blue_work(&mut c,&header),Err(RuleError::UnexpectedHeaderBlueWork(_, _))));
 c.pruning_point=[0;32];assert!(matches!(p.check_pruning_violation(&c),Err(RuleError::PruningViolation(_))));
 println!("conditional-score-work-ancestry-pass|missing-daa-pmt-refused|score-work-prune-negatives-refused");
}}
