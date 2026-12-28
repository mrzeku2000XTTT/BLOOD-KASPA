"""Exact expected tiny source from PUBLIC historical receipts only. No DB/runtime."""
import json,hashlib
def sha(b):return hashlib.sha256(b).hexdigest()
def le(n,w):return n.to_bytes(w,'little')
def derive(context,transaction_receipt,rpc_receipt):
 if not __debug__:raise ValueError('assertion-enabled Python required')
 assert sha(context)=='f9a979ba652f1972ac7eb6bea7d4c3c2e31a3d79c073c3f14b96fef8165ec1c4'
 assert sha(transaction_receipt)=='b1c75eaf914e8d3078ea53e3a6b0380086064689cf6168fcf32e21831d90601a'
 assert sha(rpc_receipt)=='6bf3dc1ebad95bffa02e57082b055f1bc7c21928a9cc805ae62a57ab5d821d75'
 ctx=json.loads(context);tx=json.loads(transaction_receipt)['Custom450']['steps']['220']['rows'];prior=json.loads(rpc_receipt)
 rows=ctx['source_rows'][:222];frames={f['row']:f for f in ctx['frames'][:222]};assert len(rows)==len(frames)==222
 gen=bytes.fromhex(rows[0]['header_preimage'])[18:50].hex()
 ids={0:gen}|{r:f['id']for r,f in frames.items()};assert len(set(ids.values()))==223 and bytes(32).hex()not in ids.values()
 for i,s in enumerate(rows,1):assert ids[i]==s['id']
 def chain(row):
  acc=[]
  while row:
   assert frames[row]['window']['selected']<row;acc.append(row);row=frames[row]['window']['selected']
  return [0]+acc[::-1]
 paths=[chain(i)for i in [220,222,221,222]]
 assert [len(x)-1 for x in paths]==[71,72,72,72] and all(x[1]==3 for x in paths)
 assert [x.index(221)if 221 in x else None for x in paths]==[None,None,72,None]
 assert [x.index(222)if 222 in x else None for x in paths]==[None,72,None,72]
 assert prior['actual_native_processes']==50 and prior['official_exact_responses']==35 and prior['read_only_disk_mutations']==0
 # Confirm public prior official archive response receipt used these same
 # blocks. Exact raw expected ID/bytes are derived from context, not copied.
 checks={x['case']:x for x in prior['checks']}
 for anchor in [220,222,221]:
  for row in [220,221,222]:
   c=checks[f'row{anchor} full block {row}'];assert c['official_roundtrip']and c['files_unchanged']
 blocks={}
 for r in (3,220,221,222):
  s=rows[r-1];blocks[str(r)]={'id':ids[r],'header_sha256':sha(bytes.fromhex(s['header_preimage'])),'body_sha256':sha(bytes.fromhex(s['body_wire'])),'archive_row':r}
 rec=tx[0];assert len(tx)==217 and not any(t['id']==bytes(32).hex()and t['index']==0 for t in tx)
 u=bytes.fromhex(rec['script']);raw=le(rec['value'],8)+le(rec['version'],2)+le(len(u),8)+u+le(rec['daa'],8)+bytes([int(rec['coinbase']),0])
 assert rec['value']==44000000000 and rec['index']==0 and rec['daa']==9
 def arr(h):return '['+','.join(f'{b}u8'for b in bytes.fromhex(h))+']'
 lines=['// Exact source-derived historical fixtures. All new Blood tests UNRUN.','namespace kaspa.archiveindex',f'priv fn indexed_expected_genesis()->Vec<u8>{{{arr(gen)}}}']
 for n,b in blocks.items():
  for k in ('id','header_sha256','body_sha256'):lines.append(f'priv fn indexed_expected_{k}_{n}()->Vec<u8>{{{arr(b[k])}}}')
 lines += [f'priv fn indexed_expected_outpoint_id()->Vec<u8>{{{arr(rec["id"])}}}',f'priv fn indexed_expected_outpoint_index()->u32{{{rec["index"]}u32}}',f'priv fn indexed_expected_value_sha()->Vec<u8>{{{arr(sha(raw))}}}']
 result=('\n'.join(lines)+'\n').encode()
 assert sha(result)=='237ccab4f6691b3ad613c3939a7f568464685da07c57ad0f4b4b206d5d131f84'
 return {'native-only/qualified-index/lease_indexed_expected.blood':result}
