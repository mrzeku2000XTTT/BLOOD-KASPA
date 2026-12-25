#!/usr/bin/env python3
"""Generate an offline, source-pinned Rust oracle + generate differential Blood tests."""
from pathlib import Path
import argparse, hashlib, re, subprocess
p=argparse.ArgumentParser()
p.add_argument('--repo',type=Path,required=True);p.add_argument('--stage',type=Path,required=True);p.add_argument('--rustc',default='rustc')
a=p.parse_args(); repo=a.repo; stage=a.stage; stage.mkdir(exist_ok=True,parents=True)
def get(path,sha):
    f=(repo/path).read_bytes()
    if hashlib.sha256(f).hexdigest()!=sha: raise ValueError('unpinned source: '+path)
    return f.decode()
keys=get('consensus/smt-store/src/keys.rs','cc80fbbdbe45aa6e5727eacf11d80c4ab866272f5750de46eb728aa602e7ec1f')
rev=get('consensus/smt-store/src/reverse_blue_score.rs','a5cd440dc8dc2e6a63e256ecc0c942a175ac703727cbf480a65f7bfa1045d9a7')
idx=get('consensus/smt-store/src/score_index.rs','dcfa9143d80359a05e61348778bec02d0ba92832b7a0bac835b146d2e136c5fa')
reg=get('database/src/registry.rs','d5b950840bae5aa1a23ab2abb0822a9b6f8ed98249882b342eb6cc7ef11db0f8')
prefix=int(re.search(r'SmtScoreIndex\s*=\s*(\d+),',reg)[1]);assert prefix==74
def block(s,anchor):
    i=s.index(anchor);j=s.index('{',i); level=1
    for k in range(j+1,len(s)):
        if s[k]=='{': level+=1
        if s[k]=='}':
            level-=1
            if level==0:return s[i:k+1]
    raise ValueError(anchor)
out=r"""
#![allow(dead_code)]
use std::cell::RefCell;
#[repr(transparent)] #[derive(Copy,Clone)] pub struct Hash([u8;32]);
impl Hash { fn from_bytes(v:[u8;32])->Self{Self(v)} }
#[repr(transparent)] #[derive(Copy,Clone)] pub struct U64([u8;8]);
impl U64 { fn new(x:u64)->Self{Self(x.to_be_bytes())} }
#[repr(transparent)] #[derive(Copy,Clone)] pub struct U32LE([u8;4]);
impl U32LE { fn new(x:u32)->Self{Self(x.to_le_bytes())} }
#[repr(transparent)] #[derive(Copy,Clone)] pub struct ReverseBlueScore(U64);
"""
out+='impl ReverseBlueScore { '+block(rev,'pub fn new(')+' }\n'
out+='#[repr(u8)] #[derive(Clone,Copy)] '+block(keys,'pub enum ScoreIndexKind')+'\n'
for n,size in [('ScoreIndexKey',42),('BatchedScoreIndexKey',46)]:
    out+='#[repr(C)] #[derive(Clone,Copy)] '+block(keys,'pub struct '+n+' {')+'\n'
    imp=block(keys,'impl '+n+' {')
    out+='impl '+n+' { '+block(imp,'pub fn new(')
    if n=='ScoreIndexKey':out+=block(imp,'pub fn seek_key(')
    out+=' }\n'
    # Using the official field order, exact size, align=1, and initialized byte arrays;
    # equivalent to zerocopy::IntoBytes on these specific structures.
    out+=f"""const _: () = assert!(std::mem::size_of::<{n}>()=={size} && std::mem::align_of::<{n}>()==1);
impl AsRef<[u8]> for {n} {{fn as_ref(&self)->&[u8]{{ unsafe{{std::slice::from_raw_parts(self as *const _ as *const u8,{size})}} }} }}
"""
out+=r"""
enum StoreError { DbError(()) }
type StoreResult<T> = Result<T, StoreError>;
trait DbWriter {fn delete_range(&mut self,from:Vec<u8>,to:Vec<u8>)->Result<(),()>;}
struct DbScoreIndex {prefix:u8}
struct Capture<'a>(&'a RefCell<Option<(Vec<u8>,Vec<u8>)>>);
impl DbWriter for Capture<'_> {fn delete_range(&mut self,l:Vec<u8>,r:Vec<u8>)->Result<(),()>{self.0.replace(Some((l,r)));Ok(())}}
"""
out+='impl DbScoreIndex { '+block(idx,'pub fn delete_range(')+' }\n'
out+=r"""
fn hex(b:&[u8])->String{b.iter().map(|x|format!("{x:02x}")).collect()}
fn main(){
 let store=DbScoreIndex{prefix:74};
 for (i,&s) in [0u64,1,42,255,256,65535,65536, 0x0102030405060708,u64::MAX/2,u64::MAX/2+1,u64::MAX-1,u64::MAX].iter().enumerate(){
  let slot=RefCell::new(None); assert!(store.delete_range(Capture(&slot),s).is_ok());
  let (lo,hi)=slot.into_inner().unwrap();println!("R {s} {} {}",hex(&lo),hex(&hi));
  for t in 0u8..4 {
   let mut h=[0u8;32];if t%2==1 {for j in 0..32{h[j]=(i as u8).wrapping_mul(17).wrapping_add(31-j as u8)}}
   let hash=Hash::from_bytes(h);let kind=if t&1==0 {ScoreIndexKind::LeafUpdate}else{ScoreIndexKind::Structural};
   let batch=match i%3{0=>0u32,1=>u32::MAX,_=>0xa10203ff};
   let v=if t<2{ScoreIndexKey::new(74,s,kind,hash).as_ref().to_vec()}else{BatchedScoreIndexKey::new(74,s,kind,hash,batch).as_ref().to_vec()};
   let mut deletes=String::new();
   for cut in [s.saturating_sub(1),s,s.saturating_add(1)] {
    let slot=RefCell::new(None);assert!(store.delete_range(Capture(&slot),cut).is_ok());let(l,r)=slot.into_inner().unwrap();
    let d=l<=v && v<r;assert_eq!(d,s<=cut);deletes.push(if d{'1'}else{'0'});
   }
   println!("K {s} {} {} {} {} {}",kind as u8,hex(&h),if t<2{"-".into()}else{batch.to_string()},hex(&v),deletes);
  }
 }
}
"""
(stage/'reference.rs').write_text(out)
subprocess.run([a.rustc,'--edition','2024',str(stage/'reference.rs'),'-o',str(stage/'oracle')],check=True)
rs=subprocess.check_output([stage/'oracle'],text=True);(stage/'oracle.tsv').write_text(rs)
def vec(h):return '['+','.join(str(x) for x in bytes.fromhex(h))+']'
b=['namespace kaspa.storage\n']
for i,ln in enumerate(rs.splitlines()):
    x=ln.split();score=int(x[1])
    if x[0]=='R':
        b+=[f'test "range {score}" {{',f' let r = prune_range({score})',f' assert r.from_inclusive == {vec(x[2])}',f' assert r.to_exclusive == {vec(x[3])}','}']
    else:
        _,s,k,h,batch,raw,ds=x;bo='.None' if batch=='-' else f'.Some({batch})'
        b+=[f'test "physical key {i}" {{',f' let raw: Vec<u8> = {vec(raw)}',f' let .Some(v) = decode_key(raw) else {{ assert false; return }}',f' assert v.blue_score == {s}',f' assert v.kind == {k}',f' assert v.block_hash == {vec(h)}',f' assert v.batch == {bo}']
        for cut,d in zip([max(0,score-1),score,min(2**64-1,score+1)],ds):
            b.append(f" assert would_prune(raw,{cut}) == .Some({'true' if d=='1' else 'false'})")
        b+=[' assert encode_key(v) == .Some(raw)','}']
(stage/'oracle_tests.blood').write_text('\n'.join(b)+'\n')
