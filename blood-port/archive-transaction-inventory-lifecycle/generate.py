#!/usr/bin/env python3
"""Independent original signed archived transaction ID roster/protobuf oracle."""
import argparse,hashlib,json,runpy,shutil,subprocess,sys
from pathlib import Path
D=Path(__file__).resolve().parent;P=D.parent;U=P.parent;R=P/'archive-transaction-relay-loopback';sys.dont_write_bytecode=True
sha=lambda b:hashlib.sha256(b).hexdigest()
def lit(b):return '['+','.join(map(str,b))+']'
def Vec(v):return '['+','.join(lit(bytes.fromhex(x))for x in v)+']'
def oracle():
 prior=(R/'fixture-receipt.json').read_bytes();assert sha(prior)=='204adc4f649283d595ddffd65f7d53356ba156cfe340ddaf89fa6e420a18b231'
 tx=json.loads(prior)['transactions'];primary=tx[:3];exclude={q['id']for q in tx}
 x=runpy.run_path(str(P/'historical-indexed-state-replay/generate_vectors.py'),run_name='inventory_original_ids')
 _,blocks,src=x['x']['load']('goref_custom_pruning_depth','b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970')
 extra=[];seen=set(exclude)
 for row,b in enumerate(blocks):
  for ordinal,t in enumerate(b['transactions']):
   if not t['inputs'] or t['version']!=0 or t['subnetworkId']!='00'*20 or t['gas']!=0 or t['payload'] or not all(i['signatureScript'] for i in t['inputs']):continue
   tid=x['tid'](t).hex()
   if tid in seen:continue
   seen.add(tid);extra.append(dict(row=row,ordinal=ordinal,id=tid,full=x['txhash'](t).hex(),raw_sha256=sha(x['full'](t))))
   if len(extra)==31:break
  if len(extra)==31:break
 assert len(extra)==31
 pids=[a['id']for a in primary];known=[a['id']for a in extra];allids=pids+known;first=allids[:32];second=allids[32:];repeat=pids+[known[0]]
 pro=shutil.which('protoc')or shutil.which('vtkprotoc-pv5.13');assert pro;schema=U/'protocol/p2p/proto'
 def encode(f,ids):
  def quote(i):return '"'+''.join('\\%03o'%b for b in bytes.fromhex(i))+'"'
  t=f+'{'+''.join('ids{bytes:'+quote(i)+'}'for i in ids)+'}'
  return subprocess.check_output([pro,'--experimental_allow_proto3_optional','-I',str(schema),'--encode=protowire.KaspadMessage','messages.proto'],input=t.encode())
 frames=[encode('invTransactions',v)for v in (first,second,repeat)];req=encode('requestTransactions',pids)
 out=dict(scope='Exact public historical signed transaction IDs and independent official inventory wire, no acceptance or broadcast',archive_sha256=src,prior_fixture_sha256=sha(prior),primary=[{k:t[k]for k in ('id','full','row')}for t in primary],extra=extra,known_ready=known[:10],known_orphan=known[10:20],known_accepted=known[20:],initial_inventory_ids=allids,first_frame_ids=first,second_frame_ids=second,repeat_frame_ids=repeat,inventory_sha256=[sha(b)for b in frames],inventory_bytes=[len(b)for b in frames],request_ids=pids,request_sha256=sha(req),response_sha256=[sha(bytes.fromhex(t['wire']))for t in primary],lab_batch_limit=32,lab_pending_limit=64,upstream_interval_ms=500)
 s='namespace kaspa.mempool_validation\npriv fn inventory_extra_ids()->Vec<[u8;32]>{'+Vec(known)+'}\n'
 s+='priv fn inventory_wires()->Vec<Vec<u8>>{['+','.join(lit(b)for b in frames)+']}\n'
 s+='priv fn inventory_request_wire()->Vec<u8>{'+lit(req)+'}\n'
 return out,s
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--check',action='store_true');a.add_argument('--emit',type=Path);o=a.parse_args();x,s=oracle();text=json.dumps(x,indent=2)+'\n';f=D/'FIXTURES.json'
 if o.check:assert f.read_text()==text
 else:f.write_text(text)
 if o.emit:o.emit.write_text(s)
 print('Exact original signed archive 34 unique IDs; official inv32+2 and repeat4, known category roster31',flush=True)
