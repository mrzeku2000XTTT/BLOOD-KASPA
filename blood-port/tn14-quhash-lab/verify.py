#!/usr/bin/env python3
"""Compile exact pinned Rust event/histogram and hash-input functions with
recording hash-state adapters; compare fresh Blood test literals offline."""
import argparse,hashlib,os,re,shutil,subprocess,tempfile
from pathlib import Path
H=Path(__file__).resolve().parent
SHA='ef04fe926ea15f40194b46517a946ba0df110c94eae3241781c43dac9f436ca7'
GIT_BLOB='03e3e4f801c703950048d6c2d4d004736f0a2591'
def block(s,anchor):
    i=s.index(anchor);j=s.index('{',i);level=1
    for k in range(j+1,len(s)):
        if s[k]=='{':level+=1
        elif s[k]=='}':
            level-=1
            if level==0:return s[i:k+1]
    raise ValueError(anchor)
def vec(v):return '['+','.join(map(str,v))+']'
def arr(s):return vec(bytes.fromhex(s))
def rust_source(raw):
    if hashlib.sha256(raw).hexdigest()!=SHA or hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()!=GIT_BLOB:
        raise ValueError('unpinned QuHash source')
    s=raw.decode()
    t=r'''#![allow(dead_code)]
extern crate alloc;
use std::cell::RefCell;
use std::ops::Range;
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
#[repr(transparent)]
pub struct Hash([u8;32]);
impl Hash{
    fn from_bytes(x:[u8;32])->Self{Self(x)}
    pub const fn as_bytes(&self)->&[u8;32]{&self.0}
}
// This is instrumentation, not a hasher: no digest production claim.
#[derive(Clone,Copy,Debug,PartialEq,Eq)]
#[repr(transparent)]
pub struct Hash384([u8;Hash384::SIZE]);
'''
    t+=block(s,'impl Hash384 {')+'\n'
    t+='#[derive(Clone,Copy,Debug,PartialEq,Eq)]\n#[repr(u8)]\n'+block(s,'pub enum EventKind {')+'\n'
    t+='#[derive(Clone,Copy,Debug,PartialEq,Eq)]\n'+re.search(r'pub struct Bucket\(u8\);',s)[0]+'\n'
    t+=block(s,'impl Bucket {')+'\n'
    t+='#[derive(Clone)]\n'+re.search(r'pub struct BucketHistogram\(Vec<u64>\);',s)[0]+'\n'
    t+=re.search(r'pub const BUCKET_COUNT:[^;]+;',s)[0]+'\n'
    t+=block(s,'impl Default for BucketHistogram {')+'\n'
    t+=block(s,'impl BucketHistogram {')+'\n'
    t+='#[derive(Clone,Copy,Debug,PartialEq,Eq)]\n#[repr(C)]\n'+block(s,'pub struct Event {')+'\n'
    t+=block(s,'impl Event {')+'\n'
    t+=r'''
const _: () = assert!(std::mem::size_of::<Event>()==49 && std::mem::align_of::<Event>()==1);
trait AsBytes{fn as_bytes(&self)->&[u8];}
impl AsBytes for [Event]{
    fn as_bytes(&self)->&[u8]{
        // Event fields are initialized, exactly 49 bytes per event, align=1.
        // Equivalent to upstream zerocopy::IntoBytes for this representation.
        unsafe{std::slice::from_raw_parts(self.as_ptr().cast::<u8>(),self.len()*49)}
    }
}
thread_local!{static LAST:RefCell<(Vec<u8>,Vec<u8>)>=RefCell::new((vec![],vec![]));}
struct State{domain:Vec<u8>,input:Vec<u8>}
impl State{
    fn update(&mut self,b:&[u8])->&mut Self{self.input.extend_from_slice(b);self}
}
fn hasher(d:&[u8])->State{State{domain:d.to_vec(),input:vec![]}}
fn capture(s:&State){LAST.with(|last|last.replace((s.domain.clone(),s.input.clone())));}
fn finalize(s:&State)->Hash384{capture(s);Hash384::from_bytes([0;48])}
struct QuHashRoot(State);
impl QuHashRoot{
    fn new()->Self{Self(hasher(b"QuHashRoot recorder"))}
    fn update<A:AsRef<[u8]>>(&mut self,b:A)->&mut Self{self.0.update(b.as_ref());self}
    fn finalize(&self)->Hash{capture(&self.0);Hash::from_bytes([0;32])}
}
'''
    for n in ('PAGE','LINK_FRAME'):
        t+=re.search(r'const '+n+r':[^;]+;',s)[0]+'\n'
    t+=block(s,'trait HasherExtensions {')+'\n'
    t+=block(s,'impl HasherExtensions for State {')+'\n'
    t+=block(s,'impl HasherExtensions for QuHashRoot {')+'\n'
    t+=block(s,'fn page_hash(')+'\n'
    t+=block(s,'pub fn link_frame(')+'\n'
    t+='#[derive(Clone, Copy, Debug, PartialEq, Eq)]\n'+block(s,'pub struct Cursor {')+'\n'
    t+='impl Cursor{'+block(s,'pub fn commitment(')+block(s,'pub fn first_seq(')+'}\n'
    t+=r'''
fn hex(b:&[u8])->String{b.iter().map(|x|format!("{x:02x}")).collect()}
fn emit(label:&str,n:u64){
    LAST.with(|l|{let v=l.borrow();println!("{label} {n} {} {}",hex(&v.0),hex(&v.1));});
}
fn make_event(i:u8,kind:EventKind,d:[u8;48])->Event {
    let mut tx=[0xa5;32];tx[0]=i;
    let tx=Hash::from_bytes(tx);
    let digest=Hash384::from_bytes(d);
    if kind==EventKind::Create{Event::create(tx,digest)}else{Event::spend(tx,digest)}
}
fn main(){
    for i in 0..=255u8{
        for k in [EventKind::Spend,EventKind::Create]{
            let d=std::array::from_fn(|j|(j as u8).wrapping_mul(13).wrapping_add(7));
            let e=make_event(i,k,d);
            assert!(e.kind()==k && e.digest().as_bytes()==&d);
            println!("E {i} {} {} {}",k as u8,e.bucket().index(),hex([e].as_slice().as_bytes()));
        }
    }
    let mut hist=BucketHistogram::default();
    let first=hist.first_nonempty_bucket().unwrap_or(128);assert!(hist.is_empty()&&first==128);
    for i in 0..384usize{
        let put=i<128;
        let b=(i%128*73)%128;
        let bucket=Bucket::from_byte((b*2) as u8);
        let changed=if put {hist.increment(bucket);true}else{hist.try_decrement(bucket)};
        let lo=(i*19)%128;
        let hi=usize::min(128,lo+(i%32));
        assert_eq!(hist.is_empty(),hist.first_nonempty_bucket().is_none());
        println!("H {} {} {} {} {} {} {} {}",if put{1}else{0},b,changed as u8,hist.0[b],
            hist.first_nonempty_bucket().unwrap_or(128),lo,hi,hist.is_range_empty(lo..hi) as u8);
    }
    assert!(hist.is_empty());
    for n in [1usize,2,63,64]{
        let rows=(0..n).map(|i|make_event((i*7) as u8,if i%2==0{EventKind::Create}else{EventKind::Spend},[i as u8;48])).collect::<Vec<_>>();
        let _=page_hash(&rows);emit("P",n as u64);
    }
    for count in [1u64,64,65,0x0102030405060708,u64::MAX]{
        let before=Hash384::from_bytes(std::array::from_fn(|i|i as u8));
        let root=Hash384::from_bytes(std::array::from_fn(|i|(255-i) as u8));
        let _=link_frame(&before,count as usize,&root);emit("L",count);
    }
    let a=Hash384::from_bytes([7;48]);let b=Hash384::from_bytes([19;48]);
    for (i,c) in [
        Cursor{head_hash:a,tail_hash:a,length:0,frame_count:0,skip:0,next_seq:0},
        Cursor{head_hash:a,tail_hash:a,length:0,frame_count:0,skip:0,next_seq:100},
        Cursor{head_hash:a,tail_hash:b,length:63,frame_count:2,skip:5,next_seq:17},
        Cursor{head_hash:a,tail_hash:b,length:63,frame_count:2,skip:5,next_seq:42},
    ].into_iter().enumerate(){
        let _=c.commitment();emit("C",i as u64);println!("S {i} {}",c.first_seq());
    }
}
'''
    return t
def fixtures(output):
    lines=[i.split() for i in output.splitlines()]
    events=[x for x in lines if x[0]=='E']
    assert len(events)==512
    digest=bytes.fromhex(events[0][-1])[1:]
    assert len(digest)==48
    tags=[];buckets=[]
    for _,tx,k,b,raw in events:
        r=bytes.fromhex(raw)
        assert len(r)==49 and r[1:]==digest
        dist=len(tags)
        assert int(tx)==dist//2 and int(k)==dist%2
        tags.append(r[0]);buckets.append(int(b))
    s=['// Freshly generated by compiling pinned Rust methods; no hash output asserted.','namespace kaspa.tn14_quhash']
    s += ['test "actual Rust all 512 event constructors and byte decodes" {',
          'let tags:Vec<u8>='+vec(tags),'let buckets:Vec<u8>='+vec(buckets),'let d:Vec<u8>='+vec(digest),
          '''for i in 0..512{
            let tx=Vec.filled(32,165u8);tx[0]=(i/2).to_u8()
            let k=if i%2==0{Kind.Spend}else{Kind.Create}
            let .Ok(e)=event(k,tx,d) else{assert false;return}
            let want:Vec<u8>=[tags[i]];for b in d{want.push(b)}
            assert encode(e)==want
            assert bucket(e)==buckets[i].to_u64()
            let .Ok(decoded)=decode(want) else{assert false;return}
            assert kind(decoded)==k;assert digest(decoded)==d;assert encode(decoded)==want
          }
        }'''.replace('Kind.Spend','.Spend').replace('Kind.Create','.Create').replace('let k=','let k:Kind=')]
    steps=[list(map(int,x[1:])) for x in lines if x[0]=='H'];assert len(steps)==384
    s+=['test "actual Rust all 384 histogram mutations and ranges" {',
        'let data:Vec<u64>='+vec(sum(steps,[])),
        '''let h=empty_histogram()
        assert first_nonempty(h).is_none()
        assert is_range_empty(h,0,128)==.Ok(true)
        for j in 0..384 {
            let i=j*8;let b=data[i+1];let expected=data[i+2]!=0
            if data[i]==1{assert increment(mut h,b) is .Ok(_)}
            else{assert try_decrement(mut h,b)==.Ok(expected)}
            assert count(h,b)==.Some(data[i+3])
            let first:Option<u64>=if data[i+4]==128{.None}else{.Some(data[i+4])}
            assert first_nonempty(h)==first
            assert is_range_empty(h,data[i+5],data[i+6])==.Ok(data[i+7]!=0)
        }
        assert first_nonempty(h).is_none()
        }''']
    p=[x for x in lines if x[0]=='P'];assert len(p)==4
    for _,n,domain,raw in p:
        assert bytes.fromhex(domain)==b'QuHashPage'
        assert len(bytes.fromhex(raw))==8+int(n)*49
        s += [f'test "page preimage from Rust {n} rows" {{',
              f'let rows:Vec<Event>=[];for i in 0..{n}{{',
              'let tx=Vec.filled(32,0u8);tx[0]=((i*7)&255).to_u8()',
              'let k:Kind=if i%2==0{.Create}else{.Spend}',
              'let .Ok(e)=event(k,tx,Vec.filled(48,i.to_u8())) else{assert false;return};rows.push(e)}',
              'assert page_preimage(rows)==.Ok('+arr(raw)+')','}']
    links=[x for x in lines if x[0]=='L'];assert len(links)==5
    s+=['test "actual link preimages from Rust including u64 edge" {','let a:Vec<u8>='+vec(range(48)),'let b:Vec<u8>='+vec(range(255,207,-1))]
    for _,n,domain,raw in links:
        assert bytes.fromhex(domain)==b'QuHashLinkFrame' and len(bytes.fromhex(raw))==104
        s+=[f'assert link_preimage(a,{n},b)==.Ok({arr(raw)})']
    s+=['}']
    cs=[x for x in lines if x[0]=='C'];ss=[x for x in lines if x[0]=='S'];assert len(cs)==4 and len(ss)==4
    s+=['test "actual cursor preimages ignore only local sequence ordinal" {','let a=Vec.filled(48,7u8);let b=Vec.filled(48,19u8)']
    for j,(_,i,domain,raw) in enumerate(cs):
        assert bytes.fromhex(domain)==b'QuHashRoot recorder' and len(bytes.fromhex(raw))==120
        seq=[0,100,17,42][j];fr=[0,0,2,2][j];length=[0,0,63,63][j];sk=[0,0,5,5][j]
        assert int(ss[j][2])==seq-fr
        t='a' if j<2 else 'b'
        s+=[f'let c{j}=CursorFields{{head:a.clone(),tail:{t}.clone(),length:{length},frames:{fr},skip:{sk},next_seq:{seq}}}',
            f'assert first_seq(c{j})==.Some({ss[j][2]}u64)',f'assert cursor_preimage(c{j})==.Ok({arr(raw)})']
    assert cs[0][-1]==cs[1][-1] and cs[2][-1]==cs[3][-1]
    return '\n'.join(s+['}'])+'\n'
def main():
    p=argparse.ArgumentParser();p.add_argument('--quhash-source',type=Path,required=True);p.add_argument('--rustc',default='rustc')
    p.add_argument('--blood',default='blood');p.add_argument('--engine',choices=['vm','native','both'],default='both')
    p.add_argument('--print-fixtures',action='store_true');a=p.parse_args()
    with tempfile.TemporaryDirectory(prefix='blood-tn14-quhash-') as temp:
        d=Path(temp);o=d/'oracle.rs';o.write_text(rust_source(a.quhash_source.read_bytes()))
        exe=d/'oracle';subprocess.run([a.rustc,'--edition','2024',str(o),'-o',str(exe)],check=True)
        output=subprocess.check_output([str(exe)],text=True)
        want=fixtures(output)
        if a.print_fixtures:print(want,end='');return
        if (H/'oracle_tests.blood').read_text()!=want:raise ValueError('fresh Rust fixtures changed')
        for f in H.glob('*.blood'):shutil.copyfile(f,d/f.name)
        env=dict(os.environ,BLOOD_OFFLINE='1',BLOOD_TOOLCHAIN_AUTO='0',BLOOD_NO_VERDICT_CACHE='1',BLOOD_PKG_CACHE=str(d/'cache'),TMPDIR=temp)
        def run(*cmd):subprocess.run([a.blood,*cmd],cwd=d,env=env,check=True)
        run('check');run('lint')
        for engine in (['vm','native'] if a.engine=='both' else [a.engine]):run('test','--engine',engine,'--timeout','120')
if __name__=='__main__':main()
