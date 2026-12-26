"""Compile exact original header transaction finality and lazy body-context
transaction loop. Tiny caller PMT adapter; no parent/coinbase/UTXO authority."""
import hashlib,json,sys,subprocess,os
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parents[1]
pins={'consensus/src/pipeline/body_processor/body_validation_in_context.rs':'69b316fe40aeb1f35b57258085cb2fa1fd0d8fd10251eb058568bfd2a864d2f0','consensus/src/processes/transaction_validator/tx_validation_in_header_context.rs':'3790dbc361c1adc6acf4e74ea503361910e7f09658caac097edd3f1e6b393abb','consensus/core/src/constants.rs':'e972b0582b2e40566cb0fc1140da7cd7de88d681104a0b6b63d7a5b2e06d3a2e'}
def read(p):
 raw=(R/p).read_bytes();assert hashlib.sha256(raw).hexdigest()==pins[p],p;return raw.decode()
def balanced(s,start):
 i=s.index(start);k=s.index('{',i);dep=1;j=k+1
 while dep:dep+=(s[j]=='{')-(s[j]=='}');j+=1
 return s[i:j]
tx=read('consensus/src/processes/transaction_validator/tx_validation_in_header_context.rs')
body=read('consensus/src/pipeline/body_processor/body_validation_in_context.rs')
constant=next(l for l in read('consensus/core/src/constants.rs').splitlines() if l.startswith('pub const LOCK_TIME_THRESHOLD:'))
tximpl=balanced(tx,'pub(crate) enum LockTimeType')+'\n'+balanced(tx,'pub(crate) enum LockTimeArg')+'\n'+balanced(tx,'impl TransactionValidator')
bodyimpl='impl BlockBodyProcessor{'+balanced(body,'fn check_block_transactions_in_context')+'}'
src=r'''
#![allow(dead_code)]
use std::{cell::{Cell,LazyCell as Lazy},sync::Arc};
CONST
#[derive(Debug,Clone)]enum TxRuleError{NotFinalized(usize)}
type TxResult<T>=Result<T,TxRuleError>;
type Hash=[u8;32];
struct TransactionInput{sequence:u64}
struct Transaction{lock_time:u64,inputs:Vec<TransactionInput>,id:Hash}
impl Transaction{fn id(&self)->Hash{self.id}}
struct TransactionValidator;
TX_IMPL
#[derive(Debug,Clone)]enum RuleError{TxInContextFailed(Hash,TxRuleError),MissingPmt}
type BlockProcessResult<T>=Result<T,RuleError>;
struct Header{daa_score:u64}
struct Block{header:Header,transactions:Vec<Transaction>,id:Hash}
impl Block{fn hash(&self)->Hash{self.id}}
struct WindowManager{pmt:Option<u64>,calls:Cell<u32>}
impl WindowManager{
 fn calc_past_median_time_for_known_hash(&self,_:Hash)->BlockProcessResult<u64>{self.calls.set(self.calls.get()+1);self.pmt.ok_or(RuleError::MissingPmt)}
}
struct BlockBodyProcessor{window_manager:WindowManager,transaction_validator:TransactionValidator}
BODY_IMPL
fn hex(v:&[u8])->String{v.iter().map(|x|format!("{x:02x}")).collect()}
fn dehex(s:&str)->Vec<u8>{s.as_bytes().chunks_exact(2).map(|c|u8::from_str_radix(std::str::from_utf8(c).unwrap(),16).unwrap()).collect()}
fn mk(id:&str,lock:u64,seq:&[u64])->Transaction{Transaction{lock_time:lock,inputs:seq.iter().map(|&sequence|TransactionInput{sequence}).collect(),id:dehex(id).try_into().unwrap()}}
fn run(name:&str,id:&str,daa:u64,txs:Vec<Transaction>,pmt:Option<u64>){
 let b=Block{header:Header{daa_score:daa},transactions:txs,id:dehex(id).try_into().unwrap()};
 let p=Arc::new(BlockBodyProcessor{window_manager:WindowManager{pmt,calls:Cell::new(0)},transaction_validator:TransactionValidator});
 let r=match p.check_block_transactions_in_context(&b){
   Ok(())=>"OK".to_string(),
   Err(RuleError::MissingPmt)=>"MISSING_PMT".to_string(),
   Err(RuleError::TxInContextFailed(id,TxRuleError::NotFinalized(i)))=>format!("NOT_FINALIZED|{}|{}",hex(&id),i)
 };
 println!("{name}|{r}|{}",p.window_manager.calls.get());
}
fn main(){CASES}
'''
for a,b in {'CONST':constant,'TX_IMPL':tximpl,'BODY_IMPL':bodyimpl}.items():assert src.count(a)==1;src=src.replace(a,b)
d=json.loads((H/'oracle.json').read_text());old=sys.argv[:];sys.argv=['generate.py','--check'];oracle=__import__('runpy').run_path(str(H/'generate.py'),run_name='header_oracle');sys.argv=old;ident=oracle['ident']
lines=[];expected=[]
for c in d['cases']:
 txs='vec!['+','.join('mk('+json.dumps(ident(t).hex())+f',{t["lockTime"]}u64,&['+','.join(str(i['sequence'])+'u64' for i in t['inputs'])+'])' for t in c['txs'])+']'
 p='None' if c['pmt'] is None else f'Some({c["pmt"]}u64)'
 lines.append('run('+json.dumps(c['name'])+','+json.dumps(c['header_id'])+f',{c["daa"]}u64,'+txs+','+p+');')
 r=c['result'];s=c['name']+'|'+r['status']
 if r['status']=='NOT_FINALIZED':s+='|'+r['id']+'|'+str(r['input'])
 expected.append(s+'|'+str(r['lookups']))
src=src.replace('CASES','\n'.join(lines))
out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True);p=out/'reference.rs';p.write_text(src)
subprocess.run([os.environ['RUSTC'],'--edition=2021','-Awarnings',str(p),'-O','-o',str(out/'reference')],check=True)
actual=subprocess.check_output([str(out/'reference')],text=True).splitlines();assert actual==expected,(actual,expected)
receipt=dict(reference_pins=pins,compiled_exact=['original complete LockTimeType/LockTimeArg and TransactionValidator header-context impl','original check_block_transactions_in_context body loop','original LOCK_TIME_THRESHOLD'],adapter=['typed transaction and header by exact public/synthetic source','standalone PMT lookup stub for caller supplied/missing values, count exact lazy reads','original rust missing PMT error class does not identify tx ordinal; Blood adds body index/id in diagnostic'],outputs=actual)
t=json.dumps(receipt,indent=2,sort_keys=True)+'\n'
if '--check' in sys.argv:assert(H/'rust-receipt.json').read_text()==t
else:(H/'rust-receipt.json').write_text(t)
print('exact original Rust header-context body checks',len(actual))
