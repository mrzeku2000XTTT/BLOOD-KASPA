#!/usr/bin/env python3
"""Independent original public source, exact original accepted spend receipts,
existing physical index, official protobuf V2/accepting-block query vectors.
Not an actual raw capture. No expected response bytes passed to Blood."""
from pathlib import Path
import sys,runpy,json,hashlib,collections
H=Path(__file__).resolve().parent;P=H.parent;sys.dont_write_bytecode=True
a=runpy.run_path(str(P/'archive-dynamic-joint-rpc-acceptance/rpc_oracle.py'),run_name='independent_original_groups')
proto,roundtrip,chain_from,table=(a[k]for k in ('proto','roundtrip','chain_from','table'))
sha=lambda raw:hashlib.sha256(raw).hexdigest();le=lambda n,k=8:int(n).to_bytes(k,'little');bx=bytes.fromhex
def pinfile(p,want):
 assert sha(p.read_bytes())==want,p
 return json.loads(p.read_text())
def typed(x):
 assert 'covenant_id' not in x or x['covenant_id'] is None
 return bx(x['id'])+le(x['index'],4)+le(x['daa'])+le(x['value'])+bytes([x['coinbase']])+le(x['version'],2)+le(len(bx(x['script'])))+bx(x['script'])
def source():
 g,t=table();blocks=g['blocks'];rows={};steps={}
 for key,want in [('extended','b1c75eaf914e8d3078ea53e3a6b0380086064689cf6168fcf32e21831d90601a'),('later','4e9fe9cb463c31e93ad651c150f523a7cdb58bc8c0aab03aa3165b121b6a2bec')]:
  ss=pinfile(P/f'historical-transaction-replay-{key}/source-receipt.json',want)['Custom450']
  for i,r in ss['seeds'].items():assert r['root']==blocks[int(i)]['header']['utxoCommitment'];rows[int(i)]=r['rows']
  for i,r in ss['steps'].items():assert r['root']==blocks[int(i)]['header']['utxoCommitment'];rows[int(i)]=r['rows'];steps[int(i)]=r
 d=pinfile(P/'archive-dynamic-accepted-index/oracle.json','a58d8b29fc3075523a15ba84e308530b0c15a9a6ee7706fb4a7c4e265e32f3b4')
 assert d['acceptanceTablePin']==t['acceptanceTablePin'] and (d['allAcceptingBlocks'],d['allSourceGroups'],d['allOccurrences'],d['emptySourceGroups'])==(320,936,616,427)
 pre=b'KBPAC002'+le(320);pop=[[]];count=0;gc=0;inputs=0;old_cb=0;old_ord=0
 for r in t['records']:
  i=r['row'];b=blocks[i]['header'];pre+=le(i)+bx(b['hash'])+bx(b['utxoCommitment'])+le(r['sourceGroups']);xs=[]
  spent_inputs=set()
  for k,gr in enumerate(r['sources']):
   sr=gr['sourceRow'];pre+=bx(gr['sourceId'])+le(len(gr['entries']));gc+=1
   p=steps.get(i);sp=g['selected'][i]
   proof=p['sources'][k] if p else None
   for e in gr['entries']:
    j=e['ordinal'];tx=blocks[sr]['transactions'][j];ident=e['id'];full=a['body']['blake'](a['body']['full'](tx),b'TransactionHash').hex()
    assert ident==a['body']['txid'](tx).hex();ss=[];compute=0
    if j:
     rec=next(z for z in proof['accepted'] if z['ordinal']==j);assert rec['id']==ident and rec['full_hash']==full and rec['row']==sr
     ss=[rec['spent']];assert len(tx['inputs'])==len(ss)==1;compute=rec['compute']
     for inp,x in zip(tx['inputs'],ss):
      point=(inp['previousOutpoint']['transactionId'],inp['previousOutpoint']['index'])
      assert point==(x['id'],x['index']) and point not in spent_inputs;spent_inputs.add(point)
      before=[y for y in rows[sp]if (y['id'],y['index'])==point];after=[y for y in rows[i]if (y['id'],y['index'])==point]
      assert before==[x] and not after
      # All actual selected parent/removal witnesses. No fabricated same-
      # mergeset creation/spend compensation or current UTXO lookup.
      old_cb+=x['coinbase'];old_ord+=not x['coinbase']
    else:assert tx['inputs']==[] and tx['subnetworkId']=='01'+'00'*19
    pre+=le(j)+bx(ident)+bx(full)+le(compute)+le(len(ss))
    for x in ss:
     raw=typed(x);pre+=le(len(raw))+raw;inputs+=1
    xs.append(dict(row=i,sourceRow=sr,sourceId=gr['sourceId'],sourceTime=blocks[sr]['header']['timestamp'],ordinal=j,id=ident,fullHash=full,compute=compute,tx=tx,spent=ss));count+=1
  pop.append(xs)
 assert (count,inputs,gc,old_cb,old_ord)==(616,296,936,32,264)
 return g,t,pop,dict(rows=320,groups=gc,accepted=count,inputs=inputs,coinbaseSpents=old_cb,ordinarySpents=old_ord,populatedTablePin=sha(pre),originalAcceptanceTablePin=t['acceptanceTablePin'],storageAcceptanceOraclePin='a58d8b29fc3075523a15ba84e308530b0c15a9a6ee7706fb4a7c4e265e32f3b4',allInputsFromRootBoundRemovedState=True,sameMergesetFallbackNeeded=0,currentAuthority=False)
def s(k,v):
 if isinstance(v,bool):return f'{k}:{str(v).lower()}'
 if isinstance(v,int):return f'{k}:{v}'
 return f'{k}:{json.dumps(v)}'
def msg(k,parts):return k+' { '+' '.join(parts)+' }'
def addr(script):
 assert len(script)==68 and script[:2]=='20'and script[-2:]=='ac';p='kaspadev';data=b'\0'+bx(script[2:-2]);bits=''.join(f'{b:08b}'for b in data);bits+= '0'*((-len(bits))%5);digits=[int(bits[i:i+5],2)for i in range(0,len(bits),5)]
 # Independent public Kaspa cashaddr conversion.
 v=1
 for x in [*(ord(y)&31 for y in p),0,*digits,*([0]*8)]:
  hi=v>>35;v=((v&0x07ffffffff)<<5)^x
  for i,m in enumerate([0x98f2bc8e61,0x79b76d99e2,0xf33e5fb3c4,0xae2eabe2a8,0x1e4f43e470]):
   if hi&(1<<i):v^=m
 v^=1;alpha='qpzry9x8gf2tvdw0s3jn54khce6mua7l'
 return p+':'+''.join(alpha[x]for x in digits+[(v>>(35-5*i))&31 for i in range(8)])
def script_text(version,script):
 assert version==0 and len(script)==68 and script[:2]=='20'and script[-2:]=='ac';return msg('scriptPublicKey',[s('version',version),s('scriptPublicKey',script)])
def verbose_script(script,level):
 return msg('verboseData',[s('scriptPublicKeyType','pubkey'),s('scriptPublicKeyAddress',addr(script))]if level>=1 else [])
def utxo(x,lv,plain):
 f=[]
 if lv>=2 or plain:f.extend([s('amount',x['value']),script_text(x['version'],x['script'])])
 if lv==3 or plain:f.append(s('blockDaaScore',x['daa']))
 if lv>=2 or plain:f.append(s('isCoinbase',x['coinbase']))
 if not plain:f.append(verbose_script(x['script'],lv))
 return msg('utxoEntry',f)
def opt_tx(e,lv,plain=False):
 t=e['tx'];f=[]
 if lv==3 or plain:f.append(s('version',t['version']))
 for i,x in zip(t['inputs'],e['spent']):
  a=[];po=i['previousOutpoint']
  if lv>=2 or plain:a.append(msg('previousOutpoint',[s('transactionId',po['transactionId']),s('index',po['index'])]))
  if lv>=1 or plain:a.append(s('signatureScript',i['signatureScript']))
  if lv>=2 or plain:a.extend([s('sequence',i['sequence']),s('sigOpCount',i.get('sigOpCount',0))])
  a.append(msg('verboseData',[utxo(x,lv,plain)]))
  if lv>=2 or plain:a.append(s('computeBudget',i.get('computeBudget',0)))
  f.append(msg('inputs',a))
 for o in t['outputs']:
  a=[];sp=o['scriptPublicKey'];assert sp[:4]=='0000' and o['covenant'] is None
  if lv>=1 or plain:a.extend([s('value',o['value']),script_text(0,sp[4:])])
  if not plain:a.append(verbose_script(sp[4:],lv))
  f.append(msg('outputs',a))
 if lv==3 or plain:f.append(s('lockTime',t['lockTime']))
 # Under original signable converter always present (including Some(0)/Some(empty)).
 f.extend([s('subnetworkId',t['subnetworkId']),s('gas',t['gas']),s('payload',t['payload']),s('mass',t['storageMass'])])
 v=[]
 if lv>=1 or plain:v.extend([s('transactionId',e['id']),s('hash',e['fullHash'])])
 if lv>=2 and not plain:v.append(s('computeMass',e['compute']))
 if lv>=1 and not plain:v.extend([s('blockHash',e['sourceId']),s('blockTime',e['sourceTime'])])
 f.append(msg('verboseData',v));return f
def opt_header(b,lv):
 f=[s('hash',b['hash'])]
 if lv>=1:f.append(s('version',b['version']))
 if lv>=2:
  runs=[]
  for i,p in enumerate(b['parentsByLevel'],1):
   if runs and runs[-1][1]==p:runs[-1]=(i,p)
   else:runs.append((i,p))
  for n,p in runs:f.append(msg('parentsByLevel',[*(s('parentHashes',h)for h in p),s('cumulativeLevel',n)]))
  f.extend([s('hashMerkleRoot',b['hashMerkleRoot']),s('acceptedIdMerkleRoot',b['acceptedIdMerkleRoot'])])
  if lv==3:f.append(s('utxoCommitment',b['utxoCommitment']))
 if lv>=1:f.extend([s(k,b[k])for k in ('timestamp','bits','nonce','daaScore')]+[s('blueWork',f'{int(b["blueWork"],16):x}'),s('blueScore',b['blueScore'])])
 if lv==3:f.append(s('pruningPoint',b['pruningPoint']))
 return msg('chainBlockHeader',f)
def v2_req(n,ident,lv,confirm):
 fs=[s('startHash',ident)]
 if lv is not None:fs.append(s('dataVerbosityLevel',lv))
 if confirm is not None:fs.append(s('minConfirmationCount',confirm))
 return proto('KaspadRequest',s('id',n)+' '+msg('getVirtualChainFromBlockV2Request',fs))
def v2_resp(g,t,pop,n,tip,start,lv,confirm):
 d=a['diff'](g,t,tip,start,confirm or 0,True);actual=3 if lv is None else lv;f=[]
 f.extend(s('removedChainBlockHashes',h)for h in d['removed']);f.extend(s('addedChainBlockHashes',h)for h in d['added'])
 for row in d['addedRows']:
  txs=pop[row];f.append(msg('chainBlockAcceptedTransactions',[opt_header(g['blocks'][row]['header'],actual),*(msg('acceptedTransactions',opt_tx(x,actual))for x in txs)]))
 b=proto('KaspadResponse',s('id',n)+' '+msg('getVirtualChainFromBlockV2Response',f))
 info=dict(start=start,removed=d['removedRows'],added=d['addedRows'],verbosity=lv,effectiveVerbosity=actual,historicalMinConfirm=confirm,acceptedIds=d['acceptedIds'],groups=d['sourceGroups'],populatedInputs=sum(len(x['spent'])for row in d['addedRows']for x in pop[row]),selectedTxIds=[x['id']for row in d['addedRows']for x in pop[row]])
 return b,info
def tx_req(n,selector,ids):
 k,x=selector;return proto('KaspadRequest',s('id',n)+' '+msg('getTransactionsByAcceptingBlockRequest',[s(k,x),*(s('transactionIds',i)for i in ids)]))
def err(n,method,message):return proto('KaspadResponse',s('id',n)+' '+msg(method,[msg('error',[s('message',message)])]))
def tx_resp(g,pop,n,tip,selector,ids):
 k,x=selector;row=None;bad=None
 if not ids:bad='accepted transaction ID filter must not be empty'
 elif len(set(ids))!=len(ids):bad='duplicate accepted transaction ID'
 elif k=='hash':
  row=g['idx'].get(x)
  if row is None:bad='accepting hash not found in bounded archive'
 else:
  row=next((i for i in chain_from(g['selected'],tip)if g['blocks'][i]['header']['daaScore']==x),None)
  if row is None:bad='no accepting block at exact archived selected-chain DAA score'
 txs=[]
 if bad is None:
  if row==0:bad='accepting block data unavailable in bounded archive'
  else:
   lookup={e['id']:e for e in pop[row]}
   if any(i not in lookup for i in ids):bad='transaction ID not accepted by specified archived block'
   else:txs=[lookup[i]for i in ids]
 if bad:return err(n,'getTransactionsByAcceptingBlockResponse',bad),dict(selector=list(selector),requestedIds=ids,error=bad,acceptedIds=0,populatedInputs=0)
 return proto('KaspadResponse',s('id',n)+' '+msg('getTransactionsByAcceptingBlockResponse',[msg('transactions',opt_tx(e,3,True))for e in txs])),dict(selector=list(selector),acceptingRow=row,requestedIds=ids,returnedIds=[e['id']for e in txs],acceptedIds=len(txs),populatedInputs=sum(len(e['spent'])for e in txs))
def build(rev,prepared=None):
 g,t,pop,meta=prepared or source();j=json.loads((P/'archive-dynamic-joint-replay/oracle.json').read_text())['generations'][rev];tip=j['row'];path='/blood.archive.v1.ChainArchive/MessageStream_'+j['jointGeneration'];base='/blood.archive.v1.ChainArchive/MessageStream_';cs=[];infos=[]
 def vbatch(name,values):
  req=[];ans=[]
  for n,(st,lv,c)in enumerate(values,1):
   req.append(v2_req(n,g['ids'][st]if st is not None else 'ff'*32,lv,c))
   if st is None:ans.append(err(n,'getVirtualChainFromBlockV2Response','block not found in bounded archive'));infos.append(dict(case=name,id=n,error='unknown archive block',acceptedIds=0,populatedInputs=0));continue
   answer,ir=v2_resp(g,t,pop,n,tip,st,lv,c);ans.append(answer);infos.append(dict(case=name,id=n,method='V2',**ir))
  cs.append((name,req,0,ans,path))
 def txbatch(name,values):
  req=[];ans=[]
  for n,(selection,ids)in enumerate(values,1):
   req.append(tx_req(n,selection,ids));answer,ir=tx_resp(g,pop,n,tip,selection,ids);ans.append(answer);infos.append(dict(case=name,id=n,method='byAcceptingBlock',**ir))
  cs.append((name,req,0,ans,path))
 def hashsel(row):return ('hash',g['ids'][row])
 def scoresel(row):return ('daaScore',g['blocks'][row]['header']['daaScore'])
 def ids(row):return [x['id']for x in pop[row]]
 if rev==1:
  vbatch('v2-all-verbosity-sibling',[(319,x,None)for x in (0,1,2,3,None)])
  vbatch('v2-full-fork',[(256,3,None)])
  vbatch('v2-original-all-and-score-tail',[(0,1,None),(211,0,5),(320,3,0),(None,2,None)])
  txbatch('accepting-hash-sibling-order',[(hashsel(320),ids(320)[::-1]),(hashsel(319),ids(319)[::-1]),(hashsel(214),ids(214)[::-1])])
  existing_scores={g['blocks'][i]['header']['daaScore']for i in chain_from(g['selected'],tip)};gap=next(i for i in range(1,g['blocks'][tip]['header']['daaScore'])if i not in existing_scores)
  txbatch('accepting-score-and-refusals',[(scoresel(320),ids(320)[::-1]),(('daaScore',gap),[ids(320)[0]]),(hashsel(320),['fe'*32]),(hashsel(320),[ids(320)[0]]*2),(hashsel(320),[]),(('hash','ff'*32),[ids(320)[0]])])
  good=cs[0][1][0];cs.extend([('wrong-generation',[good],12,[],base+'ff'*32),('official-current-route',[good],12,[],'/protowire.RPC/MessageStream'),('bad-v2-verbosity',[good[:-1]+b'\x04'],3,[],path),('malformed-trailing-envelope',[cs[3][1][0]+b'\xff'],3,[],path)])
  # Corrupt explicit enum0 final field byte within inner message (outer
  # id precedes the payload). No other bytes changed.
  assert cs[-2][1][0][-2:]==b'\x10\x04'
  assert len(cs)==9
 else:
  vbatch('v2-inverse-removals',[(320,None,None),(319,2,None),(256,3,None)])
  vbatch('v2-inverse-genesis',[(0,0,None),(0,3,5),(211,3,0)])
  txbatch('inverse-selected-score-and-retained-hash',[(scoresel(211),ids(211)),(hashsel(320),ids(320)[::-1]),(scoresel(320),[ids(320)[0]])])
  txbatch('inverse-wrong-id-and-genesis',[(hashsel(211),[ids(320)[0]]),(hashsel(0),[ids(211)[0]]),(hashsel(211),[ids(211)[0]]*2)])
  old=json.loads((P/'archive-dynamic-joint-replay/oracle.json').read_text())['generations'][1]['jointGeneration'];good=cs[0][1][0];cs.extend([('old-high-generation',[good],12,[],base+old),('inverse-current-route',[good],12,[],'/protowire.RPC/MessageStream'),('duplicate-stream-id',[good,good],3,[],path)])
  assert len(cs)==7
 for label,req,code,ans,p in cs:
  assert sum(len(r)for r in ans)<=524288,(label,sum(len(r)for r in ans))
  for b in ans:roundtrip('KaspadResponse',b)
 return cs,dict(revision=rev,sink=tip,joint=j['jointGeneration'],results=infos,cases=[dict(case=n,status=c,requests=len(q),responses=len(ans),responseBytes=sum(len(v)for v in ans),responseSha256=[sha(v)for v in ans])for n,q,c,ans,p in cs])
def cases(rev):return build(rev)[0]
if __name__=='__main__':
 import argparse
 p=argparse.ArgumentParser();p.add_argument('--check',action='store_true');o=p.parse_args();q=source();m=q[3];out=dict(scope='original native accepted-past/input removal witness archive only; current virtual not available',table=m,generations=[])
 for rev in (1,2):
  cs,info=build(rev,q);out['generations'].append(info)
  print('Independent populated original',rev,len(cs),sum(len(c[3])for c in cs),sum(x['acceptedIds']for x in info['results']),sum(x['populatedInputs']for x in info['results']),flush=True)
 print('Original populated table',m,flush=True);f=H/'POPULATED-ORACLE.json';text=json.dumps(out,indent=2)+'\n'
 if o.check:assert f.read_text()==text
 else:f.write_text(text)
