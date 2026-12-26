#!/usr/bin/env python3
"""Independent official protobuf inventories and requests, rooted prior signed source."""
from pathlib import Path
import argparse,hashlib,json,subprocess,shutil,sys
H=Path(__file__).resolve().parent;P=H.parent;R=P.parent
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 a=argparse.ArgumentParser();a.add_argument('--check',action='store_true');o=a.parse_args()
 prior=P/'archive-transaction-relay-loopback/fixture-receipt.json'
 assert sha(prior)=='204adc4f649283d595ddffd65f7d53356ba156cfe340ddaf89fa6e420a18b231'
 j=json.loads(prior.read_text());ids=[x['id']for x in j['transactions']];tx=[bytes.fromhex(x['wire'])for x in j['transactions']]
 unk='ff'*32;proto=shutil.which('protoc')or shutil.which('vtkprotoc-pv5.13');assert proto
 def quoted(h):return '"'+''.join('\\%03o'%b for b in bytes.fromhex(h))+'"'
 def enc(s):return subprocess.run([proto,'--experimental_allow_proto3_optional','-I',str(R/'protocol/p2p/proto'),'--encode=protowire.KaspadMessage','messages.proto'],input=s.encode(),capture_output=True,check=True).stdout
 def batch(field,ids):return enc(field+'{'+''.join('ids{bytes:'+quoted(i)+'}'for i in ids)+'}')
 cases=[]
 for mode,inv,req in [('before',ids[:3],ids[:3]),('after',[ids[2]],[ids[2]]),('nonready',[ids[0],ids[3],ids[2],ids[1],unk],[ids[3],ids[2],unk])]:
  replies=[tx[ids.index(i)]if i in ids else enc('transactionNotFound{id{bytes:'+quoted(i)+'}}')for i in req]
  cases.append(dict(mode=mode,inventory_ids=inv,request_ids=req,inventory=batch('invTransactions',inv).hex(),request=batch('requestTransactions',req).hex(),replies=[b.hex()for b in replies]))
 def lit(bs):return '['+','.join(map(str,bs))+']'
 lines=['namespace kaspa.mempool_validation','priv fn receiver_fixture_case(mode:str)->u64{if mode=="before"{0}else if mode=="after"{1}else{2}}']
 for k in ('inventory','request'):
  lines.append('priv fn receiver_fixture_'+k+'(mode:str)->Vec<u8>{let x:Vec<Vec<u8>>=['+','.join(lit(bytes.fromhex(c[k]))for c in cases)+'];x[receiver_fixture_case(mode)].clone()}')
 lines.append('priv fn receiver_fixture_replies(mode:str)->Vec<Vec<u8>>{let x:Vec<Vec<Vec<u8>>>=['+','.join('['+','.join(lit(bytes.fromhex(w))for w in c['replies'])+']'for c in cases)+'];x[receiver_fixture_case(mode)].clone()}')
 lines.append('priv fn receiver_fixture_ids(mode:str)->Vec<[u8;32]>{let x:Vec<Vec<[u8;32]>>=['+','.join('['+','.join(lit(bytes.fromhex(w))for w in c['request_ids'])+']'for c in cases)+'];x[receiver_fixture_case(mode)].clone()}')
 data=dict(scope='original public archival signed data only; nonready is deliberate isolated counterexample, never advertising outside lab',previous_fixture_sha256=sha(prior),cases=cases)
 for n,s in [('receiver-fixture.json',json.dumps(data,indent=2,sort_keys=True)+'\n'),('receiver_fixture.blood','\n'.join(lines)+'\n')]:
  if o.check:assert (H/n).read_text()==s
  else:(H/n).write_text(s)
 print('independent official protobuf: 3 inventories, 3 receiver-selected requests, 7 ordered replies')
if __name__=='__main__':main()
