// Substituted pinned source; data stack supplies typed fixture operands, not script bytes.
// Boundary reached => Stop, never pretend a cryptographic digest/signature succeeded.
use std::{io::{self,BufRead},collections::VecDeque};
#[derive(Debug)]
pub enum TxScriptError{
 InvalidOpcode(String), InvalidSphincsPlusParameterSet(i64), InvalidWotsCParameterSet(i64),
 InvalidState(String), NotATransactionInput, InvalidSigHashTypeLength(usize), InvalidSigHashType(u8),
 InvalidWotsCPublicKeyLength(usize), InvalidWotsCSignatureLength(usize), Resource, Stop
}
type R<T>=Result<T,TxScriptError>;
#[derive(Copy,Clone)] struct ScriptUnits(u64);
/*SPHINCS*/
/*SIGHASH*/
/*WOTS_LENGTHS*/
/*PRICING*/
#[derive(Copy,Clone)] enum HashOpcodePricing{Blake2b,Blake2s,Blake3,Sha256}
/*CHAIN_PRICE*/
struct Stack { raw:VecDeque<Vec<u8>>, ints:VecDeque<i64> }
impl Stack {
 fn pop_raw<const N:usize>(&mut self)->R<[Vec<u8>;N]>{Ok(std::array::from_fn(|_|self.raw.pop_front().unwrap()))}
 fn pop_items<const N:usize>(&mut self)->R<[i64;N]>{Ok(std::array::from_fn(|_|self.ints.pop_front().unwrap()))}
}
enum ScriptSource {TxInput{tx:(),idx:u64},Free}
struct Vm { pq_opcodes_enabled:bool, script_source:ScriptSource, dstack:Stack, budget:u64, charged:u64 }
impl Vm { fn consume_script_units(&mut self,i:ScriptUnits)->R<()> {
 if i.0>self.budget{return Err(TxScriptError::Resource)}self.charged=i.0; Ok(())
}}
#[derive(Debug)] struct Engine;
impl Engine {
 fn sphincs(&self,vm:&mut Vm)->R<()> {/*SPHINCS_BODY*/Err(TxScriptError::Stop)}
 fn sighash(&self,vm:&mut Vm)->R<()> {/*SIGHASH_BODY*/Err(TxScriptError::Stop)}
 fn wots(&self,vm:&mut Vm)->R<()> {/*WOTS_BODY*/Err(TxScriptError::Stop)}
 fn merkle(&self,vm:&mut Vm)->R<()> {/*MERKLE_BODY*/Err(TxScriptError::Stop)}
 fn activation(&self,vm:&mut Vm,op:u8)->R<()>{
 match op {/*ACTIVATION*/_=>unreachable!()}
 Err(TxScriptError::Stop)
 }
}
fn main(){
 for l in io::stdin().lock().lines(){
 let ws:Vec<i128>=l.unwrap().split_whitespace().map(|x|x.parse().unwrap()).collect();
 let (en,kind)=(ws[1]!=0,ws[0] as u8);
 let mut vm=Vm{pq_opcodes_enabled:en,script_source:ScriptSource::Free,dstack:Stack{raw:VecDeque::new(),ints:VecDeque::new()},budget:0,charged:0};
 let e=Engine;
 let r=match kind{
 0=>{if ws[2]!=0{vm.script_source=ScriptSource::TxInput{tx:(),idx:0}}
 vm.dstack.raw.push_back(vec![ws[4] as u8;ws[3] as usize]); e.sighash(&mut vm)}
 1=>{vm.dstack.ints.push_back(ws[2] as i64);vm.dstack.raw.extend([vec![],vec![0;ws[3] as usize],vec![]]);vm.budget=ws[4] as u64;e.sphincs(&mut vm)}
 2=>{vm.dstack.ints.push_back(ws[2] as i64);vm.dstack.raw.extend([vec![0;ws[5] as usize],vec![0;ws[3] as usize],vec![0;ws[4] as usize]]);vm.budget=ws[6] as u64;e.wots(&mut vm)}
 3=>{vm.dstack.ints.extend([ws[2] as i64,ws[3] as i64,ws[4] as i64]);vm.dstack.raw.extend([vec![0;ws[5] as usize],vec![0;ws[6] as usize],vec![0;ws[7] as usize]]);vm.budget=ws[8] as u64;e.merkle(&mut vm)}
 4=>e.activation(&mut vm,ws[2] as u8),
 _=>unreachable!()
 };
 let reason=match r.expect_err("no execution can succeed") {
 TxScriptError::InvalidOpcode(_)=>1,TxScriptError::InvalidSphincsPlusParameterSet(_)|TxScriptError::InvalidWotsCParameterSet(_)=>2,TxScriptError::NotATransactionInput=>3,
 TxScriptError::InvalidSigHashTypeLength(_)=>4,TxScriptError::InvalidSigHashType(_)=>5,
 TxScriptError::InvalidState(_) if kind==3=>11,TxScriptError::InvalidState(_)=>6,
 TxScriptError::InvalidWotsCPublicKeyLength(_)=>7,TxScriptError::InvalidWotsCSignatureLength(_)=>8,
 TxScriptError::Resource=>9,TxScriptError::Stop=>10,
 };
 println!("{} {}",reason,vm.charged);
 }
}
