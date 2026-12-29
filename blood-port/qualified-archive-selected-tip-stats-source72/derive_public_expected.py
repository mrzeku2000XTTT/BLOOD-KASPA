"""Independent fixture-derived official protobuf bytes, not original runtime."""
import json,hashlib,re
def sha(b):return hashlib.sha256(b).hexdigest()
def git(b):return hashlib.sha1(b'blob '+str(len(b)).encode()+bytes([0])+b).hexdigest()
def require(ok,msg):
 if not ok:raise ValueError(msg)
def pin(b,d,g=None):
 require(sha(b)==d and (g is None or git(b)==g),'wrong exact public source pin')
def derive(context,prior,messages,proto,old_serializer):
 pin(context,'f9a979ba652f1972ac7eb6bea7d4c3c2e31a3d79c073c3f14b96fef8165ec1c4','b14843468c1e985ce5066b7682f455490814dba1')
 pin(prior,'27a7c61a97877f7970dd808e8164bcca378e98c712729c45cfa1755baab24f59','d7549912eb520440717e54ba3f4ffee902d56ad6')
 pin(messages,'d94b75a4b67e7d087353869b94b79a48b503716a54be3edfc6707d344651a31e','44b92fc245c0986a0414db621054142a84d65a7a')
 pin(proto,'0527905aee91dd1f65615e2ab1147794d8f1a73f38f0989fafe23618a75dec06','2e7ded2df913cb54cd34827f466bdff6a937439b')
 pin(old_serializer,'2ef39cbd8045a5c9a02040693bc77a7e4f7ebe36db9690d058d016b94d9d9151')
 msg=messages.decode();p=proto.decode();s=old_serializer.decode()
 def field(text,name):
  m=re.search(r'\b'+name+r'\s*=\s*(\d+);',text)
  require(m is not None,'original proto field missing '+name);return int(m.group(1))
 req={};resp={}
 for name in ['GetSink','GetSinkBlueScore','GetBlockCount','GetBlockDagInfo']:
  req[name]=field(msg,name[0].lower()+name[1:]+'Request' if name!='GetSink' else 'GetSinkRequest')
  resp[name]=field(msg,name[0].lower()+name[1:]+'Response' if name!='GetSink' else 'GetSinkResponse')
 require(req=={'GetSink':1012,'GetSinkBlueScore':1054,'GetBlockCount':1033,'GetBlockDagInfo':1035} and all(resp[n]==q+1 for n,q in req.items()),'wrong method mapping')
 def body(name):
  m=re.search(r'\bmessage\s+'+name+r'\s*\{([^}]+)\}',p)
  require(m is not None,'missing message');return m.group(1)
 require(field(body('GetSinkResponseMessage'),'sink')==1 and field(body('GetSinkBlueScoreResponseMessage'),'blueScore')==1,'wrong scalar coordinate')
 require(field(body('GetBlockCountResponseMessage'),'error')==1000 and field(body('GetBlockDagInfoResponseMessage'),'error')==1000 and field(body('RPCError'),'message')==1,'wrong error coordinate')
 require('uint64 id = 101;' in msg,'wrong original id coordinate')
 errors={}
 for k in ['COUNT_REFUSAL','DAG_REFUSAL']:
  m=re.search(r'const '+k+r':str="([^"]+)"(?:;|$|\n)',s)
  require(m is not None,'missing reused typed refusal');errors[k]=m.group(1)
 def vi(x):
  require(0<=x<=2**64-1,'varint range')
  b=bytearray()
  while x>=128:b.append((x&127)|128);x>>=7
  b.append(x);return bytes(b)
 def intf(n,v):return vi(n*8)+vi(v)if v else b''
 def lf(n,v):return vi(n*8+2)+vi(len(v))+v
 def arr(b):return '['+','.join(str(n)+'u8'for n in b)+']'
 d=json.loads(context);old=json.loads(prior)
 require(old['actual_native_processes']==34 and old['query_disk_mutations']==0 and len(old['read_identities'])==3,'old native read scope')
 rows=d['source_rows'];frames=d['frames']
 reference=[];expected=[]
 lines=['// Independent exact public fixture and original schema bytes. New runtime UNRUN.','namespace kaspa.archiveindex',
        'priv struct TipStatsFixture{priv method:u64,priv height:u64,priv request:Vec<u8>,priv response:Vec<u8>}','priv fn tip_stats_expected(row:u64,slot:u64)->Option<TipStatsFixture>{']
 for row,height,score_expected,old_id in zip([220,222,221],[71,72,72],[216,221,221],old['read_identities']):
  source=rows[row-1];frame=frames[row-1]
  raw=bytes.fromhex(source['header_preimage'])
  require(hashlib.blake2b(raw,digest_size=32,key=b'BlockHash').hexdigest()==source['id']==frame['id']==old_id['blockId'],'canonical header identity mismatch')
  # Independent exact canonical preimage layout walk. Do not call Blood.
  pos=2
  def take(n):
   nonlocal pos
   require(n>=0 and pos+n<=len(raw),'truncated header preimage')
   out=raw[pos:pos+n];pos+=n;return out
  def u(n):return int.from_bytes(take(n),'little')
  levels=u(8)
  require(0<levels<=255,'bad levels')
  for _ in range(levels):
   n=u(8);require(n<=(len(raw)-pos)//32,'bad parents');take(n*32)
  take(96);u(8);u(4);u(8);daa=u(8);score=u(8);n=u(8);require(n<=24,'bad work width');work=take(n);take(32)
  require(pos==len(raw)and work.rjust(24,b'\0').hex()==frame['blue_work'],'wrong final header fields')
  require(score==frame['blue_score']==score_expected and daa==frame['window']['daa_score'],'blue/DAA mismatch')
  require(row==old_id['row'] and old_id['archivalOnly'] and not old_id['currentAdmissionAllowed'],'current authority unavailable')
  row_path=[]
  at=row
  while at!=0:
   row_path.append(at);parent=frames[at-1]['window']['selected'];require(0<=parent<at,'bad selected order');at=parent
  require(len(row_path)==height,'wrong selected height')
  reference.append({'row':row,'id':source['id'],'blue_score':score,'daa_score':daa,'height':height,'canonical_header_sha256':sha(raw),'prior_read_identity':old_id['readIdentity'],'prior_path_digest':old_id['path']})
  slot=0
  for id in [0,42,2**64-1]:
   for name in ['GetSink','GetSinkBlueScore','GetBlockCount','GetBlockDagInfo']:
    method=req[name];request=intf(101,id)+lf(method,b'')
    if name=='GetSink':payload=lf(1,source['id'].encode())
    elif name=='GetSinkBlueScore':payload=intf(1,score)
    else:payload=lf(1000,lf(1,errors['COUNT_REFUSAL'if name=='GetBlockCount'else'DAG_REFUSAL'].encode()))
    response=intf(101,id)+lf(resp[name],payload)
    expected.append({'row':row,'slot':slot,'method':method,'id':id,'request_hex':request.hex(),'response_hex':response.hex(),'request_sha256':sha(request),'response_sha256':sha(response),'original_runtime':False})
    lines.append(f' if row=={row}&&slot=={slot}{{return .Some(TipStatsFixture{{method:{method},height:{height},request:{arr(request)},response:{arr(response)}}})}}')
    slot+=1
  require(slot==12,'missing expected cases')
 require(len(expected)==36 and reference[1]['blue_score']==reference[2]['blue_score'] and reference[1]['id']!=reference[2]['id'],'sibling controls')
 lines+=[' .None','}']
 return ('\n'.join(lines)+'\n').encode(),{'scope':'independent canonical header/receipt + original schema encoding, source-only runtime unrun','reference':reference,'case_count':len(expected),'cases':expected}
