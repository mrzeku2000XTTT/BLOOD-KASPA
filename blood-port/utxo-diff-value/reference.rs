#![allow(dead_code)]
// Actual pinned typed declarations (serde attributes omitted) and
// original pre-Toccata From conversions. Manual independent fixed-width
// serializer, NOT actual bincode crate serialization.
use std::{collections::HashMap,io::{self,BufRead}};
type Hash=[u8;32];type TransactionId=Hash;type TransactionIndexType=u32;
#[derive(Debug,Clone,PartialEq,Eq)]struct ScriptPublicKey{version:u16,script:Vec<u8>}
include!("shapes.rs");
type UtxoCollection=HashMap<TransactionOutpoint,UtxoEntry>;
include!("conversion.rs");
fn hx(b:&[u8])->String{b.iter().map(|v|format!("{v:02x}")).collect()}
fn unhex(s:&str)->Vec<u8>{if s=="-"{return vec![]};(0..s.len()).step_by(2).map(|i|u8::from_str_radix(&s[i..i+2],16).unwrap()).collect()}
fn key(k:&TransactionOutpoint)->Vec<u8>{let mut b=k.transaction_id.to_vec();b.extend(k.index.to_le_bytes());b}
fn base(amount:u64,spk:&ScriptPublicKey,daa:u64,cb:bool,b:&mut Vec<u8>){b.extend(amount.to_le_bytes());b.extend(spk.version.to_le_bytes());b.extend((spk.script.len()as u64).to_le_bytes());b.extend(&spk.script);b.extend(daa.to_le_bytes());b.push(cb as u8)}
fn entry(v:&UtxoEntry,legacy:bool,b:&mut Vec<u8>){
 base(v.amount,&v.script_public_key,v.block_daa_score,v.is_coinbase,b);
 if legacy{assert!(v.covenant_id.is_none())}else{match v.covenant_id{None=>b.push(0),Some(x)=>{b.push(1);b.extend(x)}}}
}
type Rows=Vec<(TransactionOutpoint,UtxoEntry)>;
fn side(rows:&Rows,legacy:bool,b:&mut Vec<u8>){b.extend((rows.len()as u64).to_le_bytes());for (k,v)in rows{b.extend(key(k));entry(v,legacy,b)}}
fn wire(a:&Rows,r:&Rows,legacy:bool)->Vec<u8>{let mut b=vec![];side(a,legacy,&mut b);side(r,legacy,&mut b);b}
fn sort(mut r:Rows)->Rows{r.sort_by_cached_key(|(k,_)|key(k));r}
fn shadow(a:&Rows)->HashMap<TransactionOutpoint,PreToccataUtxoEntry>{a.iter().map(|(k,v)|{assert!(v.covenant_id.is_none());(*k,PreToccataUtxoEntry{amount:v.amount,script_public_key:v.script_public_key.clone(),block_daa_score:v.block_daa_score,is_coinbase:v.is_coinbase})}).collect()}
fn rows(it:&mut impl Iterator<Item=String>,n:usize)->Rows{
 (0..n).map(|_|{let s=it.next().unwrap();let v:Vec<&str>=s.split_whitespace().collect();let k=TransactionOutpoint{transaction_id:unhex(v[0]).try_into().unwrap(),index:v[1].parse().unwrap()};let e=UtxoEntry{amount:v[2].parse().unwrap(),script_public_key:ScriptPublicKey{version:v[3].parse().unwrap(),script:unhex(v[4])},block_daa_score:v[5].parse().unwrap(),is_coinbase:v[6]=="1",covenant_id:if v[7]=="-"{None}else{Some(unhex(v[7]).try_into().unwrap())}};(k,e)}).collect()
}
fn main(){
 let mut it=io::stdin().lock().lines().map(|x|x.unwrap());
 while let Some(s)=it.next(){
  let v:Vec<&str>=s.split_whitespace().collect();let legacy=v[0]=="L";let a=rows(&mut it,v[1].parse().unwrap());let r=rows(&mut it,v[2].parse().unwrap());
  let raw=wire(&a,&r,legacy);
  let canonical=wire(&sort(a.clone()),&sort(r.clone()),legacy);
  let migrated=if legacy{
   let d:UtxoDiff=PreToccataUtxoDiff{add:shadow(&a),remove:shadow(&r)}.into();
   assert_eq!(d.add.len(),a.len());assert_eq!(d.remove.len(),r.len());
   wire(&sort(d.add.into_iter().collect()),&sort(d.remove.into_iter().collect()),false)
  }else{canonical.clone()};
  println!("{} {} {}",hx(&raw),hx(&canonical),hx(&migrated))
 }
}
