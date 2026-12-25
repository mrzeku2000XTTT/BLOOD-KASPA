#!/usr/bin/env python3
"""Release-specific VERSION 3 public fixture serialization and ID proof."""
import hashlib,itertools,json,os,re,runpy,shutil,subprocess,sys,tempfile
from pathlib import Path
if len(sys.argv)!=2 or not __debug__:raise SystemExit('usage: python3 test.py PINNED_UPSTREAM_ROOT (without -O)')
here=Path(__file__).resolve().parent;port=here.parent;up=Path(sys.argv[1]).resolve()
pins={
'consensus/core/src/hashing/header.rs':'850399bdccfc57b1407bc29f6e9a3c3513d6c8a6e82bf97531041091542e4d34',
'consensus/core/src/hashing/mod.rs':'dd044bbd2f7414b123dbee4c0bb91d7f0e002095a2cd272a8357ce9c759a25e4',
'consensus/core/src/header.rs':'386a4fe50109c203a62b2f2549bb3a8c651482dbac5537ec35c6795312005d33',
'crypto/quhash/src/tests.rs':'6f163c636a8d887748301ade835a8e4912adba346606ae535613976f902e972c',
'crypto/hashes/src/hashers.rs':'b3124b9b25dde0af11f4fa989e10a0abc2b06ea25571e3564de24cbca0deb6ce',
'protocol/p2p/proto/p2p.proto':'eacba20db133db5fa9aabb2037d604b54c874fa68c210c8b8868dd3e69eae2fb',
'protocol/p2p/src/convert/header.rs':'a4974fd2d5329fb1e09205d5baf41b8559a9620d0a58764ca483305d1c114617'}
for rel,s in pins.items():
    if hashlib.sha256((up/rel).read_bytes()).hexdigest()!=s:raise SystemExit('bad source digest: '+rel)
header_fn=(up/'consensus/core/src/hashing/header.rs').read_text()
ext=(up/'consensus/core/src/hashing/mod.rs').read_text()
fixture=header_fn.split('fn test_header_hashing()',1)[1].split('assert_ne!',1)[0]
assert re.search(r'1,\s*vec!\[vec!\[1.into\(\)\]\]',fixture)
assert re.search(r'234,\s*23,\s*567,',fixture)
qu=(up/'crypto/quhash/src/tests.rs').read_text()
labels=['EMPTY_QUHASH','full.commitment()','split.commitment()','partial.commitment()','drained.commitment()']
roots=[bytes.fromhex(re.search(re.escape(k)+r',\s*Hash::from_bytes\(hex!\("([0-9a-f]{64})"\)',qu).group(1))for k in labels]
src=runpy.run_path(str(port/'peer-header-transport/verify_headers.py'))
wire_text=src['header_text'];canonical=src['make_preimage']
protoc=os.environ.get('PROTOC') or shutil.which('protoc') or shutil.which('vtkprotoc-pv5.13')
assert protoc
enc=[protoc,'-I'+str(up/'protocol/p2p/proto'),'--encode=protowire.BlockHeader','p2p.proto']
def packet(msg):return subprocess.check_output(enc,input=msg.encode('ascii'))
def arr(b): return '['+','.join(map(str,b))+']'
def word(n):return bytes(24)+n.to_bytes(8,'little')
A,B,C=map(word,[1,2,3])
# First header adapts the official test_header_hashing fixture: use version 3
# and the official QuHash vector, not the upstream test's v1 and zero digest.
base=dict(version=3,levels=[[A]],merkle=bytes(32),accepted=bytes(32),commitment=roots[0],
          timestamp=234,bits=23,nonce=567,daa=0,blue=0,work=b'',pruning=bytes(32))
cases=[dict(base,commitment=r) for r in roots]
cases.extend([
 dict(base,levels=[[A],[A],[B,C],[B,C],[A]],commitment=roots[2],work=bytes.fromhex('000001e240')),
 dict(base,levels=[[C,B],[A],[],[A]],commitment=roots[3],merkle=bytes(range(32)),accepted=bytes(reversed(range(32))),pruning=C,
      work=bytes([255])*24,timestamp=2**63-1,bits=2**32-1,nonce=2**64-1,daa=2**64-1,blue=2**64-1)])
# The actual original serializer and endian/length helpers are compiled without
# modification. A recording HasherBase captures the bytes that the real
# BlockHash would receive. The separate BLAKE2b digest below uses hashlib.
pre='''#![allow(dead_code)]
trait HasherBase { fn update<A:AsRef<[u8]>>(&mut self,data:A)->&mut Self; }
#[derive(Clone,Copy)] struct BlueWorkType([u8;24]);
impl BlueWorkType {fn to_be_bytes(self)->[u8;24]{self.0}}
type Hash=Vec<u8>;
mod kaspa_hashes{
  pub struct BlockHash(pub Vec<u8>);
  impl BlockHash{pub fn new()->Self{Self(Vec::new())} pub fn finalize(self)->Vec<u8>{self.0}}
  impl super::HasherBase for BlockHash{fn update<A:AsRef<[u8]>>(&mut self,data:A)->&mut Self{self.0.extend_from_slice(data.as_ref());self}}
}
struct Parents(Vec<Vec<[u8;32]>>);
impl Parents{fn expanded_len(&self)->usize{self.0.len()}fn expanded_iter(&self)->impl Iterator<Item=&[[u8;32]]>{self.0.iter().map(Vec::as_slice)}}
struct Header {version:u16,parents_by_level:Parents,hash_merkle_root:[u8;32],accepted_id_merkle_root:[u8;32],
  utxo_commitment:[u8;32],timestamp:u64,bits:u32,nonce:u64,daa_score:u64,blue_score:u64,blue_work:BlueWorkType,pruning_point:[u8;32]}'''
fn=header_fn[header_fn.index('pub fn hash_override_nonce_time('):header_fn.index('#[cfg(test)]')]
def rust_header(h):
    vals={'version':str(h['version']),'parents_by_level':'Parents(vec!['+','.join('vec!['+','.join(arr(x) for x in level)+']'for level in h['levels'])+'])',
     'hash_merkle_root':arr(h['merkle']),'accepted_id_merkle_root':arr(h['accepted']),'utxo_commitment':arr(h['commitment']),
     'pruning_point':arr(h['pruning']),'blue_work':'BlueWorkType('+arr(h['work'].rjust(24,b'\0'))+')'}
    vals.update({r:str(h[k])for r,k in [('timestamp','timestamp'),('bits','bits'),('nonce','nonce'),('daa_score','daa'),('blue_score','blue')]})
    return 'Header{'+','.join(k+':'+v for k,v in vals.items())+'}'
bexe=os.environ.get('BLOOD','blood');rustc=os.environ.get('RUSTC','rustc')
assert '0.0.22' in subprocess.check_output([bexe,'--version'],text=True)
with tempfile.TemporaryDirectory(prefix='blood-v3-header-')as td:
    d=Path(td)
    main='fn main(){for h in ['+','.join(rust_header(h)for h in cases)+'] {for byte in hash(&h){print!("{byte:02x}");}println!();}}'
    (d/'oracle.rs').write_text('\n'.join([pre,ext[ext.index('pub trait HasherExtensions'):],fn,main]))
    subprocess.run([rustc,'--edition=2021','-Awarnings',d/'oracle.rs','-o',d/'oracle'],check=True)
    expected=[bytes.fromhex(x) for x in subprocess.check_output([d/'oracle'],text=True).splitlines()]
    assert expected==list(map(canonical,cases)), 'Rust serializer disagrees with separate Python encoding'
    assert 'struct BlockHash => b"BlockHash"' in (up/'crypto/hashes/src/hashers.rs').read_text()
    def bid(v):return hashlib.blake2b(v,digest_size=32,key=b'BlockHash').digest()
    def stage(sub,source,files):
        folder=d/sub;folder.mkdir(parents=True)
        for f in files:shutil.copyfile(source/f,folder/f)
    stage('deps/header-parser',port/'core-workspace/header',['package.blood','header.blood','parse.blood','hash.blood'])
    stage('profile',port/'tn14-profile-lab',['package.blood','profile.blood'])
    stage('transport',port/'peer-header-transport/transport',['package.blood','wire.blood'])
    stage('app',here,['package.blood','header_v3.blood'])
    (d/'workspace.blood').write_text('Workspace{members:["deps/header-parser","transport","profile","app"],toolchain:"0.0.22"}')
    pr=json.loads((port/'tn14-profile-lab/reference.json').read_text())
    # This is the production opaque TN14 profile constructor; no forged object.
    profile_line='let .Ok(profile)=kaspa.tn14_profile.identify("kaspa-testnet-14",14,kaspa.tn14_profile.genesis_id(),'+arr(bytes.fromhex(pr['preimage']))+') else{assert false;return}'
    code=['namespace kaspa.tn14_header_v3'];receipts=[]
    for i,(h,c) in enumerate(zip(cases,expected,strict=True)):
        b=packet(wire_text(h)); digest=bid(c)
        code.extend([f'test "reference canonical v3 and QuHash vector {i}" {{',profile_line,
          f'let .Ok(r)=inspect(profile,{arr(b)},{arr(digest)},{arr(h["commitment"])}) else{{assert false;return}}',
          f'assert canonical(r)=={arr(c)}','assert block_id(r)=='+arr(digest),'}'])
        receipts.append(dict(case=i,wireBytes=len(b),canonicalBytes=len(c),blockId=digest.hex(),suppliedQuHash=h['commitment'].hex()))
    # Confirm the same header fields with distinct supplied roots produce
    # distinct IDs. This does not prove that any root belongs to a live UTXO set.
    assert len({x['blockId'] for x in receipts[:5]})==5
    w=packet(wire_text(base));id0=bid(expected[0]);r=roots[0]
    def fixed(h):return packet(wire_text(dict(base,**h)))
    wrongroot=fixed({'commitment':roots[1]})
    neg=[(fixed({'version':2}),id0,r,'WrongVersion'),(fixed({'version':0}),id0,r,'WrongVersion'),
         (fixed({'levels':[]}),id0,r,'NoDirectParents'),(fixed({'levels':[[],[A]]}),id0,r,'NoDirectParents'),
         (wrongroot,id0,r,'CommitmentMismatch'),(wrongroot,id0,roots[1],'HashMismatch'),
         (w,id0[:-1],r,'InvalidReference'),(w,id0,r[:-1],'InvalidReference'),(b'',id0,r,'WireSize'),
         (w[:-1],id0,r,'MalformedHeader'),(fixed({'commitment':r[:-1]}),id0,r,'MalformedHeader'),
         (fixed({'work':bytes(25)}),id0,r,'MalformedHeader'),
         (packet(wire_text(base)+' parents { cumulativeLevel: 1 }'),id0,r,'MalformedHeader')]
    for i,(wire,ref,root,err) in enumerate(neg):
        code.extend([f'test "refusal {i} {err}" {{',profile_line,f'assert inspect(profile,{arr(wire)},{arr(ref)},{arr(root)}) is .Err(.{err})','}'])
    code.extend(['test "local input cap before decoding" {',profile_line,'let bytes:Vec<u8>=[];for i in 0..4097{bytes.push(0)}',
                  'assert inspect(profile,bytes,'+arr(id0)+','+arr(r)+') is .Err(.WireSize)','}'])
    (d/'app/generated_tests.blood').write_text('\n'.join(code)+'\n')
    env=dict(os.environ,BLOOD_OFFLINE='1',BLOOD_TOOLCHAIN_AUTO='0',BLOOD_NO_VERDICT_CACHE='1',BLOOD_PKG_CACHE=str(d/'cache'))
    for args in [['check','app'],['lint','app'],['test','app','--engine','vm'],['test','app','--engine','native','--release']]:
        subprocess.run([bexe,*args],cwd=d,env=env,check=True)
    print(json.dumps(dict(officialCommit='e14645cb9ff99d0d01ad10f3ac5833a7791ee2ff',sourceSHA256=pins,syntheticHeaders=receipts,
        compiledReferencePreimages=len(cases),negativeCases=len(neg)+1,claimsLiveBlocks=False),indent=2))
