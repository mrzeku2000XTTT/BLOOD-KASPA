#!/usr/bin/env python3
"""Official v2.3 protobuf original consensus-field full-body projection.
Expected fields and full hashes from pinned original public archive only,
never native response output. Reuses prior independent header/path oracle."""
from pathlib import Path
import runpy,json,hashlib,sys
H=Path(__file__).resolve().parent;P=H.parent;sys.dont_write_bytecode=True
prior=runpy.run_path(str(P/'archive-dynamic-joint-rpc/rpc_oracle.py'),run_name='prior_header_selected_oracle')
proto,roundtrip,source=(prior[x]for x in ('proto','roundtrip','source'))
body=runpy.run_path(str(P/'cli-replay/replay_go_bodies.py'),run_name='independent_original_full_tx_hash')
def tx_text(t):
 assert t['version'] in (0,1) and t['verboseData'] is None
 f=[f'version: {t["version"]}',f'lockTime: {t["lockTime"]}',f'subnetworkId: "{t["subnetworkId"]}"',f'gas: {t["gas"]}',f'payload: "{t["payload"]}"',f'storage_mass: {t["storageMass"]}']
 for i in t['inputs']:
  assert i['verboseData'] is None and (i['computeBudget']==0 if t['version']==0 else i['sigOpCount']==0)
  p=i['previousOutpoint'];f.append(f'inputs {{ previousOutpoint {{ transactionId: "{p["transactionId"]}" index: {p["index"]} }} signatureScript: "{i["signatureScript"]}" sequence: {i["sequence"]} sigOpCount: {i["sigOpCount"]} computeBudget: {i["computeBudget"]} }}')
 for o in t['outputs']:
  assert o['covenant'] is None and o['verboseData'] is None
  script=bytes.fromhex(o['scriptPublicKey']);version=int.from_bytes(script[:2],'little');f.append(f'outputs {{ amount: {o["value"]} scriptPublicKey {{ version: {version} scriptPublicKey: "{script[2:].hex()}" }} }}')
 return 'transactions { '+' '.join(f)+' }'
def get_full(g,n,row):
 blocks=g['blocks'];ident='ff'*32 if row is None else blocks[row]['header']['hash'];req=proto('KaspadRequest',f'id: {n} getBlockRequest {{ hash: "{ident}" includeTransactions: true }}')
 if row is None:return req,proto('KaspadResponse',f'id: {n} getBlockResponse {{ error {{ message: "block not found in bounded archive" }} }}')
 b=blocks[row]['header'];f=[]
 for k in ('version','timestamp','bits','nonce','daaScore','blueScore'):f.append(f'{k}: {b[k]}')
 for k in ('hashMerkleRoot','acceptedIdMerkleRoot','utxoCommitment','pruningPoint','hash'):f.append(f'{k}: "{b[k]}"')
 f.append(f'blueWork: "{int(b["blueWork"],16):x}"')
 for level in b['parentsByLevel']:f.append('parents { '+' '.join(f'parentHashes: "{x}"' for x in level)+' }')
 ts=blocks[row]['transactions'];assert ts
 assert body['merkle']([body['hashd'](body['tx'](t),b'TransactionHash')for t in ts]).hex()==b['hashMerkleRoot']
 ans=proto('KaspadResponse',f'id: {n} getBlockResponse {{ block {{ header {{ {" ".join(f)} }} {" ".join(tx_text(t)for t in ts)} }} }}')
 return req,ans
def corpus():
 g=source();blocks=g['blocks'];rows=[]
 for i,b in enumerate(blocks):
  ts=b['transactions'];full=[body['hashd'](body['tx'](t),b'TransactionHash')for t in ts];merkle=body['merkle'](full).hex();assert merkle==b['header']['hashMerkleRoot']
  rows.append(dict(row=i,blockId=b['header']['hash'],merkle=merkle,transactions=len(ts),fullHashes=[v.hex()for v in full],provenance='local-prefix' if i<=211 else ('local-companion' if i==319 else 'remote-actual')))
 assert len(rows)==321 and sum(x['transactions']for x in rows)==430
 result=dict(scope='original archived skip-PoW complete body projection; not current',blocks=len(rows),transactions=sum(x['transactions']for x in rows),versions={str(v):sum(t['version']==v for b in blocks for t in b['transactions'])for v in (0,1)},nonzeroStorageMass=sum(t['storageMass']!=0 for b in blocks for t in b['transactions']),nonzeroComputeBudget=sum(i['computeBudget']!=0 for b in blocks for t in b['transactions']for i in t['inputs']),provenance={s:dict(blocks=sum(x['provenance']==s for x in rows),transactions=sum(x['transactions']for x in rows if x['provenance']==s))for s in ('local-prefix','remote-actual','local-companion')},rows=rows)
 assert result['provenance']=={'local-prefix':{'blocks':212,'transactions':212},'remote-actual':{'blocks':108,'transactions':216},'local-companion':{'blocks':1,'transactions':2}}
 return result
def cases(rev):
 g=source();c=prior['cases'](rev);path=c[0][4]
 def pos(name,pairs):return name,[q for q,a in pairs],0,[a for q,a in pairs],path
 if rev==1:
  name,req,code,ans,pth=c[2];assert name=='unsupported-optional';q,a=get_full(g,1,None);c[2]=(name,[q,*req[1:]],code,[a,*ans[1:]],pth)
  for start in range(0,321,16):c.append(pos(f'body-{start:03d}',[get_full(g,n,i)for n,i in enumerate(range(start,min(start+16,321)),1)]))
  assert len(c)==29 and sum(len(x[3])for x in c)==336
 else:
  name,req,code,ans,pth=c[0];assert name=='inverse-header-chain-batch';pairs=[get_full(g,n,row)for n,row in enumerate((211,319,320),1)];c[0]=('inverse-body-chain-batch',[q for q,a in pairs]+req[3:],code,[a for q,a in pairs]+ans[3:],pth)
  assert len(c)==4 and sum(len(x[3])for x in c)==7
 return c
if __name__=='__main__':
 import argparse
 a=argparse.ArgumentParser();a.add_argument('--check',action='store_true');o=a.parse_args();d=corpus();f=H/'SOURCE-BODY-ORACLE.json';t=json.dumps(d,indent=2)+'\n'
 if o.check:assert f.read_text()==t
 else:f.write_text(t)
 for rev in (1,2):
  c=cases(rev)
  for name,req,code,ans,path in c:
   for b in ans:roundtrip('KaspadResponse',b)
  print('Independent official full-body archive projection cases',rev,len(c),sum(len(x[3])for x in c),flush=True)
 print('Independent original archive bodies',d['blocks'],'transactions',d['transactions'],d['provenance'],flush=True)
