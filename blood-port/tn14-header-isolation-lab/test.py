#!/usr/bin/env python3
"""Offline: official TN14 Rust metadata verdicts vs native Blood receipt pipeline."""
import hashlib,json,os,re,runpy,shutil,subprocess,sys,tempfile
from pathlib import Path
if len(sys.argv)not in(2,3)or not __debug__:raise SystemExit('usage: python3 test.py PINNED_TN14_SOURCE [PINNED_PROTO_SCHEMA_ROOT]')
here=Path(__file__).resolve().parent;port=here.parent;ref=Path(sys.argv[1]).resolve()
schema=(Path(sys.argv[2]).resolve()if len(sys.argv)==3 else ref)/'protocol/p2p/proto'
pins={'consensus/src/pipeline/header_processor/pre_ghostdag_validation.rs':'7a1ca0ec2032d5fd8ed042c30d2ec1bb070a51ba1b918b6d48c68d07083fb767',
'consensus/core/src/blockhash.rs':'5da383868cccf60c7717493e9a09aca4c30c24b0d93d58ab6775af57ff822728',
'consensus/core/src/config/bps.rs':'83d237e2160d7ccb6d4400bc0cf32e4409ae67aef751559344bc533e2b625957',
'consensus/core/src/config/constants.rs':'e7994573e3cd7fa8e558ef12dd7366beb1a1ef2579a7093fe6666c793a5ea5e1',
'consensus/core/src/config/params.rs':'c05c95f2634a741f168ae863b941a5a652fc86ce374e4657fd88d51cfb016e2b'}
for path,sha in pins.items():
    if hashlib.sha256((ref/path).read_bytes()).hexdigest()!=sha:raise SystemExit('source mismatch: '+path)
assert hashlib.sha256((schema/'p2p.proto').read_bytes()).hexdigest()=='eacba20db133db5fa9aabb2037d604b54c874fa68c210c8b8868dd3e69eae2fb'
assert hashlib.sha256((port/'block-validation/isolation.blood').read_bytes()).hexdigest()=='e385d97e0eed5bda7b1a154825b7886548045b7d5bc7caf72b929160e84e5f46'
oracle=(ref/next(iter(pins))).read_text()
config=re.search(r'pub const TESTNET14_PARAMS: Params = Params \{(.*?)\n\};',(ref/'consensus/core/src/config/params.rs').read_text(),re.S).group(1)
assert 'blockrate: BlockrateParams::new::<10>()'in config and 'timestamp_deviation_tolerance: TIMESTAMP_DEVIATION_TOLERANCE' in config
assert 'skip_proof_of_work: false' in config and 'max_block_level: 250' in config
assert 'Hash::from_bytes([0xfe; HASH_SIZE])' in (ref/'consensus/core/src/blockhash.rs').read_text()
deviation=re.search(r'pub const TIMESTAMP_DEVIATION_TOLERANCE: u64 = \d+;', (ref/'consensus/core/src/config/constants.rs').read_text()).group()
bps=(ref/'consensus/core/src/config/bps.rs').read_text()
def fn(text,pat):
    start=text.index(pat);end=text.index('\n    }',start)+6;return text[start:end]
fns=['check_header_version','check_block_timestamp_in_isolation','check_parents_limit','check_parents_not_origin']
isolation=fn(oracle,'pub(super) fn validate_header_in_isolation(')
assert re.findall(r'(?:self\.|Self::)(check_[a-z_]+)\(header\)',isolation)==fns+['check_pow_and_calc_block_level']
rust='''#![allow(dead_code)]
use std::io::{self,BufRead};
use std::sync::atomic::{AtomicU64,Ordering};
static CLOCK:AtomicU64=AtomicU64::new(0);
fn unix_now()->u64{CLOCK.load(Ordering::Relaxed)}
#[derive(Clone,Copy)]struct H([u8;32]);impl H{fn is_origin(&self)->bool{self.0==[0xfe;32]}}
struct Header{version:u16,timestamp:u64,parents:Vec<H>}impl Header{fn direct_parents(&self)->&[H]{&self.parents}}
#[derive(Debug)]enum RuleError{WrongBlockVersion(u16,u16),TimeTooFarIntoTheFuture(u64,u64),NoParents,TooManyParents(usize,usize),OriginParent}
type BlockProcessResult<T>=Result<T,RuleError>;
type KType=u16; struct Bps<const BPS:u64>;
struct HeaderProcessor{block_version:u16,timestamp_deviation_tolerance:u64,max_block_parents:u8}
'''+deviation+'\nimpl<const BPS:u64>Bps<BPS>{'+fn(bps,'pub const fn ghostdag_k()')+fn(bps,'pub const fn max_block_parents()')+'}\nimpl HeaderProcessor{'+''.join(fn(oracle,'fn '+n+'(') for n in fns)+'''
fn verdict(&self, header:&Header)->BlockProcessResult<()> {'''+isolation[isolation.index('self.check_header_version'):isolation.index('self.check_pow_and_calc')]+'''Ok(())} }
fn main(){let p=HeaderProcessor{block_version:3,timestamp_deviation_tolerance:TIMESTAMP_DEVIATION_TOLERANCE,max_block_parents:Bps::<10>::max_block_parents()};
assert_eq!(p.max_block_parents,16);assert_eq!(p.timestamp_deviation_tolerance,132);
for line in io::stdin().lock().lines(){let line=line.unwrap();let v:Vec<&str>=line.split(',').collect();let parents=v[3].as_bytes().chunks_exact(64).map(|b|{
let mut a=[0u8;32];for (i,pair)in b.chunks_exact(2).enumerate(){a[i]=u8::from_str_radix(std::str::from_utf8(pair).unwrap(),16).unwrap()}H(a)}).collect();
CLOCK.store(v[2].parse().unwrap(),Ordering::Relaxed);
match p.verdict(&Header{version:v[0].parse().unwrap(),timestamp:v[1].parse().unwrap(),parents}){
Ok(())=>println!("ContinueToProofCheck"),Err(e)=>println!("{:?}",e)}}}'''
A=bytes(range(32));O=bytes([254])*32;near=O[:-1]+b'\xfd'
rows=[(3,0,0,[[A]]),(3,132000,0,[[A]]),(3,132001,0,[[A]]),(3,133000,1000,[[A]*16]),(3,133001,1000,[[A]*16]),
      (2,132001,0,[[O]*17]),(3,132001,0,[[O]*17]),(3,0,0,[[O]*17]),(3,0,0,[[O]*16]),(3,0,0,[[near]]),
      (3,132001,0,[]),(3,132000,0,[]),(3,0,0,[[],[A]]),(3,0,0,[[A],[O]]),
      (3,0,0,[[A]*15+[O]]),(3,0,0,[[A]*17]),(0,0,0,[])]
tools=runpy.run_path(str(port/'peer-header-transport/verify_headers.py'))
protoc=os.environ.get('PROTOC')or shutil.which('protoc')or shutil.which('vtkprotoc-pv5.13')
assert protoc
bexe=os.environ.get('BLOOD','blood');rustc=os.environ.get('RUSTC','rustc')
assert '0.0.22'in subprocess.check_output([bexe,'--version'],text=True)
def arr(b):return '['+','.join(map(str,b))+']'
with tempfile.TemporaryDirectory(prefix='blood-tn14-preflight-')as name:
    d=Path(name)
    (d/'oracle.rs').write_text(rust);subprocess.run([rustc,'--edition=2021',d/'oracle.rs','-o',d/'oracle'],check=True)
    inputs=''.join(f'{v},{t},{now},'+b''.join(ls[0]if ls else []).hex()+'\n' for v,t,now,ls in rows)
    results=subprocess.check_output([d/'oracle'],input=inputs,text=True).splitlines()
    def stage(n,sub,files):
        path=d/n;path.mkdir(parents=True)
        for f in files:shutil.copyfile(port/sub/f,path/f)
    stage('deps/header-parser','core-workspace/header',['package.blood','header.blood','parse.blood','hash.blood'])
    stage('transport','peer-header-transport/transport',['package.blood','wire.blood'])
    stage('profile','tn14-profile-lab',['package.blood','profile.blood'])
    stage('v3','tn14-header-v3-lab',['package.blood','header_v3.blood'])
    stage('pow','core-workspace/pow',['package.blood','pow.blood','target.blood'])
    stage('isolation','block-validation',['package.blood','isolation.blood'])
    package=d/'isolation/package.blood'
    src=package.read_text();assert src.count('deps: [')==1
    package.write_text(src.replace('deps: [','deps: [Dep{name:"kaspa_tn14_profile"},Dep{name:"kaspa_peer_header_transport"},Dep{name:"kaspa_tn14_header_v3"},'))
    shutil.copyfile(here/'preflight.blood.addition',d/'isolation/preflight.blood')
    (d/'workspace.blood').write_text('Workspace{members:["deps/header-parser","transport","profile","v3","pow","isolation"],toolchain:"0.0.22"}')
    profile=json.loads((port/'tn14-profile-lab/reference.json').read_text())
    root=bytes.fromhex('dccac8b98888c08cbe9270f976f7ff94761fe768518d135caff21b0628de7711')
    pl='let .Ok(p)=kaspa.tn14_profile.identify("kaspa-testnet-14",14,kaspa.tn14_profile.genesis_id(),'+arr(bytes.fromhex(profile['preimage']))+') else{assert false;return}'
    code=['namespace kaspa.block_validation']; wires=[]
    for i,((version,t,now,levels),res) in enumerate(zip(rows,results,strict=True)):
        h=dict(version=version,levels=levels,timestamp=t,bits=23,nonce=567,daa=0,blue=0,work=b'',merkle=bytes(32),accepted=bytes(32),pruning=bytes(32),commitment=root)
        wire=subprocess.check_output([protoc,'-I'+str(schema),'--encode=protowire.BlockHeader','p2p.proto'],input=tools['header_text'](h).encode())
        canonical=tools['make_preimage'](h);ident=tools['digest'](canonical);wires.append((wire,ident))
        code.extend([f'test "compiled ordered Rust metadata case {i}" {{',pl,
                     f'let answer=tn14_metadata_preflight(p,{arr(wire)},{arr(ident)},{arr(root)},{now})'])
        if res=='ContinueToProofCheck':code.extend(['let .ContinueToProofCheck(r)=answer else{assert false;return}',f'assert kaspa.tn14_header_v3.block_id(r)=={arr(ident)}'])
        else:code.append(f'assert answer is .Rejected(.{res.replace(" ","")})')
        code.append('}')
    wire,ident=wires[0]
    local=[(wire,ident,root,2**64-1,'.InvalidClock'),(wire,ident[:-1],root,0,'.Wire(.InvalidReference)'),
           (wire,bytes(32),root,0,'.Wire(.HashMismatch)'),(wire,ident,bytes(32),0,'.Wire(.CommitmentMismatch)'),
           (wire[:-1],ident,root,0,'.Wire(.MalformedHeader)')]
    for i,(w,ix,rt,now,expect) in enumerate(local):
        code.extend([f'test "local wrapper refusal {i}" {{',pl,f'assert tn14_metadata_preflight(p,{arr(w)},{arr(ix)},{arr(rt)},{now}) is {expect}','}'])
    (d/'isolation/generated_tests.blood').write_text('\n'.join(code))
    env=dict(os.environ,BLOOD_OFFLINE='1',BLOOD_TOOLCHAIN_AUTO='0',BLOOD_NO_VERDICT_CACHE='1',BLOOD_PKG_CACHE=str(d/'cache'))
    for args in [['check','isolation'],['lint','isolation'],['test','isolation','--engine','vm'],['test','isolation','--engine','native','--release']]:
        subprocess.run([bexe,*args],cwd=d,env=env,check=True)
    print(json.dumps(dict(pinned='e14645cb9ff99d0d01ad10f3ac5833a7791ee2ff',sources=pins,rustMetadataCases=len(rows),
                          rustVerdicts=results,localRefusals=len(local),positiveBoundary='ContinueToProofCheck; no block admitted'),indent=2))
