#!/usr/bin/env python3
"""Independent official v2.3 schema encode of bounded original archive
header and selected-path projections, not expected responses from Blood."""
from pathlib import Path
import json,subprocess,shutil,sys
H=Path(__file__).resolve().parent;P=H.parent;SCHEMA=P.parent/'rpc/grpc/core/proto'
PRO=shutil.which('protoc') or shutil.which('vtkprotoc-pv5.13')
def proto(which,txt):
 assert PRO
 return subprocess.check_output([PRO,f'-I{SCHEMA}',f'--encode=protowire.{which}','messages.proto'],input=txt.encode())
def roundtrip(which,b):
 text=subprocess.check_output([PRO,f'-I{SCHEMA}',f'--decode=protowire.{which}','messages.proto'],input=b)
 assert subprocess.check_output([PRO,f'-I{SCHEMA}',f'--encode=protowire.{which}','messages.proto'],input=text)==b
 return text.decode()
def source():
 later=P/'historical-transaction-replay-later'
 if not (later/'source-receipt.json').exists():subprocess.run([sys.executable,str(later/'materialize.py')],check=True,timeout=600)
 prior=P/'archive-history-bridge/generate.py';g={'__file__':str(prior)}
 exec(compile(prior.read_text().split('rows=(0,211,')[0],str(prior),'exec'),g)
 return g
def cases(rev):
 g=source();blocks=g['blocks'];ids=[x['header']['hash'] for x in blocks]
 j=json.loads((P/'archive-dynamic-joint-replay/oracle.json').read_text())['generations'][rev]
 active=g['selected'](j['row']);assert [ids[x] for x in active]==j['selectedIDs']
 assert blocks[j['row']]['header']['utxoCommitment']==j['verifiedDiskRoot']
 base='/blood.archive.v1.ChainArchive/MessageStream_';path=base+j['jointGeneration']
 def get(n,row,flag=False):
  ident='ff'*32 if row is None else ids[row];req=proto('KaspadRequest',f'id: {n} getBlockRequest {{ hash: "{ident}" includeTransactions: {str(flag).lower()} }}')
  if flag:return req,error(n,'getBlockResponse','archive header projection only; transaction RPC unavailable')
  if row is None:return req,error(n,'getBlockResponse','block not found in bounded archive')
  b=blocks[row]['header'];f=[]
  for k in ('version','timestamp','bits','nonce','daaScore','blueScore'):f.append(f'{k}: {b[k]}')
  for k in ('hashMerkleRoot','acceptedIdMerkleRoot','utxoCommitment','pruningPoint','hash'):f.append(f'{k}: "{b[k]}"')
  f.append(f'blueWork: "{int(b["blueWork"],16):x}"')
  for level in b['parentsByLevel']:f.append('parents { '+' '.join(f'parentHashes: "{x}"' for x in level)+' }')
  ans=proto('KaspadResponse',f'id: {n} getBlockResponse {{ block {{ header {{ {" ".join(f)} }} }} }}')
  return req,ans
 def chain(n,row,flag=False,confirm=False):
  ident='ff'*32 if row is None else ids[row];q=f'id: {n} getVirtualChainFromBlockRequest {{ startHash: "{ident}" includeAcceptedTransactionIds: {str(flag).lower()} '+('minConfirmationCount: 0 'if confirm else '')+'}'
  req=proto('KaspadRequest',q)
  if flag or confirm:return req,error(n,'getVirtualChainFromBlockResponse','archive chain hashes only; acceptance IDs and confirmations unavailable')
  if row is None:return req,error(n,'getVirtualChainFromBlockResponse','block not found in bounded archive')
  p=g['selected'](row);i=0
  while i<min(len(p),len(active))and p[i]==active[i]:i+=1
  assert i>0;rm=p[i:][::-1];ad=active[i:]
  fields=' '.join(f'removedChainBlockHashes: "{ids[x]}"'for x in rm)+' '+' '.join(f'addedChainBlockHashes: "{ids[x]}"'for x in ad)
  return req,proto('KaspadResponse',f'id: {n} getVirtualChainFromBlockResponse {{ {fields} }}')
 def error(n,method,msg):return proto('KaspadResponse',f'id: {n} {method} {{ error {{ message: "{msg}" }} }}')
 def positive(name,pairs):return name,[q for q,a in pairs],0,[a for q,a in pairs],path
 one,oneans=get(1,j['row'])
 if rev==1:
  pairs=[get(n,row) for n,row in enumerate((0,211,319,320,256),1)]+[chain(n,row)for n,row in enumerate((0,211,319,320,256),6)]
  assert g['selected'](319)[-2]==316 and g['selected'](320)[-2]==316
  return [positive('header-chain-batch',pairs),positive('unknown-archive',[get(1,None),chain(2,None)]),positive('unsupported-optional',[get(1,320,True),chain(2,211,True),chain(3,211,False,True)]),('malformed-after-valid',[one,one[:-1]],3,[],path),('duplicate-id',[one,one],3,[],path),('submit-refused',[proto('KaspadRequest','id: 1 submitBlockRequest {}')],12,[],path),('wrong-generation',[one],12,[],base+'ff'*32),('current-official-path',[one],12,[],'/protowire.RPC/MessageStream')]
 else:
  pairs=[get(n,row)for n,row in enumerate((211,319,320),1)]+[chain(n,row)for n,row in enumerate((211,320,319,0),4)]
  old=json.loads((P/'archive-dynamic-joint-replay/oracle.json').read_text())['generations'][1]['jointGeneration']
  return [positive('inverse-header-chain-batch',pairs),('old-high-generation',[one],12,[],base+old),('malformed-hash',[proto('KaspadRequest','id: 1 getBlockRequest { hash:"bad" }')],3,[],path),('current-dag-refused',[proto('KaspadRequest','id: 1 getBlockDagInfoRequest {}')],12,[],path)]
if __name__=='__main__':
 for rev in (1,2):
  c=cases(rev)
  for name,req,code,ans,path in c:
   for b in ans:roundtrip('KaspadResponse',b)
  print('Independent official archive projection cases',rev,len(c),sum(len(x[3])for x in c),flush=True)
