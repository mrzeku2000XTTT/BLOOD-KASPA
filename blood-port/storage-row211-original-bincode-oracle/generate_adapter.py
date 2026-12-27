#!/usr/bin/env python3
"""Extract original storage-field declarations/binary methods and real fixture values.
Only cryptographic hashing/Rust std/compiler shims, unrelated derives and human paths substituted.
Actual serde 1.0.228 and bincode 1.3.3 are linked, not a manual serializer.
"""
from pathlib import Path
import json,hashlib,sys,struct,itertools
R,ARCH,GD,LAYOUT=map(Path,sys.argv[1:5]);sha=lambda x:hashlib.sha256(x).hexdigest()
def src(x):return (R/x).read_text()
def body_at(text,pos):
 start=text.index('{',pos);d=1;p=start+1
 while d:
  d+=(text[p]=='{')-(text[p]=='}');p+=1
 return start,p
def block(text,label):
 i=text.index(label);a,b=body_at(text,i);return text[i:b]
def decl(text,name):
 i=text.index('pub struct '+name);a,b=body_at(text,i);return text[i:b]
header=src('consensus/core/src/header.rs')
headers=src('consensus/src/model/stores/headers.rs')
ghost=src('consensus/src/model/stores/ghostdag.rs')
hashsrc=src('crypto/hashes/src/lib.rs')
cores=src('consensus/core/src/lib.rs')
ser=src('utils/src/serde_bytes_fixed_ref/ser.rs')
de=src('utils/src/serde_bytes_fixed_ref/de.rs')
uint=src('math/src/uint.rs')
# Exact original fixed hash binary tuple code in Serde macro.
sm=block(ser,'macro_rules! serde_impl_ser_fixed_bytes_ref')
a,b=body_at(sm,sm.index('if serializer.is_human_readable()'))
sm=sm[:a]+'{ return Err(serde::ser::Error::custom("binary-only adapter")); }'+sm[b:]
dm=block(de,'macro_rules! serde_impl_deser_fixed_bytes_ref')
a,b=body_at(dm,dm.index('if deserializer.is_human_readable()'))
dm=dm[:a]+'{ return Err(serde::de::Error::custom("binary-only adapter")); }'+dm[b:]
# Actual original macro token typo in newtype stringify!($i) is irrelevant
# to bincode; explicit name substituted.
dm=dm.replace('stringify!($i)','stringify!($t)')
# Exact original Uint192 binary branches; omit human hex formatter;
# derive macro variables and module paths expanded like native Uint192.
s=block(uint,'impl $crate::uint::serde::Serialize for $name')
a,b=body_at(s,s.index('if serializer.is_human_readable()'))
s=s[:a]+'{ return Err(serde::ser::Error::custom("binary-only adapter")); }'+s[b:]
d=block(uint,'fn deserialize<D: $crate::uint::serde::Deserializer')
a,b=body_at(d,d.index('if deserializer.is_human_readable()'))
d=d[:a]+'{ return Err(serde::de::Error::custom("binary-only adapter")); }'+d[b:]
def subst(s):return s.replace('$crate::uint::serde','serde').replace('$name','Uint192').replace('$n_words','3')
parts=[
"""use serde::{Serialize,Deserialize};
use bincode::Options;
use std::{sync::Arc,collections::{HashMap,HashSet},hash::{Hash as CoreHash,Hasher as CoreHasher,Hasher,BuildHasher}};
#[derive(Clone,Copy,Default,Debug,Eq,PartialOrd,Ord)]
pub struct Hash([u8;32]);
impl AsRef<[u8;32]> for Hash{fn as_ref(&self)->&[u8;32]{&self.0}}
impl From<[u8;32]> for Hash{fn from(v:[u8;32])->Self{Self(v)}}
// Original as_chunks::<8>() is stabilized after the available compiler.
// Equivalent exact 8-byte chunks for this adapter only.
impl Hash{pub fn iter_le_u64(&self)->impl ExactSizeIterator<Item=u64>+'_ {self.0.chunks_exact(8).map(|v|u64::from_le_bytes(v.try_into().unwrap()))}}
""",
block(hashsrc,'impl CoreHash for Hash'),
block(hashsrc,'impl PartialEq for Hash'),
sm,dm,'serde_impl_ser_fixed_bytes_ref!(Hash,32);\nserde_impl_deser_fixed_bytes_ref!(Hash,32);',
'#[derive(Clone,Copy,Default,Debug,Eq,PartialEq)]\npub struct Uint192([u64;3]);\nimpl Uint192{const LIMBS:usize=3;const ZERO:Self=Self([0;3]);}',
subst(s),"impl<'de> serde::Deserialize<'de> for Uint192{"+subst(d)+"}",
'pub type BlueWorkType=Uint192;\npub type BlockLevel=u8;\npub type KType=u16;',
'#[derive(Default,Clone,Copy)]\npub struct BlockHasher(u64);',
block(cores,'impl Hasher for BlockHasher'),
block(cores,'impl BuildHasher for BlockHasher'),
'pub type BlockHashMap<V>=HashMap<Hash,V,BlockHasher>;\npub type HashKTypeMap=Arc<BlockHashMap<KType>>;\npub type BlockHashes=Arc<Vec<Hash>>;',
'#[derive(Clone,Debug,Default,PartialEq,Eq,Serialize,Deserialize)]\npub struct CompressedParents(Vec<(u8, Vec<Hash>)>);',
'impl CompressedParents{'+block(header,'pub fn push(&mut self, parents_at_level: Vec<Hash>)')+'}',
'#[derive(Clone,Debug,Serialize,Deserialize)]\n#[serde(rename_all = "camelCase")]\n'+decl(header,'Header'),
'#[derive(Clone,Serialize,Deserialize)]\n'+decl(headers,'HeaderWithBlockLevel'),
'#[derive(Clone,Copy,Serialize,Deserialize,Debug,PartialEq,Eq)]\n'+decl(headers,'CompactHeaderData'),
block(headers,'impl From<&Header> for CompactHeaderData'),
'#[derive(Clone,Serialize,Deserialize,Default)]\n'+decl(ghost,'GhostdagData'),
'#[derive(Clone,Serialize,Deserialize,Copy,Debug,PartialEq,Eq)]\n'+decl(ghost,'CompactGhostdagData'),
block(ghost,'impl From<&GhostdagData> for CompactGhostdagData'),
]
g=json.loads(GD.read_text());lay=json.loads(LAYOUT.read_text())
a=ARCH.read_bytes();assert sha(a)=='6433399f4bb735394818ce02a6cd92453231846e7685a72791a26cb9398abf25';p=16
want={0,211,320,602,603,604,605,606,607,656,657,658,659};v=[]
for j in range(1200):
 id=a[p:p+32];ln=int.from_bytes(a[p+32:p+40],'little');raw=a[p+40:p+40+ln];p+=40+ln
 assert hashlib.blake2b(raw,key=b'BlockHash',digest_size=32).digest()==id
 if j not in want:continue
 off=10;ps=[]
 for _ in range(int.from_bytes(raw[2:10],'little')):
  n=int.from_bytes(raw[off:off+8],'little');off+=8;ps.append([raw[off+32*k:off+32*k+32].hex()for k in range(n)]);off+=32*n
 roots=[raw[off+32*k:off+32*k+32].hex()for k in range(3)];off+=96
 timestamp,bits,nonce,daa,score,wlen=struct.unpack_from('<QIQQQQ',raw,off);off+=44
 work=raw[off:off+wlen].rjust(24,b'\0');off+=wlen;pruning=raw[off:].hex()
 assert len(raw[off:])==32
 if j==211:assert id.hex()==g['id'] and sha(raw)==g['preimage_digest'] and ps==g['expanded_parents']
 v.append(dict(row=j,id=id.hex(),ver=int.from_bytes(raw[:2],'little'),parents=ps,roots=roots,timestamp=timestamp,bits=bits,nonce=nonce,daa=daa,score=score,work=work.hex(),pruning=pruning))
assert p==len(a) and len(v)==13
def hs(h):return f'h("{h}")'
def vv(xs):return 'vec!['+','.join(map(hs,xs))+']'
def entry(r):
 ps='vec!['+','.join(vv(x)for x in r['parents'])+']'
 root0,root1,root2=map(hs,r['roots'])
 return f''' ({r["row"]}, make_header({hs(r["id"])},{r["ver"]},{ps},{root0},{root1},{root2},{r["timestamp"]},{r["bits"]},{r["nonce"]},{r["daa"]},work("{r["work"]}"),{r["score"]},{hs(r["pruning"])})),'''
parts.append('''
fn bytes(s:&str)->Vec<u8>{s.as_bytes().chunks_exact(2).map(|x|u8::from_str_radix(std::str::from_utf8(x).unwrap(),16).unwrap()).collect()}
fn hex(v:&[u8])->String{v.iter().map(|x|format!("{x:02x}")).collect()}
fn h(s:&str)->Hash{Hash(bytes(s).try_into().unwrap())}
fn work(s:&str)->Uint192{let mut w=bytes(s);w.reverse();let mut v=[0u64;3];for i in 0..3{v[i]=u64::from_le_bytes(w[i*8..i*8+8].try_into().unwrap())};Uint192(v)}
fn make_header(hash:Hash,version:u16,levels:Vec<Vec<Hash>>,hash_merkle_root:Hash,accepted_id_merkle_root:Hash,utxo_commitment:Hash,timestamp:u64,bits:u32,nonce:u64,daa_score:u64,blue_work:BlueWorkType,blue_score:u64,pruning_point:Hash)->Header{
 let mut parents_by_level=CompressedParents::default();for p in levels{parents_by_level.push(p)}
 Header{hash,version,parents_by_level,hash_merkle_root,accepted_id_merkle_root,utxo_commitment,timestamp,bits,nonce,daa_score,blue_work,blue_score,pruning_point}
}
fn strict<T:serde::de::DeserializeOwned>(b:&[u8])->bincode::Result<T>{
 bincode::DefaultOptions::new().with_fixint_encoding().reject_trailing_bytes().with_limit(65536).deserialize(b)
}
fn output_vec(b:&mut Vec<u8>,a:&[Hash]){b.extend((a.len() as u64).to_le_bytes());for x in a{b.extend(x.0)}}
fn compressed_shape(p:&CompressedParents)->bool{
 let mut last=0u8;let mut old:Option<&Vec<Hash>>=None;
 for (n,ps) in &p.0{if *n<=last||old==Some(ps){return false};last=*n;old=Some(ps)};true
}
fn permutations(v:&mut [usize],at:usize,out:&mut Vec<Vec<usize>>){if at==v.len(){out.push(v.to_vec());return};for i in at..v.len(){v.swap(at,i);permutations(v,at+1,out);v.swap(at,i)}}
fn main(){
 let fixtures=vec![
'''+ '\n'.join(map(entry,v))+'''
 ];let mut chosen=None;
 for (row,header) in fixtures{
  let compact:CompactHeaderData=(&header).into();
  let b=bincode::serialize(&compact).unwrap();let back:CompactHeaderData=strict(&b).unwrap();assert_eq!(back,compact);
  assert_eq!(b.len(),28);println!("COMPACT_HEADER_{row}={}",hex(&b));
  if row==211{chosen=Some(header)}
 }
 let header=chosen.unwrap();assert_eq!(header.parents_by_level.0.iter().map(|x|x.0).collect::<Vec<_>>(),vec![1,3,4,5,7]);
 let full=HeaderWithBlockLevel{header:Arc::new(header),block_level:0};
 let b=bincode::serialize(&full).unwrap();println!("HEADER211={}",hex(&b));
 let back:HeaderWithBlockLevel=strict(&b).unwrap();let b2=bincode::serialize(&back).unwrap();assert_eq!(b,b2);assert_eq!(back.header.hash,full.header.hash);
 for i in 0..b.len(){assert!(strict::<HeaderWithBlockLevel>(&b[..i]).is_err())}
 let mut plus=b.clone();plus.push(0);assert!(strict::<HeaderWithBlockLevel>(&plus).is_err());assert!(bincode::deserialize::<HeaderWithBlockLevel>(&plus).is_ok());
 // Deserialize alone does not check compressed runs or cached hash; keep strict semantic gates separate.
 let mut malformed=(*full.header).clone();malformed.parents_by_level.0[0].0=0;
 let malformed=HeaderWithBlockLevel{header:Arc::new(malformed),block_level:0};
 let badbytes=bincode::serialize(&malformed).unwrap();
 let parsed:HeaderWithBlockLevel=strict(&badbytes).unwrap();assert!(!compressed_shape(&parsed.header.parents_by_level));
 let mut rehash=b.clone();rehash[0]^=1;assert!(strict::<HeaderWithBlockLevel>(&rehash).is_ok());
 println!("HEADER_PREFIX_REFUSALS={}",b.len());println!("TRAILING_DEFAULT_ACCEPTS=1");println!("MALFORMED_RLE_DECODE_ACCEPTS=1");println!("CHANGED_HASH_DECODE_ACCEPTS=1");
''')
parts.append(' let blues=Arc::new('+vv(g['blues'])+');let reds=Arc::new('+vv(g['reds'])+');let selected='+hs(g['selected'])+';let score='+str(g['score'])+';let work=work("'+g['work_be']+'");')
parts.append(' let tuples=vec!['+','.join(f'({hs(z["id"])},{z["size"]}u16)'for z in g['sparse'])+'];')
parts.append('''
 let mut perms=Vec::new();permutations(&mut[0usize,1,2,3],0,&mut perms);
 let mut raw_unique=HashSet::new();let mut norm_unique=HashSet::new();let mut truncated=0usize;
 for (i,ordering) in perms.iter().enumerate(){
  let mut map:BlockHashMap<KType>=BlockHashMap::default();for j in ordering{let(k,n)=tuples[*j];assert!(map.insert(k,n).is_none())}
  let gd=GhostdagData{blue_score:score,blue_work:work,selected_parent:selected,mergeset_blues:blues.clone(),mergeset_reds:reds.clone(),blues_anticone_sizes:Arc::new(map.clone())};
  let compact:CompactGhostdagData=(&gd).into();let c=bincode::serialize(&compact).unwrap();assert_eq!(c.len(),64);
  let raw=bincode::serialize(&gd).unwrap();
  let back:GhostdagData=strict(&raw).unwrap();assert_eq!(back.blue_score,score);assert_eq!(back.blue_work,work);assert_eq!(back.selected_parent,selected);assert_eq!(*back.mergeset_blues,*blues);assert_eq!(*back.mergeset_reds,*reds);assert_eq!(*back.blues_anticone_sizes,map);
  // Only the first permutation needs boundary sweep; no repeated expensive builds.
  if i==0 {
   for j in 0..raw.len(){assert!(strict::<GhostdagData>(&raw[..j]).is_err());truncated+=1}
   let mut plus=raw.clone();plus.push(0);assert!(strict::<GhostdagData>(&plus).is_err());
   // HashMap deserializer accepts duplicate keys by overwriting. This is NOT sufficient as a consensus record validator.
   let off=64+8+32*blues.len()+8+32*reds.len();let mut dup=raw.clone();
   dup[off..off+8].copy_from_slice(&(map.len()as u64+1).to_le_bytes());dup.extend(tuples[0].0.0);dup.extend(tuples[0].1.to_le_bytes());
   let decoded:GhostdagData=strict(&dup).unwrap();assert_eq!(decoded.blues_anticone_sizes.len(),map.len());
   println!("DUPLICATE_MAP_DECODE_ACCEPTS=1");println!("COMPACT_GD_211={}",hex(&c));
  }
  let mut norm=b"KBH211G1".to_vec();norm.extend(c);output_vec(&mut norm,&back.mergeset_blues);output_vec(&mut norm,&back.mergeset_reds);
  let mut m:Vec<_>=back.blues_anticone_sizes.iter().map(|(id,size)|(id.0,*size)).collect();m.sort_unstable_by_key(|x|x.0);
  norm.extend((m.len()as u64).to_le_bytes());for (id,size) in m{norm.extend(id);norm.extend(size.to_le_bytes())}
  norm_unique.insert(norm.clone());raw_unique.insert(raw.clone());
  println!("GD_RAW_{i}={}",hex(&raw));println!("GD_NORMALIZED_{i}={}",hex(&norm));
 }
 assert_eq!(norm_unique.len(),1);
 println!("GD_RAW_UNIQUE={}",raw_unique.len());println!("GD_NORMALIZED_UNIQUE={}",norm_unique.len());println!("GD_PREFIX_REFUSALS={truncated}");
}
''')
print('\n'.join(parts))
