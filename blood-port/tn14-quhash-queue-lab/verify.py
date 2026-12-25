#!/usr/bin/env python3
"""Compile exact pinned Rust queue/cursor functions against transparent
Python hashlib digest adapters, run actual upstream queue tests, then compare
receipts of the unchanged upstream public campaigns to this pure Blood port."""
import argparse,hashlib,os,re,shutil,subprocess,tempfile
from pathlib import Path
H=Path(__file__).resolve().parent
PINS={
'quhash.rs':'ef04fe926ea15f40194b46517a946ba0df110c94eae3241781c43dac9f436ca7',
'quhash-tests.rs':'6f163c636a8d887748301ade835a8e4912adba346606ae535613976f902e972c',
'quhash-queue.rs':'79425f521e86fb929291d756c941a83f0fdf14b233ace0a1a14dc1e2405a4aeb',
'quhash-queue-tests.rs':'2ec1b52efdb88374d404af5fa113fe153c9dcd9381cebf4bcd6e2300908e1f0a',
'hashers.rs':'b3124b9b25dde0af11f4fa989e10a0abc2b06ea25571e3564de24cbca0deb6ce'}
def read(src,n):
    b=(src/n).read_bytes()
    if hashlib.sha256(b).hexdigest()!=PINS[n]:raise ValueError('unpinned source '+n)
    g={'quhash-queue.rs':'e0e97b371793980ebb4379100c16ff71bac225a6','quhash-queue-tests.rs':'45cf631cc406748898feac0f6629951a81a02c66'}
    if n in g and hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()!=g[n]:raise ValueError('unpinned Git blob '+n)
    return b.decode()
def block(s,anchor):
    i=s.index(anchor);j=s.index('{',i);level=1
    for k in range(j+1,len(s)):
        if s[k]=='{':level+=1
        elif s[k]=='}':
            level-=1
            if level==0:return s[i:k+1]
    raise ValueError(anchor)
def vec(v):return '['+','.join(map(str,v))+']'
def hx(v):return vec(bytes.fromhex(v)) if v!='-' else '[]'
def rust(lib,queue,tests):
    out=r'''#![allow(dead_code,unused_imports,unexpected_cfgs)]
extern crate alloc;
use std::{sync::Arc, collections::HashSet, cell::Cell};
#[derive(Clone,Copy,Debug,PartialEq,Eq,Hash)] #[repr(transparent)] pub struct Hash([u8;32]);
impl Hash{pub const fn from_bytes(v:[u8;32])->Self{Self(v)}pub const fn as_bytes(&self)->&[u8;32]{&self.0}}
#[derive(Clone,Copy,Debug,PartialEq,Eq,Hash)] #[repr(transparent)] pub struct Hash384([u8;Hash384::SIZE]);
'''
    out+=block(lib,'impl Hash384 {')+'\n'
    out+='#[derive(Clone,Copy,Debug,PartialEq,Eq)] #[repr(u8)]\n'+block(lib,'pub enum EventKind {')+'\n'
    out+='#[derive(Clone,Copy,Debug,PartialEq,Eq)]\n'+re.search(r'pub struct Bucket\(u8\);',lib)[0]+'\n'+block(lib,'impl Bucket {')+'\n'
    out+='#[derive(Clone,Copy,Debug,PartialEq,Eq)] #[repr(C)]\n'+block(lib,'pub struct Event {')+'\n'+block(lib,'impl Event {')+'\n'
    out+=r'''
const _: () = assert!(std::mem::size_of::<Event>()==49 && std::mem::align_of::<Event>()==1);
trait AsBytes{fn as_bytes(&self)->&[u8];}
impl AsBytes for [Event]{fn as_bytes(&self)->&[u8]{unsafe{
    std::slice::from_raw_parts(self.as_ptr().cast::<u8>(),self.len()*49)
}}}
fn hex(b:&[u8])->String{if b.is_empty(){"-".into()}else{b.iter().map(|x|format!("{x:02x}")).collect()}}
fn real_hash(person:&[u8],key:&[u8],n:usize,data:&[u8])->Vec<u8>{
    // Only public fixture bytes; this adapter is independent real CPython
    // hashlib BLAKE2b, not a stub. No package download or subprocess shell.
    let r=std::process::Command::new("python3").arg("-c")
    .arg("import sys,hashlib; h=lambda s: b'' if s=='-' else bytes.fromhex(s); sys.stdout.buffer.write(hashlib.blake2b(h(sys.argv[4]),digest_size=int(sys.argv[3]),person=h(sys.argv[1]),key=h(sys.argv[2])).digest())")
    .args([hex(person),hex(key),n.to_string(),hex(data)]).output().unwrap();
    assert!(r.status.success(),"{:?}",r.stderr);assert_eq!(r.stdout.len(),n);r.stdout
}
struct State{domain:Vec<u8>,input:Vec<u8>}
impl State{fn update(&mut self,b:&[u8])->&mut Self{self.input.extend_from_slice(b);self}}
fn hasher(d:&[u8])->State{State{domain:d.to_vec(),input:vec![]}}
fn finalize(s:&State)->Hash384{Hash384::from_bytes(real_hash(&s.domain,&[],48,&s.input).try_into().unwrap())}
struct QuHashRoot(State);
impl QuHashRoot{
    fn new()->Self{Self(hasher(b""))}
    fn update<A:AsRef<[u8]>>(&mut self,b:A)->&mut Self{self.0.update(b.as_ref());self}
    fn finalize(&self)->Hash{Hash::from_bytes(real_hash(&[],b"QuHashRoot",32,&self.0.input).try_into().unwrap())}
}
'''
    for name in ['PAGE','NODE','LINK_FRAME','INIT']:
        out+=re.search(r'const '+name+r':[^;]+;',lib)[0]+'\n'
    out+=re.search(r'pub const PAGE_SIZE:[^;]+;',lib)[0]+'\n'
    for name in ['trait HasherExtensions {','impl HasherExtensions for State {','impl HasherExtensions for QuHashRoot {',
                 'fn page_hash(','fn page_tree(','pub fn frame_root(','pub fn link_frame(','pub struct Frame {','impl Frame {']:
        out+=block(lib,name)+'\n'
    out+='#[derive(Clone,Copy,Debug,PartialEq,Eq)]\n'+block(lib,'pub struct Cursor {')+'\n'+block(lib,'impl Cursor {')+'\n'
    # Original queue.rs bodies unchanged, using the Rust std equivalent HashSet
    # and Arc in the harness. The only omitted lines are imports/test module.
    out+=queue[queue.index('/// Maximum number of inherited events inspected'):]+'\n'
    out+=r'#[cfg(test)] mod upstream_queue_tests { ' + tests+'\n}\n'
    # Reuse original TestReader and event constructors verbatim in CLI oracle.
    prefix=tests[tests.index('#[derive(Default)]'):tests.index('#[test]')]
    out+=prefix+'\n'
    out+=r'''
fn code(e:Event)->[u8;2]{
    let i=e.digest().as_bytes()[0];assert_eq!(e.digest().as_bytes(),&[i;48]);
    let k=e.kind() as u8;assert_eq!([e].as_slice().as_bytes()[0],(i&254)|k);
    [i,k]
}
fn event_codes(rows:&[Event])->Vec<u8>{rows.iter().flat_map(|&e|code(e)).collect()}
fn digest_codes(rows:impl IntoIterator<Item=Hash384>)->Vec<u8>{
    let mut out=vec![];
    for d in rows{let i=d.as_bytes()[0];assert_eq!(d.as_bytes(),&[i;48]);out.push(i)}
    out
}
fn step(name:&str,reader:&mut TestReader,cursor:Cursor,batch:&[Event])->Cursor{
    let r=reader.frame_reads.get();let m=reader.marker_reads.get();
    let u=Queue::new(cursor,reader).apply(batch).unwrap();
    let appended=u.frame.as_ref().map_or(vec![],|f|event_codes(f.events()));
    let mut added=digest_codes(u.spends.added.iter().copied());added.sort();
    let removed=digest_codes(u.spends.removed.iter().copied());
    let next=reader.commit(u);
    let mut markers=digest_codes(reader.spends.iter().copied());markers.sort();
    println!("{name} {} {} {} {} {} {} {} {} {} {} {} {} {} {}",
        hex(&event_codes(batch)),next.length,next.frame_count,next.skip,next.next_seq,
        hex(next.head_hash.as_bytes()),hex(next.tail_hash.as_bytes()),hex(next.commitment().as_bytes()),
        hex(&event_codes(&reader.events(next))),hex(&appended),hex(&added),hex(&removed),hex(&markers),
        reader.frame_reads.get()-r);
    println!("M {}",reader.marker_reads.get()-m);
    next
}
fn main(){
    let initial:Vec<_>=(0..20).map(create).collect();
    let churn=[spend(19),create(20),spend(17),spend(0),spend(9)];
    let rest:Vec<_>=(0..=20).rev().filter(|i|![0,9,17,19].contains(i)).map(spend).collect();
    let mut reader=TestReader::default();let mut cursor=Cursor::initial();
    for batch in initial.chunks(7).chain(churn.chunks(3)).chain(rest.chunks(2)).chain([&[][..]]){cursor=step("fifo",&mut reader,cursor,batch)}
    let mut reader=TestReader::default();let c=step("later",&mut reader,Cursor::initial(),&[0,1,2,3,4,5,6,7].map(create));
    let _=step("later",&mut reader,c,&[spend(0),spend(1)]);
    let mut reader=TestReader::default();let c=step("exhausted",&mut reader,Cursor::initial(),&[0,1,2].map(create));
    let _=step("exhausted",&mut reader,c,&[create(3),spend(0),create(4),spend(2),create(5)]);
    let mut reader=TestReader::default();let c=step("empty",&mut reader,Cursor::initial(),&[create(0)]);
    let _=step("empty",&mut reader,c,&[]);
}
'''
    return out
def fixtures(output,tests):
    lines=output.strip().splitlines()
    assert len(lines)%2==0
    s=['// Actual pinned Rust Queue::apply receipts and published cursor literals.','namespace kaspa.tn14_quhash_queue']
    groups={}
    for i in range(0,len(lines),2):
        x=lines[i].split();m=lines[i+1].split()
        assert len(x)==15 and m[0]=='M'
        groups.setdefault(x[0],[]).append(x[1:]+m[1:])
    for name,steps in groups.items():
        s += [f'test "compiled upstream {name} campaign" {{','let .Some(q)=initial() else{assert false;return}']
        for step in steps:
            b,ln,fc,sk,ns,head,tail,hash_,active,app,add,rem,markers,reads,queries=step
            s += ['{',f'let .Some(batch)=make_events({hx(b)}) else{{assert false;return}}',
                  'let .Ok(u)=apply(q,batch) else{assert false;return}',
                  f'assert logical_frame_reads(u)=={reads} && logical_marker_reads(u)=={queries}',
                  f'assert events_match(appended(u),{hx(app)}) && markers_match(added(u),{hx(add)}) && marker_order(removed(u),{hx(rem)})',
                  'q=state(u);let c=cursor(q)',
                  f'assert c.length=={ln} && c.frames=={fc} && c.skip=={sk} && c.next_seq=={ns}',
                  f'assert c.head=={hx(head)} && c.tail=={hx(tail)}',
                  f'assert commitment(q)==.Ok({hx(hash_)})',
                  f'assert events_match(active(q),{hx(active)}) && markers_match(markers(q),{hx(markers)})',
                  '}']
        s+=['}']
    # Published cursor commitment literals (the raw tape transitions themselves
    # are deliberately outside Queue::apply, whose inputs must be net events).
    a=tests.split('fn frame_link_and_cursor_commitment_vectors(',1)[1].split('#[test]',1)[0]
    tail,full,split,partial,drained=re.findall(r'hex!\("([0-9a-f]+)"\)',a)
    s+=['test "published raw cursor full split partial drained" {',
        'let .Some(rows)=record_fixture(129) else{assert false;return}',
        'let .Some(t)=init_tape() else{assert false;return}',
        'assert append_tape(mut t,rows) is .Ok(_)',
        f'assert tape_hash(t)==.Ok({hx(full)}) && t.cursor.tail=={hx(tail)}',
        'assert pop_stored(mut t) is .Ok(_)',
        f'assert tape_hash(t)==.Ok({hx(partial)}) && t.cursor.length==128 && t.cursor.skip==1',
        'for _ in 0..128{assert pop_stored(mut t) is .Ok(_)}',
        f'assert tape_hash(t)==.Ok({hx(drained)}) && tape_ok(t) && t.cursor.frames==0',
        'let .Some(s)=init_tape() else{assert false;return}',
        'assert append_tape(mut s,rows[0..64]) is .Ok(_);assert append_tape(mut s,rows[64..129]) is .Ok(_)',
        f'assert tape_hash(s)==.Ok({hx(split)}) && s.cursor.frames==2',
        '}']
    print('compiled Rust receipt steps:',sum(map(len,groups.values())),file=__import__('sys').stderr)
    return '\n'.join(s)+'\n'
def main():
    p=argparse.ArgumentParser();p.add_argument('--sources',required=True,type=Path);p.add_argument('--blood',default='blood');p.add_argument('--rustc',default='rustc')
    p.add_argument('--engine',choices=['vm','native','both'],default='both');p.add_argument('--print-fixtures',action='store_true');p.add_argument('--check-only',action='store_true');a=p.parse_args()
    src={n:read(a.sources,n) for n in PINS}
    assert 'Params::new().hash_length(Hash384::SIZE).personal(domain).to_state()' in src['quhash.rs']
    assert 'struct QuHashRoot => b"QuHashRoot",' in src['hashers.rs']
    with tempfile.TemporaryDirectory(prefix='tn14-quhash-queue-') as temp:
        d=Path(temp);f=d/'oracle.rs';f.write_text(rust(src['quhash.rs'],src['quhash-queue.rs'],src['quhash-queue-tests.rs']))
        r=d/'ref';subprocess.run([a.rustc,'--edition','2024',str(f),'-o',str(r)],check=True)
        generated=fixtures(subprocess.check_output([str(r)],text=True),src['quhash-tests.rs'])
        if a.print_fixtures:print(generated,end='');return
        if (H/'oracle_tests.blood').read_text()!=generated:raise ValueError('fresh oracle receipts differ')
        tests=d/'ref_tests';subprocess.run([a.rustc,'--edition','2024','--test',str(f),'-o',str(tests)],check=True)
        subprocess.run([str(tests),'--test-threads=1'],check=True)
        w=d/'ws';w.mkdir()
        inputs={
            'framing':('tn14-quhash-lab','quhash.blood','d5598df1ea3ccacfe4afe31c21bd86d30bcfd926745ca7f50c82e7930e3c7587'),
            'digests':('tn14-quhash-hash-lab','hash384.blood','db06b584329dadfdc8e9de07167e332a131005901ab3a1e143514293d2d319cc'),
            'compose':('tn14-quhash-compose-lab','compose.blood','e5285c6b3834b037e0490ee3ca7810b0d4dcd9306d62bba830ab498b5a641c77')}
        for n,(folder,body,pin) in inputs.items():
            m=w/n;m.mkdir();s=H.parent/folder
            if hashlib.sha256((s/body).read_bytes()).hexdigest()!=pin:raise ValueError('Sibling source drift '+body)
            shutil.copyfile(s/body,m/body)
            manifest=(s/'package.blood').read_text();(m/'package.blood').write_text(re.sub(r',\s*toolchain\s*:\s*"0.0.22"','',manifest))
        m=w/'queue';m.mkdir()
        for f in H.glob('*.blood'):shutil.copyfile(f,m/f.name)
        (w/'workspace.blood').write_text('Workspace {members:["framing","digests","compose","queue"],toolchain:"0.0.22"}\n')
        env=dict(os.environ,BLOOD_OFFLINE='1',BLOOD_TOOLCHAIN_AUTO='0',BLOOD_NO_VERDICT_CACHE='1',BLOOD_PKG_CACHE=str(d/'cache'),TMPDIR=temp)
        def run(*cmd):subprocess.run([a.blood,*cmd],cwd=w,env=env,check=True)
        run('check');run('lint','queue')
        if not a.check_only:
            for e in (['vm','native'] if a.engine=='both' else [a.engine]):run('test','queue','--engine',e,'--timeout','220')
            rogue=w/'rogue';rogue.mkdir()
            (w/'workspace.blood').write_text('Workspace {members:["framing","digests","compose","queue","rogue"],toolchain:"0.0.22"}\n')
            (rogue/'package.blood').write_text('Package{name:"rogue_queue",src:".",caps:[],deps:[Dep{name:"kaspa_tn14_quhash_queue"}]}\n')
            # An unrelated package cannot substitute an unverified cursor/tape.
            (rogue/'probe.blood').write_text('namespace rogue.consumer\npub fn forge(q:kaspa.tn14_quhash_queue.Queue)->kaspa.tn14_quhash_queue.Queue{kaspa.tn14_quhash_queue.Queue{tape:q.tape,known:[],spent:[]}}\n')
            probe=subprocess.run([a.blood,'check'],cwd=w,env=env,capture_output=True,text=True)
            if probe.returncode==0 or 'privacy_violation:' not in probe.stdout+probe.stderr:
                raise RuntimeError('Unexpected privacy response '+probe.stdout+probe.stderr)
            print('external unverified Queue construction refused by compiler')
if __name__=='__main__':main()
