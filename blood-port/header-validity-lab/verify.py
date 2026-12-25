#!/usr/bin/env python3
"""Offline parity harness. Compile actual pinned Rust methods; send identical fields to Blood."""
import hashlib,json,os,pathlib,subprocess,tempfile
from datetime import datetime
P=pathlib.Path(__file__).resolve().parent
ROOT=pathlib.Path(os.environ.get("KASPA_UPSTREAM",str(P.parent.parent))).resolve()
src=ROOT/'consensus/src/pipeline/header_processor/pre_ghostdag_validation.rs'
hashsrc=ROOT/'consensus/core/src/blockhash.rs'
capture=P.parent/'live-header-fixtures/fixtures/tn10-getblocks.json'
for p,sha in [(src,'7a1ca0ec2032d5fd8ed042c30d2ec1bb070a51ba1b918b6d48c68d07083fb767'),(hashsrc,'5da383868cccf60c7717493e9a09aca4c30c24b0d93d58ab6775af57ff822728'),(capture,'757bed5d33a83189739caffe524a3e9223c2601f97356f61c1b478ecd9d7f6aa')]:
    if hashlib.sha256(p.read_bytes()).hexdigest()!=sha: raise RuntimeError('source pin mismatch: '+str(p))
s=src.read_text()
def method(name):
    a=s.index('    fn '+name+'(')
    b=s.index('\n    }',a)+6
    return s[a:b]
assert 'Hash::from_bytes([0xfe; HASH_SIZE])' in hashsrc.read_text()
assert 'TIMESTAMP_DEVIATION_TOLERANCE: u64 = 132;' in (ROOT/'consensus/core/src/config/constants.rs').read_text()
assert 'BLOCK_VERSION: u16 = 2;' in (ROOT/'consensus/core/src/constants.rs').read_text()
fns=['check_header_version','check_block_timestamp_in_isolation','check_parents_limit','check_parents_not_origin']
assert all(s.index(fns[i]+'(')<s.index(fns[i+1]+'(') for i in range(3))
rust='''
use std::io::{self,BufRead};
use std::sync::atomic::{AtomicU64,Ordering};
static CLOCK: AtomicU64=AtomicU64::new(0);
fn unix_now()->u64 { CLOCK.load(Ordering::Relaxed) }
type Hash=[u8;32];
trait IsOrigin {fn is_origin(&self)->bool;}
impl IsOrigin for Hash {fn is_origin(&self)->bool { *self==[0xfe;32] }}
struct Header {version:u16,timestamp:u64,parents:Vec<Hash>}
impl Header { fn direct_parents(&self)->&[Hash]{&self.parents} }
#[derive(Debug)] #[allow(dead_code)]
enum RuleError { WrongBlockVersion(u16,u16), TimeTooFarIntoTheFuture(u64,u64), NoParents, TooManyParents(usize,usize), OriginParent }
type BlockProcessResult<T>=Result<T,RuleError>;
struct HeaderProcessor {block_version:u16,timestamp_deviation_tolerance:u64,max_block_parents:u8}
impl HeaderProcessor {
'''+ '\n'.join(map(method,fns))+'''
fn run(&self,h:&Header)->BlockProcessResult<()>{
self.check_header_version(h)?;self.check_block_timestamp_in_isolation(h)?;
self.check_parents_limit(h)?;Self::check_parents_not_origin(h)
}}
fn main(){
let p=HeaderProcessor{block_version:2,timestamp_deviation_tolerance:132,max_block_parents:16};
for line in io::stdin().lock().lines() { let s=line.unwrap(); let mut a=s.split(',');
let version=a.next().unwrap().parse().unwrap();let timestamp=a.next().unwrap().parse().unwrap();
let now:u64=a.next().unwrap().parse().unwrap();assert!(now<=u64::MAX-132000);CLOCK.store(now,Ordering::Relaxed);
let raw=a.next().unwrap().as_bytes();assert_eq!(raw.len()%64,0);assert!(a.next().is_none());let mut parents=Vec::new();
for h in raw.chunks_exact(64){let mut v=[0u8;32];for (i,byte) in h.chunks_exact(2).enumerate(){v[i]=u8::from_str_radix(std::str::from_utf8(byte).unwrap(),16).unwrap();}parents.push(v);}
let status=match p.run(&Header{version,timestamp,parents}){Ok(())=>"ContinueToPow",Err(RuleError::WrongBlockVersion(..))=>"WrongVersion",Err(RuleError::TimeTooFarIntoTheFuture(..))=>"FutureTime",Err(RuleError::NoParents)=>"NoParents",Err(RuleError::TooManyParents(..))=>"TooManyParents",Err(RuleError::OriginParent)=>"OriginParent"};println!("{}",status);
}}
'''
rows=[]; controls=[]
def add(label,v,t,n,parents): rows.append((label,v,t,n,bytes(parents)))
M=2**64-1; Z=bytes(32); O=bytes([254])*32
for v in (0,1,2,3,65535):
    add('version'+str(v),v,100,100,Z)
for t,n in ((0,0),(132000,0),(132001,0),(999+132000,999),(1000+132000,999),(M,M-132000),(M,M-132001)):
    add('time'+str(len(rows)),2,t,n,Z)
for k in (0,1,2,8,15,16,17,32):
    add('count'+str(k),2,0,0,Z*k)
for i in range(32):
    b=bytearray(O); b[i]=0xfd; add('nearOrigin'+str(i),2,0,0,b)
for idx in (0,1,8,15):
    ps=[Z]*16;ps[idx]=O;add('origin'+str(idx),2,0,0,b''.join(ps))
add('versionBeforeFuture',1,132001,0,O*17);add('futureBeforeCount',2,132001,0,O*17)
add('countBeforeOrigin',2,132000,0,O*17);add('dupesNotRejectedHere',2,10,0,Z+Z)
j=json.loads(capture.read_text()); now=int(datetime.fromisoformat(j['capture']['received_at_utc']).timestamp()*1000)
for block in j['capture']['response']['blocks']:
    h=block['header']; ps=b''.join(bytes.fromhex(x) for x in h['parents'][0]['parentHashes'])
    add('recorded '+block['verboseData']['hash'],int(h['version']),int(h['timestamp']),now,ps)
controls=[('short hash',2,0,0,Z[:-1],'MalformedParentBytes'),('partial last hash',2,0,0,Z+b'\0','MalformedParentBytes'),('bad host clock',2,0,M,'','UnsafeClock'),('unsafe clock edge',2,0,M-132000+1,Z,'UnsafeClock')]
with tempfile.TemporaryDirectory(prefix='tn10-prefix-') as d:
    tmp=pathlib.Path(d);(tmp/'oracle.rs').write_text(rust)
    rustc=os.environ.get('RUSTC','rustc'); blood=os.environ.get('BLOOD','blood')
    def run(a,**kw): return subprocess.run(a,cwd=tmp,check=True,**kw)
    run([rustc,'--edition','2024','-D','warnings','oracle.rs','-o','oracle'])
    inp=''.join(f'{v},{t},{n},{bs.hex()}\n' for _,v,t,n,bs in rows)
    out=run(['./oracle'],text=True,input=inp,capture_output=True).stdout.splitlines()
    assert len(rows)==len(out)
    assert all(e=='ContinueToPow' for row,e in zip(rows,out) if row[0].startswith('recorded'))
    for f in ['header_prefix.blood','package.blood']:(tmp/f).write_bytes((P/f).read_bytes())
    tests=['namespace kaspa.header_prefix']
    for name,v,t,n,b,e in [(*row,e) for row,e in zip(rows,out)]+controls:
        tests.append(f'test "{name}" {{\n    assert validate_tn10_prefix({v},{t},{n},[{",".join(str(x) for x in b)}]) == .{e}\n}}')
    (tmp/'oracle_tests.blood').write_text('\n\n'.join(tests)+'\n')
    print(f'{len(rows)} Rust reference cases, {len(controls)} extra Blood adapter guards, including 5 captured TN10 prefix cases.',flush=True)
    for args in (['--version'],['check'],['lint'],['test','--engine','vm']):
        run([blood,*args])
    if os.environ.get('NATIVE')=='1':run([blood,'test','--engine','native'])
    if os.environ.get('PUBLIC_REPO'):
        import shutil
        pub=pathlib.Path(os.environ['PUBLIC_REPO']).resolve()/'blood-port'
        iso=pub/'block-validation/isolation.blood'
        assert hashlib.sha256(iso.read_bytes()).hexdigest()=='e385d97e0eed5bda7b1a154825b7886548045b7d5bc7caf72b929160e84e5f46'
        w=tmp/'cross';w.mkdir()
        for dst,src,files in [('header',pub/'core-workspace/header',['package','header','hash','parse']),('pow',pub/'core-workspace/pow',['package','pow','target']),('block-validation',pub/'block-validation',['package','isolation'])]:
            (w/dst).mkdir()
            for f in files:shutil.copyfile(src/(f+'.blood'),w/dst/(f+'.blood'))
        (w/'workspace.blood').write_text('Workspace { members: ["header","pow","block-validation"], toolchain: "0.0.22" }\n')
        q=['namespace kaspa.block_validation']
        for row,e in zip(rows,out):
            name,v,t,n,b=row
            result={'ContinueToPow':'.None','WrongVersion':f'.Some(.Rejected(.WrongBlockVersion({v},2)))','FutureTime':f'.Some(.Rejected(.TimeTooFarIntoTheFuture({t},{n+132000})))','NoParents':'.Some(.Rejected(.NoParents))','TooManyParents':f'.Some(.Rejected(.TooManyParents({len(b)//32},16)))','OriginParent':'.Some(.Rejected(.OriginParent))'}[e]
            q.append(f'test "{name}" {{\n    let h=kaspa.header.Header {{ version:{v},level_counts:[{len(b)//32}],parents:[{",".join(str(x) for x in b)}],hash_merkle_root:Vec.filled(32,0u8),accepted_id_merkle_root:Vec.filled(32,0u8),utxo_commitment:Vec.filled(32,0u8),timestamp:{t},bits:0,nonce:0,daa_score:0,blue_score:0,blue_work_be:Vec.filled(24,0u8),pruning_point:Vec.filled(32,0u8) }}\n    assert metadata_rejection(h,tn10_limits({n})) == {result}\n}}')
        (w/'block-validation/upstream_parity_tests.blood').write_text('\n\n'.join(q)+'\n')
        print('Checking unmodified public block-validation metadata_rejection directly, with real public header and proof packages.',flush=True)
        env=dict(os.environ,BLOOD_TOOLCHAIN_AUTO='0',BLOOD_OFFLINE='1',BLOOD_NO_VERDICT_CACHE='1')
        for cmd in (['check'],['test','--engine','vm'],['lint']):
            subprocess.run([blood,*cmd],cwd=w,check=True,env=env)
        if os.environ.get('NATIVE')=='1':subprocess.run([blood,'test','--engine','native'],cwd=w,check=True,env=env)
