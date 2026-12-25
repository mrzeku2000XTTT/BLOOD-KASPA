#!/usr/bin/env python3
"""Use exact official published QuHash digests as the composition oracle.
No returned Rust digest is mocked; no fresh source retrieval or crypto backend
in the test harness is needed."""
import argparse,hashlib,os,re,shutil,subprocess,tempfile
from pathlib import Path
H=Path(__file__).resolve().parent
PINS={
 'quhash.rs':'ef04fe926ea15f40194b46517a946ba0df110c94eae3241781c43dac9f436ca7',
 'quhash-tests.rs':'6f163c636a8d887748301ade835a8e4912adba346606ae535613976f902e972c',
 'hashers.rs':'b3124b9b25dde0af11f4fa989e10a0abc2b06ea25571e3564de24cbca0deb6ce'}
def read(src,name):
    b=(src/name).read_bytes()
    if hashlib.sha256(b).hexdigest()!=PINS[name]:raise ValueError('Unpinned source '+name)
    return b.decode()
def fixtures(src):
    library=read(src,'quhash.rs')
    tests=read(src,'quhash-tests.rs')
    hashers=read(src,'hashers.rs')
    assert 'struct QuHashRoot => b"QuHashRoot",' in hashers
    assert 'pub const PAGE_SIZE: usize = 64;' in library
    assert 'let digest = record(u8::try_from(i / 2).unwrap());' in tests
    assert 'if i.is_multiple_of(2) { Event::create(Hash::default(), digest) } else { Event::spend(Hash::default(), digest) }' in tests
    def section(n):return tests.split('fn '+n+'(',1)[1].split('#[test]',1)[0]
    def vectors(n):return [bytes.fromhex(x) for x in re.findall(r'hex!\("([0-9a-f]+)"\)',section(n))]
    def arr(b):return '['+','.join(map(str,b))+']'
    r0,init,empty=vectors('record_and_initial_cursor_vectors')
    assert [len(v) for v in (r0,init,empty)]==[48,48,32]
    roots=vectors('frame_vectors');counts=[1,64,65,129,257]
    tail,full,split,partial,drained=vectors('frame_link_and_cursor_commitment_vectors')
    assert len(roots)==5 and all(len(x)==48 for x in roots)
    assert [len(x) for x in (tail,full,split,partial,drained)]==[48,32,32,32,32]
    s=['// Exact published Rust source constants, not output from Blood.',
       'namespace kaspa.tn14_quhash_compose',
       '''fn vector_events(n:u64)->Option<Vec<kaspa.tn14_quhash.Event>>{
        let rows:Vec<kaspa.tn14_quhash.Event>=[]
        let i:u64=0
        let tx=Vec.filled(32,0u8)
        while i<n{
            let d=kaspa.tn14_quhash_hash.hash384(.Record,[(i/2).to_u8()])?
            let .Ok(a)=kaspa.tn14_quhash.event(.Create,tx,d) else{return .None}
            rows.push(a)
            if i+1<n{
                let .Ok(b)=kaspa.tn14_quhash.event(.Spend,tx,d) else{return .None}
                rows.push(b)
            }
            i+=2
        }
        .Some(move rows)
       }''',
       'test "all published frames, links and cursor commitments through real composition" {',
       'let .Some(c)=initial_cursor() else{assert false;return}',
       f'assert c.head=={arr(init)} && c.tail=={arr(init)}',
       f'assert cursor_commitment(c)==.Ok({arr(empty)})',
       f'assert kaspa.tn14_quhash_hash.hash384(.Record,[0])==.Some({arr(r0)})',
       'let .Some(rows)=vector_events(257) else{assert false;return}']
    for n,r in zip(counts,roots):
        s+=[f'let .Ok(f{n})=verify_frame(rows[0..{n}],{arr(r)}) else{{assert false;return}}',
            f'assert event_count(f{n})=={n} && digest(f{n})=={arr(r)}']
    s += ['let .Ok(link)=frame_link(c.tail,f129) else{assert false;return}',
          f'assert link=={arr(tail)}',
          'let full=kaspa.tn14_quhash.CursorFields{head:c.head.clone(),tail:link.clone(),length:129,frames:1,skip:0,next_seq:1}',
          f'assert cursor_commitment(full)==.Ok({arr(full)})',
          'let .Ok(first)=frame_link(c.tail,f64) else{assert false;return}',
          'let .Ok(.Some(second_frame))=frame_root(rows[64..129]) else{assert false;return}',
          'let .Ok(second)=frame_link(first,second_frame) else{assert false;return}',
          'let split=kaspa.tn14_quhash.CursorFields{head:c.head.clone(),tail:second,length:129,frames:2,skip:0,next_seq:2}',
          f'assert cursor_commitment(split)==.Ok({arr(split)})',
          'let partial=kaspa.tn14_quhash.CursorFields{head:c.head.clone(),tail:link.clone(),length:128,frames:1,skip:1,next_seq:1}',
          f'assert cursor_commitment(partial)==.Ok({arr(partial)})',
          'let other=kaspa.tn14_quhash.CursorFields{head:c.head.clone(),tail:link.clone(),length:128,frames:1,skip:1,next_seq:42}',
          f'assert cursor_commitment(other)==.Ok({arr(partial)})',
          'let drained=kaspa.tn14_quhash.CursorFields{head:link.clone(),tail:link.clone(),length:0,frames:0,skip:0,next_seq:1}',
          f'assert cursor_commitment(drained)==.Ok({arr(drained)})',
          # Content/order and same-prefix sibling variants must not match source fixture.
          'let wrong:Vec<kaspa.tn14_quhash.Event>=[];for e in rows[0..65]{wrong.push(e.clone())};wrong.swap(0,1)',
          f'assert verify_frame(wrong,{arr(roots[2])}) is .Err(.Mismatch)',
          f'assert verify_frame(rows[0..64],{arr(roots[2])}) is .Err(.Mismatch)',
          '}']
    return '\n'.join(s)+'\n'
def main():
    p=argparse.ArgumentParser();p.add_argument('--sources',type=Path,required=True)
    p.add_argument('--blood',default='blood');p.add_argument('--engine',choices=['vm','native','both'],default='both')
    p.add_argument('--print-fixtures',action='store_true');a=p.parse_args()
    generated=fixtures(a.sources)
    if a.print_fixtures:print(generated,end='');return
    assert (H/'published_tests.blood').read_text()==generated
    with tempfile.TemporaryDirectory(prefix='tn14-quhash-compose-') as temp:
        d=Path(temp)
        inputs={
            'framing':('tn14-quhash-lab','quhash.blood','d5598df1ea3ccacfe4afe31c21bd86d30bcfd926745ca7f50c82e7930e3c7587'),
            'digests':('tn14-quhash-hash-lab','hash384.blood','db06b584329dadfdc8e9de07167e332a131005901ab3a1e143514293d2d319cc')}
        for name,(folder,body,pin) in inputs.items():
            m=d/name;m.mkdir();src=H.parent/folder
            if hashlib.sha256((src/body).read_bytes()).hexdigest()!=pin:raise ValueError('Sibling implementation drift: '+body)
            shutil.copyfile(src/body,m/body)
            manifest=(src/'package.blood').read_text()
            (m/'package.blood').write_text(re.sub(r',\s*toolchain\s*:\s*"0.0.22"','',manifest))
        adapter=d/'compose';adapter.mkdir()
        for f in H.glob('*.blood'):shutil.copyfile(f,adapter/f.name)
        (d/'workspace.blood').write_text('Workspace {members:["framing","digests","compose"],toolchain:"0.0.22"}\n')
        env=dict(os.environ,BLOOD_OFFLINE='1',BLOOD_TOOLCHAIN_AUTO='0',BLOOD_NO_VERDICT_CACHE='1',BLOOD_PKG_CACHE=str(d/'cache'),TMPDIR=temp)
        def run(*cmd):subprocess.run([a.blood,*cmd],cwd=d,env=env,check=True)
        run('check');run('lint','compose')
        for engine in (['vm','native'] if a.engine=='both' else [a.engine]):
            run('test','compose','--engine',engine,'--timeout','180')
        rogue=d/'rogue';rogue.mkdir()
        (d/'workspace.blood').write_text('Workspace {members:["framing","digests","compose","rogue"],toolchain:"0.0.22"}\n')
        (rogue/'package.blood').write_text('Package {name:"rogue_quhash",src:".",caps:[],deps:[Dep{name:"kaspa_tn14_quhash_compose"}]}\n')
        (rogue/'probe.blood').write_text('namespace rogue.consumer\npub fn forge()->kaspa.tn14_quhash_compose.Frame{kaspa.tn14_quhash_compose.Frame{events:1,root:[]}}\n')
        probe=subprocess.run([a.blood,'check'],cwd=d,env=env,capture_output=True,text=True)
        if probe.returncode==0 or "privacy_violation: priv struct literal" not in probe.stdout+probe.stderr:
            raise RuntimeError('Unexpected private frame probe: '+probe.stdout+probe.stderr)
        print('external unverified Frame construction refused by compiler')
if __name__=='__main__':main()
