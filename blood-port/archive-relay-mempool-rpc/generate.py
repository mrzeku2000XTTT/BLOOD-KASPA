#!/usr/bin/env python3
"""Independent pinned official proto and explicit archival wrapper fixtures."""
from pathlib import Path
import argparse,gzip,hashlib,json,runpy,shutil,subprocess,sys
H=Path(__file__).resolve().parent;P=H.parent;R=P.parent
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
ROOTS=['fcfeb969ba93937e274927a1a82a2b2e6b745c16e1f34bd2b9cee8e4c8803f48','d7df22329382de0efe38fe859c6837d8d1bcf34cfabad4fce9ebffc18bd77d36']
GENS=['920c6a1b4f3b19b2b911c5b8d11e7fa520abf7a6d492ddd895445f7f9bb9232f','620eb80dc4c7d25b94df01087f25d95c64edbca6263205b09d5536ce9a4d4347']
def octal(h):return '"'+''.join('\\%03o'%v for v in bytes.fromhex(h))+'"'
def lit(b):return '['+','.join(map(str,b))+']'
def main():
 a=argparse.ArgumentParser();a.add_argument('--check',action='store_true');o=a.parse_args()
 sys.dont_write_bytecode=True
 prior=P/'archive-transaction-relay-loopback/fixture-receipt.json'
 assert sha(prior)=='204adc4f649283d595ddffd65f7d53356ba156cfe340ddaf89fa6e420a18b231'
 receipt=P/'archive-transaction-relay-receiver/native-receipt.json'
 assert sha(receipt)=='be39022297220922d58eb7d8747d40a2e514d56e5b2d8d03fa4d18f73b8cc35c'
 oracle=runpy.run_path(str(P/'tn10-mempool-readonly-rpc/generate_archive.py'),run_name='mempool_old_oracle');text=oracle['encode_tx_text']
 pins=runpy.run_path(str(P/'tn10-mempool-readonly-rpc/generate_rpc.py'),run_name='mempool_old_pins')['PINS']
 for f,h in pins.items():assert sha(R/f)==h,f
 p=R/'testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz';assert sha(p)=='b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970'
 with gzip.open(p,'rt')as f:cfg=json.loads(next(f));blocks=[json.loads(l)for l in f]
 assert cfg['skip_proof_of_work']
 txs=json.loads(prior.read_text())['transactions'];ids=[x['id']for x in txs]
 entries={q['id']:'fee:1 transaction{'+text(blocks[q['row']]['transactions'][1])+'}'for q in txs[:3]}
 proto=shutil.which('protoc')or shutil.which('vtkprotoc-pv5.13');assert proto
 schema=R/'rpc/grpc/core/proto'
 def enc(kind,t,wrapped=False):
  file='archive_mempool.proto'if wrapped else'messages.proto'
  return subprocess.run([proto,'--experimental_allow_proto3_optional','-I',str(H),'-I',str(schema),'--encode='+kind,file],input=t.encode(),capture_output=True,check=True).stdout
 def official(id,m,tx=None,orphan=False,filter=False):
  s='id:'+str(id)+' getMempool'+m+'Request{'
  if tx is not None:s+='txId:"'+tx+'" '
  if orphan:s+='includeOrphanPool:true '
  if filter:s+='filterTransactionPool:true '
  return s+'}'
 def response(id,m,values=(),error=None):
  p='id:'+str(id)+' getMempool'+m+'Response{'
  if error:p+='error{message:"'+error+'"}'
  else:
   for v in values:p+=('entry{'if m=='Entry'else'entries{')+entries[v]+'}'
  return p+'}'
 def wrap_request(text,row,root,gen):return f'archive_row:{row} utxo_root:{octal(root)} durable_generation:{octal(gen)} rpc{{{text}}}'
 def wrap_reply(text,row,root,gen,n):return f'archive_row:{row} utxo_root:{octal(root)} durable_generation:{octal(gen)} historical_only:true rpc{{{text}}} ready_count:{n} tracked_count:{n} verbose_omitted:true'
 cases=[]
 for mode in ('before','after','nonready'):
  ix=0 if mode=='before'else 1;row=[4996,5000][ix];root=ROOTS[ix];gen=GENS[ix];ready=sorted(ids[:3]if ix==0 else[ids[2]])
  q=[]
  def add(name,m,n,tx=None,orphan=False,filter=False,values=(),error=None,current=False,wrongroot=False,wronggen=False):
   req=official(n,m,tx,orphan,filter);resp=response(n,m,values,error)
   if current:
    rq=enc('protowire.KaspadRequest',req);rs=enc('protowire.KaspadResponse',resp);status=0;path='/protowire.RPC/MessageStream'
   else:
    rq=enc('blood.archive.v1.ArchiveMempoolRequest',wrap_request(req,row,'00'*32 if wrongroot else root,'00'*32 if wronggen else gen),True)
    status=9 if wrongroot or wronggen else 0
    rs=b'' if status else enc('blood.archive.v1.ArchiveMempoolResponse',wrap_reply(resp,row,root,gen,len(ready)),True)
    path='/blood.archive.v1.MempoolArchive/Query'
   q.append(dict(name=name,path=path,status=status,request=rq.hex(),response=rs.hex()))
  add('list','Entries',101,values=ready)
  add('all','Entries',0,orphan=True,values=ready)
  add('orphans_only','Entries',2**64-1,orphan=True,filter=True)
  add('entry_B_upper','Entry',104,tx=ids[2].upper(),values=[ids[2]])
  add('entry_A','Entry',105,tx=ids[0],values=[ids[0]]if ix==0 else[],error=None if ix==0 else 'Transaction '+ids[0]+' not found')
  add('missing_orphan','Entry',106,tx=ids[3],error='Transaction '+ids[3]+' not found')
  add('invalid_filter','Entries',107,filter=True,error='transaction query must either not filter transactions or include orphans')
  add('invalid_ID','Entry',108,tx='g9'*32,error='Invalid mempool transaction ID')
  add('wrong_root','Entries',109,wrongroot=True)
  add('wrong_generation','Entries',110,wronggen=True)
  add('current_list','Entries',201,error='Current mempool unavailable: no active authenticated current mempool',current=True)
  add('current_entry','Entry',202,tx=ids[2],error='Current mempool unavailable: no active authenticated current mempool',current=True)
  # Official malformed control = duplicate singular ID tag on a canonical
  # encoded current request; no misleading application response body.
  raw=bytes.fromhex(q[-1]['request'])+bytes([168,6,1]);q.append(dict(name='malformed_duplicate_id',path='/protowire.RPC/MessageStream',status=3,request=raw.hex(),response=''))
  cases.append(dict(mode=mode,row=row,root=root,generation=gen,ready=ready,queries=q))
 obj=dict(scope='official-format structural mempool responses INSIDE mandatory root-pinned archival wrapper; current endpoint errors only',reference_sha256=pins,archive_sha256=sha(p),recipient_receipt_sha256=sha(receipt),cases=cases)
 a=['namespace kaspa.archive_mempool_rpc','test "vm exact current official mempool refusal and archival wrapper parse" {']
 for q in cases[0]['queries']:
  r=bytes.fromhex(q['request'])
  if q['name'].startswith('current_'):
   a.append(' assert unavailable_current_rpc('+lit(r)+')==.Ok('+lit(bytes.fromhex(q['response']))+')')
  elif q['name']=='malformed_duplicate_id':a.append(' assert unavailable_current_rpc('+lit(r)+') is .Err(.Malformed)')
  elif q['name']=='list':
   a+=[' let .Ok(w)=archive_request('+lit(r)+') else{assert false;return}',' assert w.row==4996&&w.root=='+lit(bytes.fromhex(ROOTS[0]))+'&&w.generation=='+lit(bytes.fromhex(GENS[0]))]
 a.append('}')
 for n,s in [('rpc-fixtures.json',json.dumps(obj,indent=2,sort_keys=True)+'\n'),('rpc_tests.blood','\n'.join(a)+'\n')]:
  if o.check:assert (H/n).read_text()==s,n
  else:(H/n).write_text(s)
 print('official independent protobuf: 3 root cases, 39 queries (30 exact messages, 9 gRPC refusals)')
if __name__=='__main__':main()
