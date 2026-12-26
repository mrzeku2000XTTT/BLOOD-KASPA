#!/usr/bin/env python3
"""Exact independent protoc wire from pinned original public Custom450 archive."""
import argparse, hashlib,json,runpy,shutil,subprocess,sys
from pathlib import Path
H=Path(__file__).resolve().parent;P=H.parent;R=P.parent
sys.dont_write_bytecode=True
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def quoted(raw):return '"'+''.join('\\%03o'%b for b in raw)+'"'
def raw(h):return bytes.fromhex(h)
def ids_text(xs):return ' '.join('ids{bytes:'+quoted(raw(x))+'}' for x in xs)
def lit(v):
 if isinstance(v,bytes):return '['+','.join(map(str,v))+']'
 return '['+','.join(lit(x) for x in v)+']'
def main():
 a=argparse.ArgumentParser();a.add_argument('--check',action='store_true');a.add_argument('--protoc',default=shutil.which('protoc') or shutil.which('vtkprotoc-pv5.13'));o=a.parse_args()
 assert o.protoc
 prior=P/'archive-mempool-lifecycle/fixture-receipt.json'
 assert sha(prior)=='d2c5d2ec5e63e9d45e0ceaa75e7e8fb6a5aeb7850ef5e6431273ff92a8e096e1'
 pins=json.loads(prior.read_text())['original_source_records'][:4];assert [p['source_row'] for p in pins]==[4996,4995,5000,1984]
 oracle=runpy.run_path(str(P/'historical-indexed-state-replay/generate_vectors.py'),run_name='relay_prior_oracle')
 cfg,blocks,src=oracle['x']['load']('goref_custom_pruning_depth','b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970')
 proto=R/'protocol/p2p/proto'
 def encode(t):
  return subprocess.run([o.protoc,'--experimental_allow_proto3_optional','-I',str(proto),'--encode=protowire.KaspadMessage','messages.proto'],input=t.encode(),capture_output=True,check=True).stdout
 txs=[]
 for p in pins:
  t=blocks[p['source_row']]['transactions'][p['ordinal']]
  assert oracle['tid'](t).hex()==p['transaction_id'] and oracle['txhash'](t).hex()==p['full_hash']
  assert oracle['full'](t).hex()==p['raw_hex']
  assert t['version']==0 and not t['payload'] and t['gas']==0
  txt='transaction{version:0 '
  for i in t['inputs']:
   pt=i['previousOutpoint'];assert i['computeBudget']==0
   txt+='inputs{previousOutpoint{transactionId{bytes:'+quoted(raw(pt['transactionId']))+'} index:'+str(pt['index'])+'} signatureScript:'+quoted(raw(i['signatureScript']))+' sequence:'+str(i['sequence'])+' compute_commit:'+str(i['sigOpCount'])+'}'
  for q in t['outputs']:
   s=raw(q['scriptPublicKey']);assert q['covenant'] is None
   txt+='outputs{value:'+str(q['value'])+' scriptPublicKey{script:'+quoted(s[2:])+' version:'+str(int.from_bytes(s[:2],'little'))+'}}'
  txt+='lockTime:'+str(t['lockTime'])+' subnetworkId{bytes:'+quoted(raw(t['subnetworkId']))+'} storage_mass:'+str(t['storageMass'])+'}'
  txs.append(encode(txt))
 ids=[p['transaction_id']for p in pins];unk='ff'*32
 request_ids=[ids[0],ids[3],ids[2],ids[1],unk]
 before=ids[:3];after=[ids[2]]
 inv=[encode('invTransactions{'+ids_text(x)+'}')for x in (before,after)]
 req=encode('requestTransactions{'+ids_text(request_ids)+'}')
 bad=encode('requestTransactions{'+ids_text([ids[0],ids[0]])+'}')
 def nf(i):return encode('transactionNotFound{id{bytes:'+quoted(raw(i))+'}}')
 responses=[[(txs[ids.index(i)] if i in sel else nf(i))for i in request_ids]for sel in (before,after)]
 result=dict(scope='original public archived signed transactions, no new signing or live relay',reference_sha256={str(q.relative_to(R)):sha(q)for q in [
  proto/'messages.proto',proto/'p2p.proto',R/'protocol/flows/src/v10/txrelay/flow.rs',R/'protocol/flows/src/flowcontext/transactions.rs',R/'protocol/p2p/src/convert/tx.rs']},
  archive_sha256=src,source_receipt_sha256=sha(prior),transactions=[dict(id=p['transaction_id'],full=p['full_hash'],row=p['source_row'],wire=w.hex())for p,w in zip(pins,txs)],
  request_ids=request_ids,request=req.hex(),duplicate_request=bad.hex(),cases=[dict(row=row,ready_ids=sel,inventory=iv.hex(),response=[w.hex()for w in resp])for row,sel,iv,resp in zip([4996,5000],(before,after),inv,responses)])
 lines=['namespace kaspa.mempool_validation',
 'priv fn relay_fixture_inventory(after:bool)->Vec<u8>{if after{'+lit(inv[1])+'}else{'+lit(inv[0])+'}}',
 'priv fn relay_fixture_request()->Vec<u8>{'+lit(req)+'}',
 'priv fn relay_fixture_bad_request()->Vec<u8>{'+lit(bad)+'}',
 'priv fn relay_fixture_expected(after:bool)->Vec<Vec<u8>>{if after{'+lit(responses[1])+'}else{'+lit(responses[0])+'}}',
 'priv fn relay_fixture_ids()->Vec<[u8;32]>{'+lit([raw(i)for i in request_ids])+'}',
 'priv fn relay_fixture_ready(after:bool)->Vec<[u8;32]>{if after{'+lit([raw(i)for i in after])+'}else{'+lit([raw(i)for i in before])+'}}',
 'priv fn relay_fixture_txs()->Vec<Vec<u8>>{'+lit(txs)+'}',
 'priv fn relay_fixture_fulls()->Vec<[u8;32]>{'+lit([raw(p['full_hash'])for p in pins])+'}']
 for p,s in [('fixture-receipt.json',json.dumps(result,indent=2,sort_keys=True)+'\n'),('relay_fixture.blood','\n'.join(lines)+'\n')]:
  if o.check:assert (H/p).read_text()==s,p
  else:(H/p).write_text(s)
 print('Independent official protoc exact 4 original public transactions, 2 inventories, 2 requests, 10 ordered replies')
if __name__=='__main__':main()
