#!/usr/bin/env python3
"""Ten exact pinned body rosters; source-pinned compiled Rust lookup-prefix evidence."""
import argparse,hashlib,json,os,re,shutil,subprocess,tempfile
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--upstream',type=Path,required=True);p.add_argument('--native',action='store_true');a=p.parse_args()
here=Path(__file__).resolve().parent;bp=here.parent
def checked(p,d):
 b=p.read_bytes();assert hashlib.sha256(b).hexdigest()==d,p;return b
src=json.loads(checked(bp/'cli-replay/public-tn10-same-block/source.json','cf9c03a44a9e29a57fb7cf2bbedcca0abac54f91c4c97736abc2aeea1d80cc7f'))
vec=json.loads(checked(bp/'cli-replay/public-tn10-same-block/vectors.json','4aeef040618301b3c9c16afab79e003a67cd3f7403d900cb94beed3f09bf2f49'))
source=(a.upstream/'consensus/src/pipeline/virtual_processor/utxo_validation.rs').read_bytes()
# SHA pinned upstream by exact release source.
assert hashlib.sha256(source).hexdigest()=="dc018541a13ddf7f06eaae96d6f427eff57d3ab63302cfab3fc5bbbcd8bcd2a0"
raw=source.decode()
start=raw.index('let mut entries = Vec::with_capacity(transaction.inputs.len());',raw.index('fn validate_transaction_in_utxo_context'))
end=raw.index('let populated_tx =',start)
snippet=raw[start:end]
# Preserve the actual reference missing-output lookup loop, using a known empty
# test-only UTXO view and logging each attempted full key. NOT actual current absence.
rust="""
use std::{io::{self,BufRead},cell::RefCell};
struct Input{previous_outpoint:String}
struct Transaction{inputs:Vec<Input>}
struct UtxoView{seen:RefCell<Vec<String>>}
impl UtxoView{fn get(&self,k:&String)->Option<()>{self.seen.borrow_mut().push(k.clone());None}}
enum TxRuleError{MissingTxOutpoints}
fn review(transaction:&Transaction,utxo_view:&UtxoView)->Result<(),TxRuleError>{
LOOKUP
 Ok(())
}
fn main(){for x in io::stdin().lock().lines(){let s=x.unwrap();let tx=Transaction{inputs:s.split_whitespace().map(|s|Input{previous_outpoint:s.to_string()}).collect()};let view=UtxoView{seen:RefCell::new(vec![])};let r=review(&tx,&view);let seen=view.seen.borrow();println!("{} {}",r.is_ok(),seen.join(" "));}}
""".replace('LOOKUP',snippet)
def arr(v):
 if isinstance(v,str):v=bytes.fromhex(v)
 return '['+','.join(map(str,v))+']'
inputs=[];expected=[];lines=['namespace kaspa.tn10_tx_roster'];total=0;ordinary=0
for i,(b,r) in enumerate(zip(src['blocks'],vec)):
 assert b['verboseData']['hash']==r['hash']
 assert hashlib.blake2b(bytes.fromhex(r['header_hex']),digest_size=32,key=b'BlockHash').hexdigest()==r['hash']
 txs=b['transactions'];assert len(txs)==r['transaction_count'];rows=[];keys=set()
 for j,t in enumerate(txs):
  assert hashlib.blake2b(bytes.fromhex(r['tx_preimages'][j]),digest_size=32,key=b'TransactionHash').hexdigest()==t['verboseData']['hash']
  assert int(t['lockTime'])==0
  outpoints=[]
  for k,z in enumerate(t['inputs']):
   x=z['previousOutpoint'];tid=x['transactionId'];n=int(x.get('index') or 0)
   key=f'{tid}:{n}';keys.add(key);outpoints.append(key)
   rows.append((j,k,t['verboseData']['transactionId'],t['verboseData']['hash'],tid,n))
  if j>0:
   ordinary+=1;inputs.append(' '.join(outpoints));assert outpoints
   expected.append('false '+outpoints[0])
 total+=len(rows)
 lines.append(f'fn pre{i}()->Vec<u8>{{{arr(r["header_hex"])}}}')
 lines.append(f'fn id{i}()->Vec<u8>{{{arr(r["hash"])}}}')
 lines.append(f'fn body{i}()->Vec<Vec<u8>>{{['+','.join(arr(x) for x in r['tx_preimages'])+']}')
 lines.append(f'test "pinned TN10 body roster {i}" {{')
 lines.append(f'let .Ok(o)=review(pre{i}(),id{i}(),body{i}()) else {{assert false;return}}')
 lines.append(f'assert o.block_id==id{i}() && o.declared_root=={arr(b["header"]["utxoCommitment"])} && o.zero_lock_transactions=={len(txs)} && o.needs_header_clock.len()==0')
 lines.append(f'assert o.needs.len()=={len(rows)} && o.unique_inputs=={len(keys)}')
 for n,(j,k,tid,full,prev,idx) in enumerate(rows):
  lines.append(f'let x{n}=o.needs[{n}];assert x{n}.ordinal=={j}&&x{n}.input=={k}&&x{n}.txid=={arr(tid)}&&x{n}.full_hash=={arr(full)}&&x{n}.previous_id=={arr(prev)}&&x{n}.previous_index=={idx}')
 lines.append('}')
lines+=['test "wrong body identity, malformed header, missing body refuse roster" {',
'assert review(pre0(),id1(),body0()) is .Err(.Identity)',
'assert review(pre0(),id0(),body1()) is .Err(.Body)',
'assert review([1],id0(),body0()) is .Err(.Header)',
'assert review(pre0(),id0(),[]) is .Err(.Body)','}']
with tempfile.TemporaryDirectory(prefix='tn10-txroster-') as t:
 w=Path(t);(w/'oracle.rs').write_text(rust)
 c=os.environ.get('RUSTC','rustc');print(subprocess.check_output([c,'--version'],text=True).strip(),flush=True)
 subprocess.run([c,'--edition','2024',str(w/'oracle.rs'),'-o',str(w/'oracle')],check=True)
 out=subprocess.run([str(w/'oracle')],input='\n'.join(inputs)+'\n',capture_output=True,text=True,check=True).stdout.splitlines()
 assert out==expected
 mods={'header':('core-workspace/header','header hash parse'),'body':('core-workspace/body','parse'),'codec':('core-workspace/txcodec','tx blake2 blake3'),'merkle':('core-workspace/merkle','branch tree'),'txval':('transaction-validation','validation'),'bodyval':('block-body-validation','body_isolation'),'roster':(here.name,'roster')}
 for alias,(base,files) in mods.items():
  d=w/alias;d.mkdir();source=bp/base
  shutil.copyfile(source/'package.blood',d/'package.blood')
  for f in files.split():shutil.copyfile(source/(f+'.blood'),d/(f+'.blood'))
 (w/'roster/fixtures.blood').write_text('\n'.join(lines)+'\n')
 (w/'workspace.blood').write_text('Workspace {members:'+json.dumps(list(mods))+',toolchain:"0.0.22"}\n')
 print(f'10 pinned TN10 bodies, {ordinary} ordinary tx, {total} exact input references; {ordinary} compiled Rust first-miss outcomes on explicit empty fixture; four rejection guards',flush=True)
 env={**os.environ,'BLOOD_OFFLINE':'1','BLOOD_TOOLCHAIN_AUTO':'0','BLOOD_NO_VERDICT_CACHE':'1'}
 for cmd in [['blood','check'],['blood','test','--engine','vm'],*([['blood','test','--engine','native','--dev']] if a.native else []),['blood','lint']]:
  subprocess.run(cmd,cwd=w,env=env,check=True)
