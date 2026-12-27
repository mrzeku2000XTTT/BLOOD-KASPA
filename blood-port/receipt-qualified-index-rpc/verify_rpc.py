"""Independent official protobuf schema + pinned original archived source
expectations. Fresh native subprocesses only; no service/socket."""
from pathlib import Path
import argparse,gzip,hashlib,json,os,runpy,shutil,subprocess as S
H=Path(__file__).resolve().parent
def sha(b):return hashlib.sha256(b).hexdigest()
def pin(p,want):
 b=p.read_bytes();assert sha(b)==want,p;return b
def oracle(root,rust,prior,query):
 # Reuse prior independent state/identity oracle; not any Blood result.
 fn=runpy.run_path(str(query/'oracle.py'))['build'];base=fn(root,rust,prior)
 schema=rust/'rpc/grpc/core/proto'
 pin(schema/'messages.proto','d94b75a4b67e7d087353869b94b79a48b503716a54be3edfc6707d344651a31e')
 pin(schema/'rpc.proto','0527905aee91dd1f65615e2ab1147794d8f1a73f38f0989fafe23618a75dec06')
 pro=shutil.which('protoc') or shutil.which('vtkprotoc-pv5.13');assert pro
 def proto(which,text):
  return S.check_output([pro,f'-I{schema}',f'--encode=protowire.{which}','messages.proto'],input=text.encode())
 def roundtrip(b):
  txt=S.check_output([pro,f'-I{schema}','--decode=protowire.KaspadResponse','messages.proto'],input=b)
  assert S.check_output([pro,f'-I{schema}','--encode=protowire.KaspadResponse','messages.proto'],input=txt)==b
  return txt.decode()
 # Exact original text projection code, already independently tested in
 # prior official schema body test. Extract only pure tx_text function.
 p=root/'archive-dynamic-joint-rpc-body/rpc_oracle.py'
 pinrow=[l for l in (H/'RPC-SOURCE-SHA256.txt').read_text().splitlines() if l.endswith('archive-dynamic-joint-rpc-body/rpc_oracle.py')][0]
 s=pin(p,pinrow.split()[0]).decode();g={};exec(s[s.index('def tx_text('):s.index('def get_full(')],g);tx_text=g['tx_text']
 source=gzip.decompress(pin(rust/'testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz','b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970'))
 blocks=base['blocks'];ids={b['hash']:int(i) for i,b in blocks.items()}
 orig={ids[b['header']['hash']]:b for l in source.splitlines()[1:] if (b:=json.loads(l))['header']['hash'] in ids}
 assert set(orig)=={220,221,222}
 cx=json.loads(pin(root/'archive-context-windows/source-receipt.json','f9a979ba652f1972ac7eb6bea7d4c3c2e31a3d79c073c3f14b96fef8165ec1c4'))
 frames=cx['frames'];gen=base['genesis']
 def path(row):
  p=[]
  while row:p.append(frames[row-1]['id']);row=frames[row-1]['window']['selected']
  return [gen]+p[::-1]
 def error(n,method,msg):
  return proto('KaspadResponse',f'id: {n} {method} {{ error {{ message: "{msg}" }} }}')
 def block_case(n,row,body=True,current=False):
  bid=blocks[str(row)]['hash'] if row is not None else 'ff'*32
  req=proto('KaspadRequest',f'id: {n} getBlockRequest {{ hash: "{bid}" includeTransactions: {str(body).lower()} }}')
  if current:
   msg='Block is unadmitted archive evidence; authenticated context missing' if row is not None else 'No authenticated local block'
   return req,error(n,'getBlockResponse',msg)
  if row is None:return req,error(n,'getBlockResponse','block not found in bounded archive')
  b=orig[row]['header'];f=[]
  for k in ('version','timestamp','bits','nonce','daaScore','blueScore'):f.append(f'{k}: {b[k]}')
  for k in ('hashMerkleRoot','acceptedIdMerkleRoot','utxoCommitment','pruningPoint','hash'):f.append(f'{k}: "{b[k]}"')
  f.append(f'blueWork: "{int(b["blueWork"],16):x}"')
  for level in b['parentsByLevel']:f.append('parents { '+' '.join(f'parentHashes: "{x}"'for x in level)+' }')
  ts=' '.join(tx_text(t)for t in orig[row]['transactions']) if body else ''
  return req,proto('KaspadResponse',f'id: {n} getBlockResponse {{ block {{ header {{ {" ".join(f)} }} {ts} }} }}')
 def chain_case(n,row,active,opt=False,conf=False,current=False):
  bid=gen if row==0 else blocks[str(row)]['hash'] if row is not None else 'ff'*32
  flags=f'includeAcceptedTransactionIds: {str(opt).lower()} '+('minConfirmationCount: 0' if conf else '')
  req=proto('KaspadRequest',f'id: {n} getVirtualChainFromBlockRequest {{ startHash: "{bid}" {flags} }}')
  if current:return req,error(n,'getVirtualChainFromBlockResponse','current virtual chain unavailable; authenticated current history missing')
  if opt or conf:return req,error(n,'getVirtualChainFromBlockResponse','archive chain hashes only; acceptance IDs and confirmations unavailable')
  if row is None:return req,error(n,'getVirtualChainFromBlockResponse','block not found in bounded archive')
  a=path(row);b=path(active);i=0
  while i<min(len(a),len(b)) and a[i]==b[i]:i+=1
  assert i>0
  text=' '.join(f'removedChainBlockHashes: "{v}"' for v in a[i:][::-1])+' '+' '.join(f'addedChainBlockHashes: "{v}"' for v in b[i:])
  return req,proto('KaspadResponse',f'id: {n} getVirtualChainFromBlockResponse {{ {text} }}')
 return base,proto,roundtrip,block_case,chain_case,error
def run(exe,writer,base,root,rust,prior,query,outer):
 assert os.readlink('/proc/self/ns/net')!=outer
 original,proto,roundtrip,block_case,chain_case,error=oracle(root,rust,prior,query)
 base.mkdir();req_path=base.parent/'request.pb';checks=[];calls=0;ids=original['generations']
 files=['qualified.idx','active.cp','active.wal']
 def snap(cwd):return {n:(cwd/n).read_bytes() for n in files if (cwd/n).exists()}
 def write(mode):
  nonlocal calls
  p=S.run([str(writer),mode],cwd=base,capture_output=True,timeout=120);calls+=1
  assert p.returncode==0 and p.stdout==b'OK_PRIVATE_WRITER\n' and not p.stderr
  checks.append(dict(case='separate fixture writer '+mode,files={n:sha(v)for n,v in snap(base).items()}))
 def req(name,gen,pair,mode='archive',err=None,cwd=base,anchor=None):
  nonlocal calls
  request,expected=pair;req_path.write_bytes(request);before=snap(cwd)
  p=S.run([str(exe),mode,anchor or gen['view']['readIdentity'],str(req_path)],cwd=cwd,capture_output=True,timeout=120);calls+=1
  assert snap(cwd)==before,name
  if err is not None:
   assert p.returncode==2 and not p.stdout and p.stderr.decode().strip()==err,(name,p.returncode,p.stdout,p.stderr)
   checks.append(dict(case=name,mode=mode,refusal=err,files_unchanged=True,request_sha=sha(request)));return
  assert p.returncode==0 and not p.stderr and p.stdout==expected,(name,p.returncode,p.stderr,sha(p.stdout),sha(expected))
  decoded=roundtrip(p.stdout)
  checks.append(dict(case=name,mode=mode,files_unchanged=True,request_sha=sha(request),response_sha=sha(p.stdout),response_bytes=len(p.stdout),official_roundtrip=True))
  return decoded
 for j,mode in enumerate(('init','advance','sibling')):
  write(mode);g=ids[j];tip=g['view']['row']
  if j:
   req('stale block same or prior root',g,block_case(31,tip),err='stale read identity',anchor=ids[j-1]['view']['readIdentity'])
   req('stale virtual chain identity',g,chain_case(32,tip,tip),err='stale read identity',anchor=ids[j-1]['view']['readIdentity'])
  for row in (220,221,222):
   req(f'row{tip} full block {row}',g,block_case(100+row,row))
  req(f'row{tip} header-only block {tip}',g,block_case(410,tip,False))
  for row in (0,220,221,222):
   req(f'row{tip} selected-chain relative {row}',g,chain_case(500+row,row,tip))
  # Existing current GetBlock cannot return the actual archived body.
  text=req(f'row{tip} current unadmitted body',g,block_case(590,tip,current=True),mode='current')
  assert 'error {' in text and 'block {' not in text
 assert ids[1]['view']['root']==ids[2]['view']['root'] and ids[1]['view']['readIdentity']!=ids[2]['view']['readIdentity']
 g=ids[-1];row=221
 # Typed official current refusal, even with verified equal-root archive.
 req('current unknown block',g,block_case(604,None,current=True),mode='current')
 req('current virtual chain',g,chain_case(605,222,row,current=True),mode='current')
 req('current block count unavailable',g,(proto('KaspadRequest','id: 606 getBlockCountRequest {}'),error(606,'getBlockCountResponse','archival coverage is not estimated block count; current virtual DAA and retention root unavailable')),mode='current')
 req('current DAG info unavailable',g,(proto('KaspadRequest','id: 607 getBlockDagInfoRequest {}'),error(607,'getBlockDagInfoResponse','current virtual parents, difficulty, past median time, DAA and pruning authority unavailable')),mode='current')
 req('unknown historical block',g,block_case(608,None))
 req('unknown historical selected chain',g,chain_case(609,None,row))
 req('unsupported acceptance IDs',g,chain_case(610,222,row,opt=True))
 req('unsupported confirmations',g,chain_case(611,222,row,conf=True))
 valid=block_case(612,row)[0]
 req('truncated request',g,(valid[:-1],None),err='malformed or unverified')
 req('duplicate request ID',g,(valid+bytes([168,6,1]),None),err='malformed or unverified')
 req('invalid hash',g,(proto('KaspadRequest','id: 613 getBlockRequest {hash: "bad"}'),None),err='malformed or unverified')
 req('submit unavailable',g,(proto('KaspadRequest','id: 614 submitBlockRequest {}'),None),err='unsupported')
 req('current submit unavailable',g,(proto('KaspadRequest','id: 615 submitBlockRequest {}'),None),mode='current',err='unsupported')
 req('oversize request',g,(b'\0'*4097,None),err='request')
 # Current request type is not an archive response route.
 req('current DAG unavailable on archive route',g,(proto('KaspadRequest','id: 616 getBlockDagInfoRequest {}'),None),err='unsupported')
 # Copy private current files, corrupt just the immutable catalogue, then
 # refuse serialization before any byte can be emitted.
 bad=base.parent/'bad-catalogue';bad.mkdir()
 for n in files:shutil.copyfile(base/n,bad/n)
 p=bad/'qualified.idx';b=bytearray(p.read_bytes());b[-1]^=1;p.write_bytes(b)
 req('corrupt copied catalogue',g,block_case(617,row),err='read refused',cwd=bad)
 ok=[x for x in checks if x.get('official_roundtrip')]
 return dict(scope='qualified existing cold archive index; official protobuf local payload only; no network or current consensus authority',
   original_encoder_source_reused=True,actual_native_processes=calls,official_exact_responses=len(ok),full_original_block_responses=9,original_transactions=18,
   typed_chain_responses=12,header_only_responses=3,current_typed_refusals=7,stale_identity_refusals=4,read_only_disk_mutations=0,
   archive_root=ids[-1]['view']['root'],equal_root_read_identities=ids[1]['view']['readIdentity']+':'+ids[2]['view']['readIdentity'],
   schema_sha={'messages.proto':'d94b75a4b67e7d087353869b94b79a48b503716a54be3edfc6707d344651a31e','rpc.proto':'0527905aee91dd1f65615e2ab1147794d8f1a73f38f0989fafe23618a75dec06'},checks=checks)
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for a in ('exe','writer','out','blood-port','rust','prior','query'):p.add_argument('--'+a,type=Path,required=True)
 p.add_argument('--outer',required=True);a=p.parse_args()
 result=run(*(getattr(a,n).resolve() for n in ('exe','writer','out','blood_port','rust','prior','query')),a.outer)
 (a.out.parent/'rpc-receipt.json').write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
 print('PASS',result['actual_native_processes'],'native subprocesses',result['official_exact_responses'],'official protobuf bytes/roundtrips')
