from pathlib import Path
import argparse,ast,hashlib,importlib.util,json,re,subprocess,sys,tempfile
D=Path(__file__).resolve().parent;P=D.parent/'next-tn10-tx-relay-progression';S=D.parent/'next-tn10-tx-relay-peer-selection'
sha=lambda b:hashlib.sha256(b).hexdigest()
G='2607c4629fe3eddad4e957247c6955358fc96e04'
def load(d,h,keys):
 doc=(d/'VECTORS.json').read_bytes();assert sha(doc)==h
 meta=json.loads(doc);v={}
 for line in (d/'vectors.blood').read_text().splitlines():
  m=re.fullmatch(r'priv fn v_(\w+)\(\)->Vec<u8>\s*\{\s*(\[.*\])\s*\}',line)
  if m and m[1] in keys:
   raw=bytes(ast.literal_eval(m[2]));assert sha(raw)==meta['vectors'][m[1]]['sha256'];v[m[1]]=raw
 assert set(v)==set(keys)
 return v,meta
def main(a):
 v,m=load(P,'4ed976cea234270c146c344f0e2eab72382b313028e16a731fa4332b6184dce3',
 ['cap_pin','cap_locator','cap_done','cap_block','cap_body','a','b','c','m','full_a','full_b','full_c','canonical_a','canonical_b','canonical_c','tx_a','tx_b','tx_c','nf_a','nf_b','nf_c','nf_m','req_duplicate','req_empty','req_route','inv_main','inv_empty'])
 prev,p=load(S,'04d41b5d5e6d0924f80666b63ae628a96e96720c5edd34486bb8db801ff10e2a',['inv_a','inv_b','req_a','req_b'])
 v.update(prev)
 large,lm=load(D.parent/'next-tn10-orphan-tx-dependency-review','579be2b30853c4f6011d50ac448b2085e9325655c68c03fc52736ec6b0f5a477',['x','full_x','canonical_x','inv_x','req_x','tx_x'])
 v.update(large)
 # Earlier compiled actual async serving loop + get_transaction query
 # includes duplicate ID and ready/orphan overlap; re-execute unchanged.
 subprocess.run([sys.executable,str(S/'vectors.py'),'--upstream',str(a.reference),'--rustc',str(a.rustc),'--verify'],check=True)
 pins={**p['source_sha256'],**m['source_sha256']}
 src={k:subprocess.check_output(['git','-C',str(a.reference),'show',G+':'+k])for k in pins}
 assert {k:sha(x)for k,x in src.items()}==pins
 flow=src['protocol/flows/src/v10/txrelay/flow.rs'].decode()
 orig=flow[flow.index('impl RequestTransactionsFlow {'):]
 cap=re.search(r'if msg.ids.len\(\) > MAX_INV_PER_TX_INV_MSG \{\s*return Err\(ProtocolError::Other\("Number of tx ids in request transactions message is over the limit"\)\);\s*\}',orig).group(0)
 const=re.search(r'pub\(crate\) const MAX_INV_PER_TX_INV_MSG: usize = 131_072;',src['protocol/flows/src/flowcontext/transactions.rs'].decode()).group(0)
 assert orig.index(cap)<orig.index('let tx_ids: Vec<_> = msg.try_into()?')<orig.index('for transaction_id in tx_ids')
 # exact guard with lightweight typed msg IDs and protocol error stub.
 rs=const+'''
#[derive(Debug)]enum ProtocolError{Other(&'static str)}
struct Msg{ids:Vec<u64>}
fn check(msg:Msg)->Result<(),ProtocolError>{'''+cap+''' Ok(())}
fn main(){for n in [0,1,1024,1025,131071,131072,131073]{
 println!("{}:{}",n,check(Msg{ids:vec![0;n]}).is_ok())
}}
'''
 q=D.parent/'next-tn10-postbody-regression/body_oracle.py';assert sha(q.read_bytes())=='79bbfee32c0a1f3eb5c58a87dc0b96bb734b5d513cb1359e6ca7254cbe43cc71'
 sp=importlib.util.spec_from_file_location('body_oracle',q);b=importlib.util.module_from_spec(sp);sp.loader.exec_module(b);h=b.h
 with tempfile.TemporaryDirectory(prefix='tx-serving-ref-')as tmp:
  t=Path(tmp);(t/'oracle.rs').write_text(rs)
  subprocess.run([str(a.rustc),'--edition=2021','-Awarnings',str(t/'oracle.rs'),'-o',str(t/'oracle')],check=True)
  capres=subprocess.check_output([str(t/'oracle')],text=True).splitlines();assert capres==['0:true','1:true','1024:true','1025:true','131071:true','131072:true','131073:false']
  for k,x in src.items():
   if k.endswith('.proto'):(t/Path(k).name).write_bytes(x)
  def enc(kind,body,proto='messages.proto'):
   return subprocess.check_output([str(a.protoc),'-I'+str(t),'--encode=protowire.'+kind,proto],input=body.encode())
  def env(n,body='',req=0,resp=0):return enc('KaspadMessage',f'{n} {{ {body} }}'+(f' request_id:{req}'if req else '')+(f' response_id:{resp}'if resp else ''))
  for name in ['a','b','c','x']:
   raw=v['canonical_'+name];tx=b.parse_tx(raw)
   assert b.txid(tx)==v[name]and b.b2(raw,b'TransactionHash')==v['full_'+name]
   assert env('transaction',b.txtext(tx))==v['tx_'+name]
  for k in ['a','b','c','m']:
   assert env('transactionNotFound',h.htext('id',v[k]))==v['nf_'+k]
  def request(names,req=0):return env('requestTransactions',' '.join(h.htext('ids',v[k])for k in names),req=req)
  assert request(['a','b','c','m','a'])==v['req_duplicate']
  assert request([])==v['req_empty']
  v['req_ab']=request(['a','b'])
  v['req_ba']=request(['b','a'])
  v['req_c']=request(['c'])
  v['inv_c']=env('invTransactions',h.htext('ids',v['c']))
  v['req_ma']=request(['m','a'])
  v['req_repeat_a3']=request(['a','a','a'])
  v['req_repeat_x300']=request(['x']*300)
  v['req_malformed']=bytes([98,3,10,1,0])
  v['req_noncanonical']=bytes([98,0,0xb0,0x06,0]) # route scalar explicit default is noncanonical
  # Independent protoc generated official maximum and cap+1 as bounded
  # proof hashes only; native test reconstructs repeated identical ID.
  cap_vectors={}
  for n in [1024,1025,131072,131073]:
   raw=request(['a']*n)
   cap_vectors[str(n)]={'bytes':len(raw),'sha256':sha(raw),'prefix':raw[:8].hex(),'suffix':raw[-32:].hex()}
 result={'scope':'Actual archived signed v0 a/b and structural v1 coinbase c, direct canonical proto3 serving response construction, reported pool status only. No actual peer or current state. Prior exact async Rust loop/query rerun plus exact cap guard.','upstream':G,'source_sha256':pins,'prior_vectors_sha256':'4ed976cea234270c146c344f0e2eab72382b313028e16a731fa4332b6184dce3','large_archived_orphan_vectors_sha256':'579be2b30853c4f6011d50ac448b2085e9325655c68c03fc52736ec6b0f5a477','prior_selection_vectors_sha256':'04d41b5d5e6d0924f80666b63ae628a96e96720c5edd34486bb8db801ff10e2a','rust_oracle_sha256':sha(rs.encode()),'rustc':subprocess.check_output([str(a.rustc),'--version'],text=True).strip(),'rust_cap_results':capres,'rust_serving_results':p['reference_events'],'protoc_cap_vectors':cap_vectors,'archive_body_sha256':m['archive_body_sha256'],'transactions':{**m['transactions'],'x':lm['transactions']['x']},'vectors':{k:{'bytes':len(x),'sha256':sha(x)}for k,x in v.items()}}
 # Add exact full-size request hashes to fixture for actual native count parity.
 text='namespace kaspa.txserving\n'+''.join(f'priv fn v_{k}()->Vec<u8>{{{list(x)}}}\n'for k,x in v.items())+''.join(f'priv fn v_req_sha_{k}()->Vec<u8>{{{list(bytes.fromhex(x["sha256"]))}}}\n'for k,x in cap_vectors.items())
 for n,s in [('vectors.blood',text),('VECTORS.json',json.dumps(result,indent=2)+'\n')]:
  if a.write:(D/n).write_text(s)
  else:assert (D/n).read_text()==s,n
 print('Verified',len(v),'exact original protoc vectors, 4 official cap payload sizes/hashes, 7 actual Rust cap checks and 7 prior actual serving/query events.')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('reference',type=Path);p.add_argument('--rustc',required=True,type=Path);p.add_argument('--protoc',required=True,type=Path);p.add_argument('--write',action='store_true');main(p.parse_args())
