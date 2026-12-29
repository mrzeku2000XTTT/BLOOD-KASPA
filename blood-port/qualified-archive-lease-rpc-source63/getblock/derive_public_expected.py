"""Source-only, public pinned historical metadata to tiny expected test data.
No stage materialization, original/VM/native/compiler/network or DB access.
"""
import hashlib,json
def sha(b):return hashlib.sha256(b).hexdigest()
def u(n):
 a=bytearray()
 while n>=128:a.append((n&127)|128);n>>=7
 a.append(n);return bytes(a)
def num(f,n):return u(f*8)+u(n) if n else b''
def msg(f,b):return u(f*8+2)+u(len(b))+b
def req(hash_,id_,full):
 return num(101,id_)+msg(1025,msg(1,hash_.encode())+num(3,int(full)))
def derive(context,receipt):
 if not __debug__:raise ValueError("assertion-enabled Python required")
 assert sha(context)=='f9a979ba652f1972ac7eb6bea7d4c3c2e31a3d79c073c3f14b96fef8165ec1c4'
 assert sha(receipt)=='6bf3dc1ebad95bffa02e57082b055f1bc7c21928a9cc805ae62a57ab5d821d75'
 ctx=json.loads(context);prior=json.loads(receipt)
 rows=ctx['source_rows'][:222];frames={f['row']:f for f in ctx['frames'][:222]}
 assert len(rows)==len(frames)==222
 gen=bytes.fromhex(rows[0]['header_preimage'])[18:50].hex()
 ids={0:gen}|{r:f['id']for r,f in frames.items()}
 assert len(set(ids.values()))==223
 for row,entry in enumerate(rows,1):assert ids[row]==entry['id']
 def chain(row):
  acc=[]
  while row:
   assert frames[row]['window']['selected']<row
   acc.append(row);row=frames[row]['window']['selected']
  return [0]+acc[::-1]
 source={'genesis':gen,'selected_states':[{'active_row':r,'path_rows':chain(r)}for r in [220,222,221]],
         'blocks':{str(r):{'id':ids[r]}for r in [220,221,222]}}
 assert prior['actual_native_processes']==50 and prior['official_exact_responses']==35 and prior['full_original_block_responses']==9 and prior['header_only_responses']==3
 by={x['case']:x for x in prior['checks']}
 out=[]
 for p in source['selected_states'][:3]:
  anchor=p['active_row'];assert anchor in (220,221,222)
  items=[(row,100+row,True,f'row{anchor} full block {row}') for row in (220,221,222)]+[(anchor,410,False,f'row{anchor} header-only block {anchor}')]
  for row,id_,body,name in items:
   h=source['blocks'][str(row)]['id'];raw=req(h,id_,body);c=by[name]
   assert c['official_roundtrip'] and c['files_unchanged'] and sha(raw)==c['request_sha']
   out.append({'anchor':anchor,'slot':len(out)%4,'row':row,'id':id_,'full':body,'hash':h,'selected_height':p['path_rows'].index(row)if row in p['path_rows']else None,'request_sha':c['request_sha'],'response_sha':c['response_sha'],'response_bytes':c['response_bytes']})
 assert len(out)==12
 c=by['unknown historical block'];h='ff'*32;raw=req(h,608,True)
 assert sha(raw)==c['request_sha'] and c['official_roundtrip']
 # Same original qfailure string and id, therefore same original official
 # response bytes for the distinct genesis-index sentinel refusal. Genesis
 # request SHA is derived only; no original protoc/runtime claim for it.
 errors=[{'name':'bounded unknown','hash':h,'request_sha':c['request_sha'],'response_sha':c['response_sha'],'response_bytes':c['response_bytes'],'prior_actual':True},
         {'name':'genesis sentinel','hash':source['genesis'],'request_sha':sha(req(source['genesis'],608,True)),'response_sha':c['response_sha'],'response_bytes':c['response_bytes'],'prior_actual':False}]
 doc={'classification':'source-only prior official native response digest/bytes receipt; no new runtime','prior_receipt_sha256':'6bf3dc1ebad95bffa02e57082b055f1bc7c21928a9cc805ae62a57ab5d821d75','prior_runtime_count':50,'positive_cases':out,'missing_cases':errors,'current_authority':False}
 arr=lambda h:'['+','.join(str(x)+'u8' for x in bytes.fromhex(h))+']'
 lines=['// Exact prior actual official-protobuf receipt identities; new tests UNRUN.','namespace kaspa.archiveindex',
        'priv struct LeaseBlockFixture{row:u64,id:u64,full:bool,hash:Vec<u8>,height:Option<u64>,req:Vec<u8>,reply:Vec<u8>,size:u64}',
        'priv fn lease_block_expected(anchor:u64,slot:u64)->Option<LeaseBlockFixture>{']
 for x in out:
  ht='.None'if x['selected_height'] is None else f'.Some({x["selected_height"]}u64)'
  lines.append(f' if anchor=={x["anchor"]}&&slot=={x["slot"]}{{return .Some(LeaseBlockFixture{{row:{x["row"]},id:{x["id"]},full:{str(x["full"]).lower()},hash:{arr(x["hash"])},height:{ht},req:{arr(x["request_sha"])},reply:{arr(x["response_sha"])},size:{x["response_bytes"]}}})}}')
 lines+=[' .None','}']
 for i,x in enumerate(errors):
  for k in ['hash','request_sha','response_sha']:
   lines.append(f'priv fn lease_block_missing_{i}_{k}()->Vec<u8>{{{arr(x[k])}}}')
  lines.append(f'priv fn lease_block_missing_{i}_size()->u64{{{x["response_bytes"]}}}')
 return {'EXPECTED.json':(json.dumps(doc,indent=2)+'\n').encode(),'native-only/qualified-index/lease_block_expected.blood':('\n'.join(lines)+'\n').encode()}
