// Actual pinned OpMerkleFold body inserted by verify.py. Python supplies
// independent hash-library calls only; the compiled Rust owns fold/control flow.
use std::{io::{self,BufRead,BufReader,Write},collections::VecDeque,process::{Command,Stdio,Child,ChildStdin,ChildStdout},cell::RefCell};
#[derive(Debug)] enum TxScriptError{InvalidOpcode(String),InvalidState(String),Resource}
type R<T>=Result<T,TxScriptError>;
#[derive(Copy,Clone)] struct ScriptUnits(u64);
#[derive(Copy,Clone)] enum HashOpcodePricing {Blake2b,Blake2s,Blake3,Sha256}
/*PRICE_CONSTANTS*/
impl HashOpcodePricing{
 /*STEP_PRICE*/
 fn hash(self,parts:[&[u8];3])->Vec<u8>{
   let msg:Vec<u8>=parts.iter().flat_map(|p|p.iter().copied()).collect();
   HASH_HELPER.with_borrow_mut(|h|{
    let h=h.as_mut().expect("independent helper started");
    writeln!(h.input,"{} {}",self as u8,hex(&msg)).unwrap();h.input.flush().unwrap();
    let mut line=String::new();h.output.read_line(&mut line).unwrap();
    let data=unhex(line.trim());assert_eq!(data.len(),32);data
   })
 }
}
struct HashHelper {child:Child,input:ChildStdin,output:BufReader<ChildStdout>}
thread_local!{static HASH_HELPER:RefCell<Option<HashHelper>>=const{RefCell::new(None)}}
fn hex(b:&[u8])->String{if b.is_empty(){return "-".into()}b.iter().map(|x|format!("{x:02x}")).collect()}
fn unhex(s:&str)->Vec<u8>{if s=="-"{return vec![]}(0..s.len()).step_by(2).map(|i|u8::from_str_radix(&s[i..i+2],16).unwrap()).collect()}
struct Stack{raw:VecDeque<Vec<u8>>,ints:VecDeque<i64>,out:Vec<u8>}
impl Stack{
 fn pop_items<const N:usize>(&mut self)->R<[i64;N]>{Ok(std::array::from_fn(|_|self.ints.pop_front().unwrap()))}
 fn pop_raw<const N:usize>(&mut self)->R<[Vec<u8>;N]>{Ok(std::array::from_fn(|_|self.raw.pop_front().unwrap()))}
 fn push(&mut self,v:Vec<u8>)->R<()>{self.out=v;Ok(())}
}
struct Vm{pq_opcodes_enabled:bool,dstack:Stack,budget:u64,charged:u64}
impl Vm{fn consume_script_units(&mut self,x:ScriptUnits)->R<()>{if x.0>self.budget{return Err(TxScriptError::Resource)}self.charged=x.0;Ok(())}}
#[derive(Debug)] struct Engine;
impl Engine{fn fold(&self,vm:&mut Vm)->R<()>{/*UPSTREAM_BODY*/}}
fn main(){
 let args:Vec<String>=std::env::args().collect();
 let mut child=Command::new(&args[1]).arg(&args[2]).stdin(Stdio::piped()).stdout(Stdio::piped()).spawn().unwrap();
 let input=child.stdin.take().unwrap();let output=BufReader::new(child.stdout.take().unwrap());
 HASH_HELPER.with_borrow_mut(|h|*h=Some(HashHelper{child,input,output}));
 for l in io::stdin().lock().lines(){
   let line=l.unwrap();let w:Vec<&str>=line.split_whitespace().collect();
   assert_eq!(w.len(),8);
   let ints=VecDeque::from([w[1].parse::<i64>().unwrap(),w[2].parse().unwrap(),w[3].parse().unwrap()]);
   let raw=VecDeque::from([unhex(w[4]),unhex(w[5]),unhex(w[6])]);
   let mut vm=Vm{pq_opcodes_enabled:w[0]=="1",dstack:Stack{raw,ints,out:vec![]},budget:w[7].parse().unwrap(),charged:0};
   let code=match Engine.fold(&mut vm){Ok(())=>0,Err(TxScriptError::InvalidOpcode(_))=>1,Err(TxScriptError::InvalidState(_))=>2,Err(TxScriptError::Resource)=>3};
   println!("{code} {} {}",vm.charged,hex(&vm.dstack.out));
 }
 HASH_HELPER.with_borrow_mut(|h|{
  let mut h=h.take().unwrap();drop(h.input);
  assert!(h.child.wait().unwrap().success());
 })
}
