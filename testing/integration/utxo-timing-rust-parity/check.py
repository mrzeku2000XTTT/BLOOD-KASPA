#!/usr/bin/env python3
"""Offline cross-language regression of BLOOD-KASPA's unchanged UTXO timing checks."""
import argparse, hashlib, os, random, re, shutil, subprocess, tempfile
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument("--upstream",type=Path,required=True,help="official Rusty Kaspa v2.3.0 source")
p.add_argument("--blood-repo",type=Path,required=True,help="BLOOD-KASPA checkout")
p.add_argument("--native",action="store_true",help="also run Blood native backend (requires Clang)")
args=p.parse_args()
def read_checked(path,expected):
    b=path.read_bytes()
    if hashlib.sha256(b).hexdigest()!=expected: raise SystemExit(f"pinned upstream source mismatch: {path}")
    return b.decode()
def method(src,name):
    start=src.index(f"fn {name}("); end=src.index("{",start)+1; level=1
    while level:
        level+=(src[end]=="{")-(src[end]=="}");end+=1
    return src[start:end]
src=read_checked(args.upstream/"consensus/src/processes/transaction_validator/tx_validation_in_utxo_context.rs","8e6f22b0f0280df9c3baad39654e3ce15c0b25cc5a97b720add1bbdc721e6786")
const=read_checked(args.upstream/"consensus/core/src/constants.rs","e972b0582b2e40566cb0fc1140da7cd7de88d681104a0b6b63d7a5b2e06d3a2e")
h=r"""
use std::io::{self, BufRead};
struct Input { previous_outpoint: usize, sequence:u64 }
struct Entry { block_daa_score:u64,is_coinbase:bool }
trait VerifiableTransaction { fn populated_inputs(&self)->impl Iterator<Item=(&Input,&Entry)>; }
struct One(Input, Entry);
impl VerifiableTransaction for One {fn populated_inputs(&self)->impl Iterator<Item=(&Input,&Entry)> {std::iter::once((&self.0,&self.1))}}
#[allow(dead_code)] enum TxRuleError {ImmatureCoinbaseSpend(usize,usize,u64,u64,u64),SequenceLockConditionsAreNotMet}
type TxResult<T>=Result<T,TxRuleError>;
struct TransactionValidator {coinbase_maturity:u64}
CONSTANTS
impl TransactionValidator {
METHODS
}
fn main(){
 let v=TransactionValidator{coinbase_maturity:1000};
 for l in io::stdin().lock().lines(){
    let b=l.unwrap();let x:Vec<u64>=b.split_whitespace().map(|s| s.parse().unwrap()).collect();
    let tx=One(Input{previous_outpoint:0,sequence:x[1]},Entry{is_coinbase:x[0]==1,block_daa_score:x[2]});
    println!("{} {}",v.check_transaction_coinbase_maturity(&tx,x[3]).is_ok(),TransactionValidator::check_sequence_lock(&tx,x[3]).is_ok());
 }
}
""".replace("METHODS","\n".join(method(src,k) for k in ("check_transaction_coinbase_maturity","check_sequence_lock"))).replace("CONSTANTS","\n".join(re.search(fr'pub const {k}: [^;]+;',const)[0] for k in ("SEQUENCE_LOCK_TIME_MASK","SEQUENCE_LOCK_TIME_DISABLED")))
I=2**63-1; U=2**64-1; mask=2**32-1; dis=1<<63
rows=set()
# Every shared-domain pair is tested with coinbase flag on and off.
def row(seq,d,p):
    if 0<=d<=I and 0<=p<=I and (seq&dis or d+(seq&mask)<=I):
        for c in (0,1): rows.add((c,seq,d,p))
for d in [0,1,100,500000000,I-1001,I]:
    for seq in [0,1,3,0xffff,mask,1<<32,(1<<48)|2,dis,dis|mask,U]:
        for p in [0,I,d,d-1,d+1,d+999,d+1000,d+1001,d+(seq&mask)-1,d+(seq&mask),d+(seq&mask)+1]:
            row(seq,d,p)
rng=random.Random(23731)
for i in range(80):
    d=rng.randrange(1<<40); seq=rng.randrange(1<<64)
    row(seq,d,d+rng.choice((-1,0,1,999,1000,1001,seq&mask,(seq&mask)-1)))
rows=sorted(rows)
with tempfile.TemporaryDirectory(prefix='kaspa-rust-blood-timing-') as t:
    temp=Path(t); (temp/"oracle.rs").write_text(h);rustc=os.environ.get("RUSTC","rustc")
    print(subprocess.check_output([rustc,"--version"],text=True).strip(),flush=True)
    subprocess.run([rustc,"--edition","2024","-C","overflow-checks=yes",str(temp/"oracle.rs"),"-o",str(temp/"oracle")],check=True)
    data=''.join(' '.join(map(str,row))+'\n' for row in rows)
    verdicts=subprocess.run([str(temp/"oracle")],input=data,text=True,check=True,capture_output=True).stdout.splitlines()
    if len(verdicts)!=len(rows):raise RuntimeError("missing Rust verdicts")
    modules={'context':('transaction-context-validation',['package','contextual']),'isolation':('transaction-validation',['package','validation']),'mass':('storage-mass',['package','mass']),'digest':('script-crypto',['package','hash_ops','sighash']),'verification':('signature-verification',['package','verify']),'sigcontext':('script-signature-context',['package','context'])}
    for alias,(name,files) in modules.items():
        (temp/alias).mkdir()
        for f in files:shutil.copyfile(args.blood_repo/'blood-port'/name/(f+'.blood'),temp/alias/(f+'.blood'))
    (temp/'workspace.blood').write_text('Workspace { members: ["context","isolation","mass","digest","verification","sigcontext"], toolchain:"0.0.22" }\n')
    # Use one table per small group. Every expected value comes from the actual compiled Rust.
    # Keep compiler source small by representing rows with a table struct.
    lines=['namespace kaspa.context_validation', 'struct ParityRow { c:bool, s:u64, d:u64, p:u64, m:bool, r:bool }',
      'fn check_row(v:ParityRow) {',
      '    let .Ok(m) = coinbase_mature(v.c,v.d,v.p) else {assert false;return}',
      '    let .Ok(r) = relative_finalized(v.s,v.d,v.p) else {assert false;return}',
      '    assert m==v.m','    assert r==v.r','}']
    for k in range(0,len(rows),20):
        lines.append(f'test "rust-context-{k:04d}" {{')
        for (c,s,d,p),v in zip(rows[k:k+20],verdicts[k:k+20]):
            m,r=v.split()
            lines.append(f'check_row(ParityRow {{ c:{str(bool(c)).lower()}, s:{s}, d:{d}, p:{p}, m:{m}, r:{r} }})')
        lines.append('}')
    lines+=['test "Blood rejects values outside its explicitly supported signed DAA domain" {',
        f'assert coinbase_mature(true,{I+1},0) is .Err(.ContextRange)',
        f'assert coinbase_mature(false,0,{I+1}) is .Err(.ContextRange)',
        f'assert relative_finalized(1,{I},{I}) is .Err(.ContextRange)',
        f'assert relative_finalized({dis},0,{I+1}) is .Err(.ContextRange)','}']
    (temp/'context'/'differential_tests.blood').write_text('\n'.join(lines)+'\n')
    print(f'{len(rows)} shared-domain cases; {2*len(rows)} actual Rust verdicts; 4 explicit Blood-only bounds assertions.',flush=True)
    env={**os.environ,'BLOOD_TOOLCHAIN_AUTO':'0','BLOOD_OFFLINE':'1','BLOOD_NO_VERDICT_CACHE':'1'}
    for backend in (["vm","native"] if args.native else ["vm"]):
        subprocess.run(["blood","test","--engine",backend,"--all-reaching"],cwd=temp,check=True,env=env)
