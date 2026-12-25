#!/usr/bin/env python3
"""Offline, source-pinned BLAKE2b differential regression, no upstream runtime."""
import argparse,hashlib,re,shutil,subprocess,tempfile,os
from pathlib import Path

p=argparse.ArgumentParser()
p.add_argument('--sources',type=Path,required=True,help='local immutable e14645cb9 QuHash lib/tests and hashers.rs')
p.add_argument('--native',action='store_true')
a=p.parse_args();here=Path(__file__).resolve().parent
def checked(path,want):
 b=path.read_bytes();assert hashlib.sha256(b).hexdigest()==want,path
 return b.decode()
lib=checked(a.sources/'quhash.rs','ef04fe926ea15f40194b46517a946ba0df110c94eae3241781c43dac9f436ca7')
tests=checked(a.sources/'quhash-tests.rs','6f163c636a8d887748301ade835a8e4912adba346606ae535613976f902e972c')
hashers=checked(a.sources/'hashers.rs','b3124b9b25dde0af11f4fa989e10a0abc2b06ea25571e3564de24cbca0deb6ce')
original=checked(here.parent/'core-workspace/txcodec/blake2.blood','8410602c9f3401d1b5bdbb05fd92177b46df2374a781cfd78518da1bec1c81ee')
compress=original[original.index('fn iv()'):original.index('fn hash2(')].replace('// High counter is zero: API bounds data to 1 MiB.','// High counter is zero: one bounded message plus at most one key block.')
assert compress in (here/'hash384.blood').read_text(),'compression reuse drift'
assert 'Params::new().hash_length(Hash384::SIZE).personal(domain).to_state()' in lib
assert 'pub const SIZE: usize = 48;' in lib
assert 'struct QuHashRoot => b"QuHashRoot",' in hashers.split('blake2b_hasher! {',1)[1].split('}',1)[0]
assert '.hash_length(32)\n                        .key($domain_sep)' in hashers
domains={'Record':'RECORD','Page':'PAGE','Node':'NODE','LinkFrame':'LINK_FRAME','Init':'INIT'}
labels={d:re.search(fr'const {n}: &\[u8\] = b"([^"]+)";',lib)[1].encode() for d,n in domains.items()}
assert len({v.ljust(16,b'\0') for v in labels.values()})==5
def h(d,b):return hashlib.blake2b(b,digest_size=48,person=labels[d]).digest()
def root(b):return hashlib.blake2b(b,digest_size=32,key=b'QuHashRoot').digest()
def array(b):return '['+','.join(str(x) for x in b)+']'
def le(x):return x.to_bytes(8,'little')
def message(n):return bytes((i*37+11)%256 for i in range(n))
def hexes(s):return [bytes.fromhex(x) for x in re.findall(r'hex!\("([0-9a-f]+)"\)',s)]
def section(name):
 return tests.split('fn '+name+'(',1)[1].split('#[test]',1)[0]
# Independent upstream literal checks: no values derived solely from the Blood output.
r0,endpoint,empty=hexes(section('record_and_initial_cursor_vectors'))
assert h('Record',b'\0')==r0 and h('Init',b'')==endpoint
assert root(endpoint*2+bytes(24))==empty
events=[bytes([1-i%2])+h('Record',bytes([i//2])) for i in range(257)]
def page(ev):return h('Page',le(len(ev))+b''.join(ev))
def frame(ev):
 hashes=[page(ev[i:i+64]) for i in range(0,len(ev),64)]
 while len(hashes)>1:
  hashes=[h('Node',hashes[i]+hashes[i+1]) if i+1<len(hashes) else hashes[i] for i in range(0,len(hashes),2)]
 return hashes[0]
def link(before,ev):return h('LinkFrame',before+le(len(ev))+frame(ev))
lengths=(1,64,65,129,257)
frames=hexes(section('frame_vectors'))
assert len(frames)==len(lengths) and all(frame(events[:n])==v for n,v in zip(lengths,frames))
tail,full,split,partial,drained=hexes(section('frame_link_and_cursor_commitment_vectors'))
assert link(endpoint,events[:129])==tail
assert root(endpoint+tail+le(129)+le(1)+le(0))==full
split_tail=link(link(endpoint,events[:64]),events[64:129])
assert root(endpoint+split_tail+le(129)+le(2)+le(0))==split
assert root(endpoint+tail+le(128)+le(1)+le(1))==partial
assert root(tail*2+bytes(24))==drained
# Each end-to-end literal above now separately reproduced by Python's C-backed hashlib.
lines=['namespace kaspa.tn14_quhash_hash',
'fn msg(n:u64)->Vec<u8> {let out:Vec<u8>=[];for i in 0..n {out.push(((i*37+11)%256).to_u8())};move out}']
diff_count=0
sizes=[0,1,63,64,65,95,96,104,127,128,129,255,256,257,1024,3144,4096]
for d in domains:
 lines.append(f'test "{d} personalization, 17 message sizes" {{')
 for n in sizes:
  lines.append(f'assert hash384(.{d},msg({n}))==.Some({array(h(d,message(n)))})');diff_count+=1
 lines.append('}')
lines+=['test "record input accepts exact local cap and rejects oversize" {',
 f'assert hash384(.Record,msg(65536))==.Some({array(h("Record",message(65536)))})',
 'assert hash384(.Record,msg(65537)).is_none()','}',
 'test "cursor hash uses keyed 256-bit domain and exact 120-byte preimage" {',
 f'assert cursor_hash(msg(120))==.Some({array(root(message(120)))})',
 'assert cursor_hash(msg(119)).is_none();assert cursor_hash(msg(121)).is_none()','}']
diff_count+=2
lines+=['test "pinned upstream record, initial empty state hashes" {',
 f'assert hash384(.Record,[0])==.Some({array(r0)})',
 f'assert hash384(.Init,[])==.Some({array(endpoint)})',
 f'assert cursor_hash({array(endpoint*2+bytes(24))})==.Some({array(empty)})',
 '}']
# Test-only full vector composition: sibling's canonical event/page/link/cursor
# byte API and this package's digest primitives. Not a queue or production tree.
lines += ['''
priv fn bytes(a:[u8],b:[u8])->Vec<u8>{
    let out:Vec<u8>=[];for x in a{out.push(x)};for x in b{out.push(x)};move out
}
priv fn fixture_events(n:u64)->Vec<kaspa.tn14_quhash.Event>{
    let e:Vec<kaspa.tn14_quhash.Event>=[]
    for i in 0..n{
        let .Some(d)=hash384(.Record,[(i/2).to_u8()]) else{assert false;return []}
        let kind:kaspa.tn14_quhash.Kind=if i%2==0{.Create}else{.Spend}
        let .Ok(v)=kaspa.tn14_quhash.event(kind,Vec.filled(32,0u8),d) else{assert false;return []}
        e.push(v)
    }
    move e
}
priv fn fixture_frame(e:[kaspa.tn14_quhash.Event])->Option<Vec<u8>>{
    if e.len()==0{return .None}
    let hashes:Vec<Vec<u8>>=[]
    let offset:u64=0
    while offset<e.len(){
        let end=if e.len()-offset>64{offset+64}else{e.len()}
        let .Ok(p)=kaspa.tn14_quhash.page_preimage(e[offset..end]) else{return .None}
        hashes.push(hash384(.Page,p)?);offset=end
    }
    while hashes.len()>1{
        let next:Vec<Vec<u8>>=[]
        let i:u64=0
        while i<hashes.len(){
            if i+1==hashes.len(){next.push(hashes[i].clone())}
            else {next.push(hash384(.Node,bytes(hashes[i],hashes[i+1]))?)}
            i+=2
        }
        hashes=move next
    }
    .Some(hashes[0].clone())
}
priv fn fixture_link(before:[u8],e:[kaspa.tn14_quhash.Event])->Option<Vec<u8>>{
    let frame=fixture_frame(e)?
    let .Ok(p)=kaspa.tn14_quhash.link_preimage(before,e.len(),frame) else{return .None}
    hash384(.LinkFrame,p)
}
priv fn fixture_cursor(head:Vec<u8>,tail:Vec<u8>,length:u64,frames:u64,skip:u64,next:u64)->Option<Vec<u8>>{
    let .Ok(p)=kaspa.tn14_quhash.cursor_preimage(kaspa.tn14_quhash.CursorFields{
        head:head.clone(),tail:tail.clone(),length:length,frames:frames,skip:skip,next_seq:next
    }) else{return .None}
    cursor_hash(p)
}
test "upstream frame roots via actual sibling canonical byte framing" {
    let e=fixture_events(257);assert e.len()==257
    assert fixture_frame([]).is_none()
''']
for n,f in zip(lengths,frames):lines.append(f'assert fixture_frame(e[0..{n}])==.Some({array(f)})')
lines+=['}', 'test "upstream cursor link, split, partial, drained and excluded next_seq" {',
'let .Some(initial)=hash384(.Init,[]) else{assert false;return}',
 f'assert fixture_cursor(initial,initial,0,0,0,0)==.Some({array(empty)})',
 'let e=fixture_events(129);assert e.len()==129',
 'let .Some(tail)=fixture_link(initial,e) else{assert false;return}',
 f'assert tail=={array(tail)}',
 f'assert fixture_cursor(initial,tail,129,1,0,1)==.Some({array(full)})',
 'let .Some(first)=fixture_link(initial,e[0..64]) else{assert false;return}',
 'let .Some(second)=fixture_link(first,e[64..129]) else{assert false;return}',
 f'assert fixture_cursor(initial,second,129,2,0,2)==.Some({array(split)})',
 f'assert fixture_cursor(initial,tail,128,1,1,1)==.Some({array(partial)})',
 f'assert fixture_cursor(initial,tail,128,1,1,42)==.Some({array(partial)})',
 f'assert fixture_cursor(tail,tail,0,0,0,1)==.Some({array(drained)})',
 '}']
with tempfile.TemporaryDirectory(prefix='tn14-hash-check-') as t:
 w=Path(t)
 (w/'hash').mkdir();(w/'framing').mkdir()
 (w/'hash/package.blood').write_text('Package {name:"kaspa_tn14_quhash_hash",src:".",caps:[], test_deps:[Dep {name:"kaspa_tn14_quhash_lab"}]}\n')
 shutil.copyfile(here/'hash384.blood',w/'hash/hash384.blood')
 (w/'hash/differential_tests.blood').write_text('\n'.join(lines)+'\n')
 sibling=here.parent/'tn14-quhash-lab'
 shutil.copyfile(sibling/'quhash.blood',w/'framing/quhash.blood')
 print('Framing SHA256:',hashlib.sha256((sibling/'quhash.blood').read_bytes()).hexdigest(),flush=True)
 (w/'framing/package.blood').write_text('Package {name:"kaspa_tn14_quhash_lab",src:".",caps:[]}\n')
 (w/'workspace.blood').write_text('Workspace {members:["hash","framing"],toolchain:"0.0.22"}\n')
 print(f'{diff_count} Python hashlib digest vectors; 13 literal checks from pinned upstream tests.rs; 3 malformed-size cases',flush=True)
 env={**os.environ,'BLOOD_TOOLCHAIN_AUTO':'0','BLOOD_OFFLINE':'1','BLOOD_NO_VERDICT_CACHE':'1'}
 for cmd in [['blood','check'],['blood','test','--engine','vm'],*([['blood','test','--engine','native','--dev']] if a.native else []),['blood','lint']]:
  subprocess.run(cmd,cwd=w,env=env,check=True)
