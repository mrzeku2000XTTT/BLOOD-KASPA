// Independent source-derived fixed-int binary framing adapter. Exact original
// SeqCommit trait method bodies and VirtualState conversion are included.
#![allow(dead_code)]
use std::{fmt,io::{self,BufRead}};
#[derive(Clone,Copy,Debug,Default,PartialEq,Eq)]struct Hash([u8;32]);
#[derive(Clone)]struct UtxoDiff(Vec<u8>);
#[derive(Clone)]struct PreToccataUtxoDiff{legacy:Vec<u8>,projected:Vec<u8>}
impl From<PreToccataUtxoDiff> for UtxoDiff{fn from(s:PreToccataUtxoDiff)->Self{Self(s.projected)}}
type BlueWorkType=[u64;3];type BlockHashes=Vec<Hash>;type HashKTypeMap=Vec<(Hash,u16)>;type BlockHashMap<T>=Vec<(Hash,T)>;type BlockHashSet=Vec<Hash>;type U3072=[u64;48];
#[derive(Clone)]struct ScriptPublicKey{version:u16,script:Vec<u8>}
mod de{pub trait Error:Sized{fn invalid_length<V>(_:usize,_:&V)->Self;}}
use de::Error as _;
trait Serialize{fn serialize<S:Serializer>(&self,s:S)->Result<S::Ok,S::Error>;}
trait Serializer:Sized{
 type Ok;type Error;
 fn collect_seq<I>(self,s:I)->Result<Self::Ok,Self::Error>where I:IntoIterator,I::Item:Serialize;
 fn hash(self,h:&Hash)->Result<Self::Ok,Self::Error>;
}
trait Deserialize<'de>:Sized{fn deserialize<D:Deserializer<'de>>(d:D)->Result<Self,D::Error>;}
trait Deserializer<'de>:Sized{type Error:de::Error;fn deserialize_seq<V:Visitor<'de>>(self,v:V)->Result<V::Value,Self::Error>;fn hash(self)->Result<Hash,Self::Error>;}
trait SeqAccess<'de>{type Error:de::Error;fn next_element<T:Deserialize<'de>>(&mut self)->Result<Option<T>,Self::Error>;}
trait Visitor<'de>:Sized{type Value;fn expecting(&self,f:&mut fmt::Formatter)->fmt::Result;fn visit_seq<A:SeqAccess<'de>>(self,s:A)->Result<Self::Value,A::Error>;}
impl Serialize for &Hash{fn serialize<S:Serializer>(&self,s:S)->Result<S::Ok,S::Error>{s.hash(self)}}
impl<'de> Deserialize<'de> for Hash{fn deserialize<D:Deserializer<'de>>(d:D)->Result<Self,D::Error>{d.hash()}}
#[derive(Debug,PartialEq,Eq)]enum Err{Short,InvalidLength}
impl de::Error for Err{fn invalid_length<V>(_:usize,_:&V)->Self{Self::InvalidLength}}
struct Bin<'a>(&'a mut Vec<u8>);
impl Serializer for Bin<'_>{type Ok=();type Error=Err;
 fn collect_seq<I:IntoIterator>(self,s:I)->Result<(),Err>where I::Item:Serialize{let a=s.into_iter().collect::<Vec<_>>();put64(self.0,a.len()as u64);for x in a{x.serialize(Bin(self.0))?}Ok(())}
 fn hash(self,h:&Hash)->Result<(),Err>{self.0.extend(h.0);Ok(())}
}
struct Reader<'a>(&'a mut &'a [u8]); // used below with separate lifetimes to avoid overcapture
struct ReadBin<'a,'b>{raw:&'a mut &'b [u8]}
struct Seq<'a,'b>{raw:&'a mut &'b [u8],left:u64}
impl<'de> Deserializer<'de> for ReadBin<'_, 'de>{type Error=Err;
 fn deserialize_seq<V:Visitor<'de>>(self,v:V)->Result<V::Value,Err>{if self.raw.len()<8{return Err(Err::Short)}let n=u64::from_le_bytes(self.raw[..8].try_into().unwrap());*self.raw=&self.raw[8..];v.visit_seq(Seq{raw:self.raw,left:n})}
 fn hash(self)->Result<Hash,Err>{if self.raw.len()<32{return Err(Err::Short)}let h=Hash(self.raw[..32].try_into().unwrap());*self.raw=&self.raw[32..];Ok(h)}
}
impl<'de> SeqAccess<'de> for Seq<'_, 'de>{type Error=Err;fn next_element<T:Deserialize<'de>>(&mut self)->Result<Option<T>,Err>{if self.left==0{return Ok(None)}self.left-=1;Ok(Some(T::deserialize(ReadBin{raw:self.raw})?))}}
include!("seq.rs");
include!("records.rs");
include!("conversion.rs");
fn put64(b:&mut Vec<u8>,n:u64){b.extend(n.to_le_bytes())}
fn hash(n:u8)->Hash{Hash([n;32])}
fn hashes(b:&mut Vec<u8>,v:&[Hash]){put64(b,v.len()as u64);for h in v{b.extend(h.0)}}
fn prefix(b:&mut Vec<u8>,parents:&[Hash],g:&GhostdagData,daa:u64,bits:u32,median:u64,m:&MuHash){
 hashes(b,parents);put64(b,g.blue_score);for x in g.blue_work{put64(b,x)};b.extend(g.selected_parent.0);hashes(b,&g.mergeset_blues);hashes(b,&g.mergeset_reds);put64(b,g.blues_anticone_sizes.len()as u64);for(h,k)in&g.blues_anticone_sizes{b.extend(h.0);b.extend(k.to_le_bytes())}
 put64(b,daa);b.extend(bits.to_le_bytes());put64(b,median);for x in m.numerator{put64(b,x)}for x in m.denominator{put64(b,x)}
}
fn suffix(b:&mut Vec<u8>,r:&BlockHashMap<BlockRewardData>,non:&BlockHashSet){put64(b,r.len()as u64);for(h,x)in r{b.extend(h.0);put64(b,x.subsidy);put64(b,x.total_fees);b.extend(x.script_public_key.version.to_le_bytes());put64(b,x.script_public_key.script.len()as u64);b.extend(&x.script_public_key.script)}hashes(b,non)}
fn legacy(v:&PreToccataVirtualState)->Vec<u8>{let mut b=vec![];prefix(&mut b,&v.parents,&v.ghostdag_data,v.daa_score,v.bits,v.past_median_time,&v.multiset);b.extend(&v.utxo_diff.legacy);hashes(&mut b,&v.accepted_id_digests);suffix(&mut b,&v.mergeset_rewards,&v.mergeset_non_daa);b}
fn current(v:&VirtualState,empty:bool)->Vec<u8>{let mut b=vec![];prefix(&mut b,&v.parents,&v.ghostdag_data,v.daa_score,v.bits,v.past_median_time,&v.multiset);b.extend(&v.utxo_diff.0);if empty{put64(&mut b,0)}else{v.seq_commit.serialize(Bin(&mut b)).unwrap()};suffix(&mut b,&v.mergeset_rewards,&v.mergeset_non_daa);b}
fn fixture(non:bool,digests:Vec<Hash>,legacy:Vec<u8>,projected:Vec<u8>)->PreToccataVirtualState{
 let (parents,g,daa,bits,median,num,den,r,set)=if !non{
 let mut one=[0u64;48];one[0]=1;(vec![hash(0x77)],GhostdagData{blue_score:0,blue_work:[0;3],selected_parent:hash(0),mergeset_blues:vec![],mergeset_reds:vec![],blues_anticone_sizes:vec![]},999,0x1f00ffff,1700000000,one,one,vec![],vec![])
 }else{
 let mut n=[0u64;48];let mut d=n;n[0]=0x12345678;n[47]=3;d[0]=0xabcdef;d[47]=4;
 (vec![hash(0x99),hash(0x7c)],GhostdagData{blue_score:123,blue_work:[0x0102030405060708,0xf0e0d0c0b0a09080,17],selected_parent:hash(0x22),mergeset_blues:vec![hash(0x31),hash(0x30)],mergeset_reds:vec![hash(0x44)],blues_anticone_sizes:vec![(hash(0x31),9),(hash(0x30),65535)]},1234,0x1e00ffff,1710000000,n,d,vec![(hash(0x51),BlockRewardData{subsidy:123,total_fees:456,script_public_key:ScriptPublicKey{version:0,script:vec![0x51,0x52,0x53]}}),(hash(0x50),BlockRewardData{subsidy:u64::MAX,total_fees:1,script_public_key:ScriptPublicKey{version:65535,script:vec![]}})],vec![hash(0x44),hash(0x22)])
 };PreToccataVirtualState{parents,ghostdag_data:g,daa_score:daa,bits,past_median_time:median,multiset:MuHash{numerator:num,denominator:den},utxo_diff:PreToccataUtxoDiff{legacy,projected},accepted_id_digests:digests,mergeset_rewards:r,mergeset_non_daa:set}
}
fn unhex(s:&str)->Vec<u8>{(0..s.len()).step_by(2).map(|i|u8::from_str_radix(&s[i..i+2],16).unwrap()).collect()}
fn hx(b:&[u8])->String{b.iter().map(|x|format!("{x:02x}")).collect()}
fn main(){for l in io::stdin().lock().lines(){
 let l=l.unwrap();let a=l.split_whitespace().collect::<Vec<_>>();let islegacy=a[0]=="1";let non=a[1]=="1";let count:usize=a[2].parse().unwrap();
 let digests=match count{0=>vec![],1=>vec![hash(if islegacy{0x88}else{0x10})],2=>vec![hash(0x11),hash(0x22)],_=>panic!()};
 let f=fixture(non,digests,unhex(a[3]),unhex(a[4]));
 if islegacy{let raw=legacy(&f);let v=VirtualState::from(f);println!("{} {}",hx(&raw),hx(&current(&v,false)))}else{let v=VirtualState::from(f);println!("{} {}",hx(&current(&v,count==0)),hx(&current(&v,false)))}
 }
 for count in [0,1,2]{let mut b=vec![];put64(&mut b,count);for _ in 0..count{b.extend([0x55;32])};let mut data=b.as_slice();let v=SeqCommit::deserialize(ReadBin{raw:&mut data});if count==2{assert_eq!(v,Err(Err::InvalidLength))}else{let v=v.unwrap();assert_eq!(v.0,hash(if count==0{0}else{0x55}));let mut out=vec![];v.serialize(Bin(&mut out)).unwrap();assert_eq!(out.len(),40)}}
 println!("SEQ_CONTROL_OK")
}
