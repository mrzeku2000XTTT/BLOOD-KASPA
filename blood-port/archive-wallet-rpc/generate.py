#!/usr/bin/env python3
"""Independent protoc fixtures for explicitly historical local service,
using only earlier proven exact original archive query results."""
from pathlib import Path
import argparse,hashlib,json,shutil,subprocess
H=Path(__file__).resolve().parent;P=H.parent
def bs(x):return '"'+''.join('\\%03o'%v for v in bytes.fromhex(x))+'"'
def s(x):return json.dumps(x)
def lit(x):return 'hex_rpc("'+x.hex()+'")'
def write(p,text,check):
 if check:assert p.read_text()==text,p
 else:p.write_text(text)
def main():
 a=argparse.ArgumentParser();a.add_argument('--check',action='store_true');a.add_argument('--protoc',default=shutil.which('protoc')or shutil.which('vtkprotoc-pv5.13'));o=a.parse_args()
 p=P/'tn10-wallet-index-rpc/archive-fixture-manifest.json';b=p.read_bytes();assert hashlib.sha256(b).hexdigest()=='1ce98a13602a4dfd996199e5f620cc4244e0c7e9b654f07f98f54d8d206d9d64';m=json.loads(b)
 def encode(name,t):return subprocess.check_output([o.protoc,'--experimental_allow_proto3_optional',f'-I{H}',f'--encode=blood.archive.v1.{name}','archive_wallet.proto'],input=t.encode())
 def decode(name,b):return subprocess.check_output([o.protoc,'--experimental_allow_proto3_optional',f'-I{H}',f'--decode=blood.archive.v1.{name}','archive_wallet.proto'],input=b).decode()
 def refs(state,id):
  return f'id:{id} archive_row:{state["row"]} utxo_root:{bs(state["root"])}'
 def header(state,id):
  return refs(state,id)+f' block_id:{bs(state["block"])} header_daa:{state["daa"]} raw_utxo_count:{state["count"]} raw_utxo_total:{state["total"]} historical_only:true'
 def addrs(values):return ' '.join('addresses:'+s(x)for x in values)
 def req_page(p):
  return 'page { '+addrs(p['addresses'])+f' from_daa:{p["from_daa"]} to_daa:{p["to_daa"]} limit:{p["limit"]}'+(' cursor:'+s(p['input_token'])if p['input_token']else'')+' }'
 def entry(e):
  t=f'address:{s(e["address"])} txid:{bs(e["txid"])} index:{e["index"]} raw_sompi:{e["amountSompi"]} daa:{e["blockDaaScore"]} coinbase:{str(e["isCoinbase"]).lower()} script_version:{e["scriptVersion"]} script:{bs(e["scriptPublicKey"])}'
  assert e['covenantId']is None
  return 'entries { '+t+' }'
 def res_page(p):
  t='page { '+' '.join(entry(e)for e in p['entries'])
  if p['next_token']:
   c=p['next_cursor'];t+=' next_token:'+s(p['next_token'])+f' next_cursor {{address:{s(c["address"])} daa:{c["startDaaScore"]} txid:{bs(c["startOutpoint"]["transactionId"])} index:{c["startOutpoint"]["index"]}}}'
  return t+' }'
 all_rows=[]
 for state in m['states']:
  row=state['row'];cases=[]
  def case(name,id,req,reply):
   q=encode('ArchiveRequest',refs(state,id)+' '+req);r=encode('ArchiveReply',header(state,id)+' '+reply)
   txt=decode('ArchiveReply',r);assert 'historical_only: true' in txt and 'current_authority:'not in txt and 'current_balance_available:'not in txt
   cases.append(dict(name=name,id=id,request=q.hex(),response=r.hex()))
  case('summary',0,'summary {}','summary {}')
  ads=[m['absent'],m['watch'],m['watch']]
  case('balances',2**64-1,'balances { '+addrs(ads)+' }','balances { entries { address:'+s(ads[0])+'} '+' '.join(f'entries {{address:{s(x)} raw_sompi:{state["total"]} outputs:{state["count"]}}}'for x in ads[1:])+' }')
  for j,x in enumerate([p for p in m['pages']if p['row']==row],1):case(x['name'],100+j,req_page(x),res_page(x))
  negatives=[]
  def bad(name,id,q,status,typ):
   negatives.append(dict(name=name,request=q.hex(),status=status,type=typ))
  bad('wrong_root',201,encode('ArchiveRequest',refs(state,201).replace(bs(state['root']),bs('00'*32))+' summary {}'),9,'WrongRoot')
  bad('wrong_row',202,encode('ArchiveRequest',refs(state,202).replace(f'archive_row:{row}',f'archive_row:{5000 if row==4996 else 4996}')+' summary {}'),9,'WrongRoot')
  bad('invalid_address',203,encode('ArchiveRequest',refs(state,203)+' balances {addresses:"not-an-address"}'),3,'InvalidQuery')
  bad('zero_limit',204,encode('ArchiveRequest',refs(state,204)+' page {addresses:'+s(m['watch'])+' limit:0}'),3,'InvalidQuery')
  if row==5000:
   old=m['pages'][0]['next_token'];bad('stale_root_cursor',205,encode('ArchiveRequest',refs(state,205)+' page {'+addrs(m['pages'][0]['addresses'])+' from_daa:0 to_daa:18446744073709551615 limit:3 cursor:'+s(old)+'}'),3,'InvalidQuery')
  # Message encoding from the standard protobuf compiler. Strict malformed
  # cases are deliberately mutated raw inputs.
  summary=bytes.fromhex(cases[0]['request'])
  for name,v in [('duplicate_query',summary+b'\x22\x00'),('unknown_field',summary+b'\x38\x01'),('bad_root_len',b'\x10\x01\x1a\x01\x00\x22\x00'),('no_query',summary[:-2]),('nonminimal_key',b'\x88\x00\x01'+summary),('truncated',summary[:-1]),('invalid_utf8',summary[:-2]+b'\x2a\x03\x0a\x01\xff')]:
   bad(name,0,v,3,'Malformed')
  all_rows.append(dict(row=row,root=state['root'],block=state['block'],count=state['count'],raw_total=state['total'],cases=cases,negative=negatives))
 out=dict(source_archive_index_sha256=hashlib.sha256(b).hexdigest(),schema_sha256=hashlib.sha256((H/'archive_wallet.proto').read_bytes()).hexdigest(),historical_only=True,current_authority=False,rows=all_rows)
 write(H/'fixture-manifest.json',json.dumps(out,indent=2)+'\n',o.check)
 lines=['namespace kaspa.archive_address_index','priv fn hex_rpc(s:str)->Vec<u8>{let .Some(v)=unhex(s,s.len()/2) else{return []};move v}',
  'test "vm archive rpc strict bounded custom request schema" {']
 for a in all_rows:
  for c in a['cases']:
   lines += [f' let .Ok(q)=read_query({lit(bytes.fromhex(c["request"]))}) else{{assert false;return}}',f' assert q.row=={a["row"]}&&q.id=={c["id"]}&&q.root==hex_rpc("{a["root"]}")']
  for c in a['negative']:
   if c['type']=='Malformed':lines += [f' assert read_query({lit(bytes.fromhex(c["request"]))}) is .Err(.Malformed)']
 lines+=[' assert read_query(Vec.filled(4097,0u8)) is .Err(.Malformed)','}']
 for a in all_rows:
  row=a['row'];lines += [f'test "native archive rpc exact original root {row} protocol fixtures" {{',f' let .Ok(f)=archive_fixture({row}) else{{assert false;return}}',' let .Ok(st)=kaspa.utxo_availability.from_archive(f.bound) else{assert false;return}',' let .Ok(i)=bind(f.bound,st) else{assert false;return}']
  for c in a['cases']:
   lines += [f' let .Message(v)=dispatch(i,{lit(bytes.fromhex(c["request"]))}) else{{assert false;return}}',f' assert v=={lit(bytes.fromhex(c["response"]))}']
  for c in a['negative']:
   lines += [f' assert dispatch(i,{lit(bytes.fromhex(c["request"]))}) is .{c["type"]}']
  lines+=['}']
 write(H/'rpc_tests.blood','\n'.join(lines)+'\n',o.check)
 print('Independent protoc exact archive request/reply pairs:',[(x['row'],len(x['cases']),len(x['negative']))for x in all_rows])
if __name__=='__main__':main()
