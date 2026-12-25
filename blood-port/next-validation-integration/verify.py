#!/usr/bin/env python3
"""Source-only functional comparison against pinned v2.3.0; offline by design."""
import argparse, hashlib, json, os, re, shutil, subprocess, tempfile
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument('--upstream',type=Path,required=True)
p.add_argument('--native',action='store_true')
args=p.parse_args(); here=Path(__file__).resolve().parent; bp=here.parent
def checked(p,sha):
 b=p.read_bytes()
 if hashlib.sha256(b).hexdigest()!=sha:raise SystemExit(f'pinned source mismatch: {p.name}')
 return b.decode()
def method(src,name):
 start=src.index('fn '+name+'(');i=src.index('{',start)+1; depth=1
 while depth:
  depth+=(src[i]=='{')-(src[i]=='}');i+=1
 return src[start:i]
def arr(x):return '['+','.join(map(str,bytes.fromhex(x)))+']'
v=checked(args.upstream/'consensus/src/processes/transaction_validator/tx_validation_in_header_context.rs','3790dbc361c1adc6acf4e74ea503361910e7f09658caac097edd3f1e6b393abb')
body=checked(args.upstream/'consensus/src/pipeline/body_processor/body_validation_in_context.rs','69b316fe40aeb1f35b57258085cb2fa1fd0d8fd10251eb058568bfd2a864d2f0')
constants=checked(args.upstream/'consensus/core/src/constants.rs','e972b0582b2e40566cb0fc1140da7cd7de88d681104a0b6b63d7a5b2e06d3a2e')
records=json.loads(checked(bp/'cli-replay/public-tn10-same-block/vectors.json','4aeef040618301b3c9c16afab79e003a67cd3f7403d900cb94beed3f09bf2f49'))
raw=json.loads(checked(bp/'cli-replay/public-tn10-same-block/source.json','cf9c03a44a9e29a57fb7cf2bbedcca0abac54f91c4c97736abc2aeea1d80cc7f'))
assert len(records)==len(raw['blocks'])==10
# Actual upstream processor and validator bodies. Only std scaffolding for
# clock lookup, typed inputs, and our test-output representation is supplied.
rs="""
use std::{sync::Arc,cell::LazyCell as Lazy,io::{self,BufRead}};
struct Input{sequence:u64} struct Transaction{inputs:Vec<Input>,lock_time:u64}
impl Transaction {fn id(&self)->u64{1}}
struct Header {daa_score:u64} struct Block{header:Header,transactions:Vec<Transaction>}
impl Block {fn hash(&self)->u64{0}}
struct Window(Option<u64>); impl Window{
 fn calc_past_median_time_for_known_hash(&self,_:u64)->BlockProcessResult<u64>{self.0.ok_or(RuleError::Missing)}
}
struct TransactionValidator; #[derive(Clone)] enum TxRuleError{NotFinalized(usize)}
#[derive(Clone)] enum RuleError{Missing,TxInContextFailed(u64,TxRuleError)}
type BlockProcessResult<T>=Result<T,RuleError>;type TxResult<T>=Result<T,TxRuleError>;
struct BlockBodyProcessor{window_manager:Window,transaction_validator:TransactionValidator}
ENUMS
CONSTANT
impl TransactionValidator { METHODS }
impl BlockBodyProcessor { PROCESSOR }
fn main(){for line in io::stdin().lock().lines(){
 let s=line.unwrap();let a:Vec<u64>=s.split_whitespace().map(|v|v.parse().unwrap()).collect();
 let p=Arc::new(BlockBodyProcessor{window_manager:Window(if a[0]==1{Some(a[2])}else{None}),transaction_validator:TransactionValidator});
 let block=Block{header:Header{daa_score:a[1]},transactions:vec![Transaction{lock_time:a[3],inputs:a[4..].iter().map(|s|Input{sequence:*s}).collect()}]};
 match p.check_block_transactions_in_context(&block) {Ok(())=>println!("ok"),Err(RuleError::Missing)=>println!("pmt"),
 Err(RuleError::TxInContextFailed(_,TxRuleError::NotFinalized(i)))=>println!("input:{i}")}
}}
""".replace('ENUMS',v[v.index('pub(crate) enum LockTimeType'):v.index('impl TransactionValidator')]).replace('CONSTANT',re.search(r'pub const LOCK_TIME_THRESHOLD: [^;]+;',constants)[0]).replace('METHODS','\n'.join(method(v,k) for k in ['get_lock_time_type','validate_tx_in_header_context','check_tx_is_finalized'])).replace('PROCESSOR',method(body,'check_block_transactions_in_context'))
with tempfile.TemporaryDirectory(prefix='blood-next-body-clock-') as tmp:
 w=Path(tmp); (w/'oracle.rs').write_text(rs)
 c=os.environ.get('RUSTC','rustc');print(subprocess.check_output([c,'--version'],text=True).strip(),flush=True)
 subprocess.run([c,'--edition','2024','-Awarnings',str(w/'oracle.rs'),'-o',str(w/'oracle')],check=True)
 cases=[]; M=2**64-1; T=500000000000
 for d,median in ((198,T),(199,T+1),(200,T+2),(T-1,M)):
  for lo in (0,198,199,200,T-1,T,T+1,T+2,M):
   for seq in ([],[M],[3],[M,4,M],[M,M,1],[M,M,M]):
    cases.append((1,d,median,lo,seq))
 for lo in (0,T,T+1):
  for seq in ([],[M],[0,M]):cases.append((0,5,0,lo,seq))
 data=''.join(' '.join(map(str,[have,d,m,lo,*seq]))+'\n' for have,d,m,lo,seq in cases)
 out=subprocess.run([str(w/'oracle')],input=data,text=True,check=True,capture_output=True).stdout.splitlines()
 if len(cases)!=len(out): raise ValueError('incomplete reference result')
 lines=['namespace kaspa.body_clock']
 for k,((have,d,m,lo,seq),o) in enumerate(zip(cases,out)):
  if k%20==0:lines.append(f'test "actual Rust body finality group {k}" {{')
  clocks=f'.Some([{d},{m}])' if have else '.None'
  verdict='.Checked(1)' if o=='ok' else '.NeedMedian(7)' if o=='pmt' else f'.NotFinalized(7,{int(o.split(":")[1])})'
  lines.append(f'assert ordinary_clock({lo},{seq},7,{clocks})=={verdict}')
  if k%20==19 or k==len(cases)-1:lines.append('}')
 lines+=['test "missing independently derived DAA prevents a DAA verdict" {','assert ordinary_clock(42,[std.u64.MAX],3,.None)==.NeedDaa(3)','}']
 # Exact existing canonical records; body-finality expected from raw public lock times, not synthetic fields.
 genesis='f896a3034873be1739fc4359236899fd3d65d2bc94f9780df0d0da3eb1cc4370'
 lines+=['fn genesis()->[u8;32]{'+arr(genesis)+'}',
 '''fn anchor()->kaspa.header_pipeline.Anchor{
 let id:Vec<u8>=[];for b in genesis(){id.push(b)}
 kaspa.header_pipeline.Anchor{record:kaspa.daa_consensus.TrustedRecord{block_id:move id,blue_work_be:Vec.filled(24,0u8),blue_score:0,daa_score:0,bits:0x1e7fffff,timestamp_ms:0x17c5f62fbb6},difficulty_cache:[],median_cache:[],complete:true}}''']
 for i,(r,b) in enumerate(zip(records,raw['blocks'])):
  assert all(int(t.get('lockTime',0))==0 for t in b['transactions']) and len(b['transactions'])==r['transaction_count']
  lines.append(f'fn h{i}()->Vec<u8>{{{arr(r["header_hex"])}}}\nfn id{i}()->[u8;32]{{{arr(r["hash"])}}}\nfn b{i}()->Vec<Vec<u8>>{{['+','.join(arr(s) for s in r['tx_preimages'])+']}')
  lines.append(f'test "public TN10 {i} zero-lock body is not current authority" {{\nlet x=review_tn10(h{i}(),id{i}(),b{i}(),{r["now_ms"]},anchor(),[],genesis())\nassert x is .WaitingForHistory(.MissingParent,.Checked({r["transaction_count"]}))\n}}')
 lines+=['test "wrong identity has no timing result" {assert review_tn10(h0(),id1(),b0(),0,anchor(),[],genesis()) is .BadIdentity(.IdentityMismatch)}',
 'test "swapped valid body has no timing result" {assert review_tn10(h0(),id0(),b1(),1730000000000,anchor(),[],genesis()) is .BadBody(.Rejected(.BadMerkleRoot(_,_)))}',
 'test "unparseable header has no timing result" {assert review_tn10([],id0(),b0(),0,anchor(),[],genesis()) is .BadIdentity(.MalformedHeader)}']
 # Stage existing product files unchanged. Manifests omit test-only packages/toolchain declarations.
 mods={'header':('core-workspace/header','header hash parse'),'pow':('core-workspace/pow','pow target'),'isolation':('block-validation','isolation'),'hc':('contextual-header-validation','context'),'reach':('reachability','reachability'),'order':('selected-parent-order','order'),'ghostdag':('core-workspace/ghostdag','coloring'),'work':('block-work','work'),'daa':('daa-consensus-check','check daa candidate'),'pipeline':('header-consensus-pipeline','pipeline'),'body':('core-workspace/body','parse'),'codec':('core-workspace/txcodec','tx blake2 blake3'),'merkle':('core-workspace/merkle','branch tree'),'tx':('transaction-validation','validation'),'bodyval':('block-body-validation','body_isolation'),'admission':('block-admission-pipeline','admission'),'clock':('transaction-context-validation','contextual'),'mass':('storage-mass','mass'),'digest':('script-crypto','hash_ops sighash'),'verification':('signature-verification','verify'),'sigcontext':('script-signature-context','context'),'review':(here.name,'finality')}
 for n,(base,src) in mods.items():
  dest=w/n; dest.mkdir(); source=bp/base
  for s in src.split():shutil.copy2(source/(s+'.blood'),dest/(s+'.blood'))
  mf=(source/'package.blood').read_text()
  if n=='hc':mf=re.sub(r'^\s*test_deps:.*?\]\s*$', '',mf,flags=re.M)
  if n=='reach':mf=re.sub(r'^\s*toolchain:.*$', '',mf,flags=re.M)
  if n=='daa':
   if (source/'target.blood').read_bytes()!=(bp/'core-workspace/pow/target.blood').read_bytes():raise ValueError('shared target mismatch')
   mf=mf.replace('caps: []','caps: []\n deps:[Dep {name:"kaspa_pow"}]')
  (dest/'package.blood').write_text(mf)
 (w/'review/parity_tests.blood').write_text('\n'.join(lines)+'\n')
 (w/'workspace.blood').write_text('Workspace { members:'+json.dumps(list(mods))+',toolchain:"0.0.22"}\n')
 print(f'{len(out)} compiled-Rust verdicts; 10 pinned complete bodies / {sum(r["transaction_count"] for r in records)} transactions; no network',flush=True)
 env={**os.environ,'BLOOD_TOOLCHAIN_AUTO':'0','BLOOD_OFFLINE':'1','BLOOD_NO_VERDICT_CACHE':'1'}
 for cmd in (['blood','check'],['blood','test','--engine','vm'],*([['blood','test','--engine','native','--dev']] if args.native else [])):
  subprocess.run(cmd,cwd=w,env=env,check=True)
