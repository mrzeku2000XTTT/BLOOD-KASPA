#!/usr/bin/env python3
"""Independent original accepted-source ordered ID oracle from pinned public
archive/body IDs and existing exact verified source acceptance receipts."""
from pathlib import Path
import runpy,json,hashlib,sys
H=Path(__file__).resolve().parent;P=H.parent;sys.dont_write_bytecode=True
range_ref=runpy.run_path(str(P/'archive-dynamic-joint-rpc-range/rpc_oracle.py'),run_name='original_bounded_range_reference')
proto,roundtrip,topology,chain_from=(range_ref[x]for x in ('proto','roundtrip','topology','chain_from'))
body=runpy.run_path(str(P/'block-body-validation/generate.py'),run_name='independent_original_txid')
sha=lambda raw:hashlib.sha256(raw).hexdigest();le=lambda n:int(n).to_bytes(8,'little')
BUDGET=640
def table():
 g=topology();blocks=g['blocks'];ids=g['ids'];txids=[[body['txid'](t).hex()for t in b['transactions']]for b in blocks]
 full=[[body['blake'](body['full'](t),b'TransactionHash').hex()for t in b['transactions']]for b in blocks]
 src={}
 for f in ('historical-transaction-replay-extended','historical-transaction-replay-later'):
  p=P/f/'source-receipt.json'
  if not p.exists():
   import subprocess;subprocess.run([sys.executable,str(P/f/'materialize.py')],check=True,timeout=600)
  expected='b1c75eaf914e8d3078ea53e3a6b0380086064689cf6168fcf32e21831d90601a' if f=='historical-transaction-replay-extended' else '4e9fe9cb463c31e93ad651c150f523a7cdb58bc8c0aab03aa3165b121b6a2bec';assert sha(p.read_bytes())==expected
  steps=json.loads(p.read_text())['Custom450']['steps'];src.update({int(k):v for k,v in steps.items()})
 records=[];pre=b'KBACRPC1'+le(320);accepted=0;groups_total=0;empty=0
 for i in range(1,321):
  m=g['merges'][i];assert m and m[0]==g['selected'][i];groups=[]
  rec=src.get(i)if i>=213 else None
  if i>=213:assert rec and rec['declined']==0 and [a['row']for a in rec['sources']]==m
  for k,sr in enumerate(m):
   a=[dict(ordinal=0,id=txids[sr][0])]if k==0 else []
   if rec:
    x=rec['sources'][k];assert x['id']==ids[sr] and not x['declined']
    assert [e['ordinal']for e in x['accepted']]==list(range(1,len(txids[sr])))
    for e in x['accepted']:
     j=e['ordinal'];assert e['row']==sr and e['id']==txids[sr][j] and e['full_hash']==full[sr][j];a.append(dict(ordinal=j,id=e['id']))
   else:assert len(txids[sr])==1
   groups.append(dict(sourceRow=sr,sourceId=ids[sr],entries=a));groups_total+=1;accepted+=len(a);empty+=not a
  flat=[x['id']for s in groups for x in s['entries']];assert len(flat)==len(set(flat));assert flat and flat[0]==txids[m[0]][0]
  assert len(flat)==(rec['accepted']+1 if rec else 1)
  pre+=le(i)+bytes.fromhex(ids[i])+le(len(groups))
  for s in groups:
   pre+=bytes.fromhex(s['sourceId'])+le(len(s['entries']))
   for e in s['entries']:pre+=le(e['ordinal'])+bytes.fromhex(e['id'])
  records.append(dict(row=i,id=ids[i],sources=groups,flatAccepted=flat,sourceGroups=len(groups),acceptedCount=len(flat)))
 return g,dict(scope='actual original accepted-state/sequence replay and per-source IDs, skip-PoW archive only',rows=320,sourceGroups=groups_total,acceptedIds=accepted,emptySourceGroups=empty,acceptanceTablePin=sha(pre),records=records)
def diff(g,t,tip,start,confirm,include):
 active=chain_from(g['selected'],tip);p=chain_from(g['selected'],start);n=0
 while n<min(len(p),len(active))and p[n]==active[n]:n+=1
 assert n;common=p[n-1];rm=p[n:][::-1];ad=active[n:n+BUDGET]
 if confirm:
  sink=g['blocks'][tip]['header']['blueScore']
  while ad and max(sink-g['blocks'][ad[-1]]['header']['blueScore'],0)<=confirm:ad.pop()
 accepted=[];merged=0;kept=[]
 if include:
  for row in ad:
   r=t['records'][row-1];merged+=r['sourceGroups']
   if merged>BUDGET:break
   accepted.append(dict(acceptingBlockHash=r['id'],acceptedTransactionIds=r['flatAccepted']));kept.append(row)
  ad=kept
 return dict(start=start,common=common,removedRows=rm,addedRows=ad,removed=[g['ids'][x]for x in rm],added=[g['ids'][x]for x in ad],accepted=accepted,sourceGroups=sum(t['records'][x-1]['sourceGroups']for x in ad)if include else 0,acceptedIds=sum(len(x['acceptedTransactionIds'])for x in accepted),historicalMinScoreDistance=confirm,includeAccepted=include)
def request(g,n,start,confirm,include):
 h='ff'*32 if start is None else g['ids'][start];c='' if confirm is None else f'minConfirmationCount:{confirm}'
 return proto('KaspadRequest',f'id:{n} getVirtualChainFromBlockRequest {{startHash:"{h}" includeAcceptedTransactionIds:{str(include).lower()} {c}}}')
def response(n,d):
 f=' '.join(f'removedChainBlockHashes:"{x}"'for x in d['removed'])+' '+' '.join(f'addedChainBlockHashes:"{x}"'for x in d['added'])
 for a in d['accepted']:f+=f' acceptedTransactionIds {{acceptingBlockHash:"{a["acceptingBlockHash"]}" '+ ' '.join(f'acceptedTransactionIds:"{x}"'for x in a['acceptedTransactionIds'])+' }'
 return proto('KaspadResponse',f'id:{n} getVirtualChainFromBlockResponse {{ {f} }}')
def build(rev,prepared=None):
 g,t=prepared or table();j=json.loads((P/'archive-dynamic-joint-replay/oracle.json').read_text())['generations'][rev];tip=j['row'];base='/blood.archive.v1.ChainArchive/MessageStream_';path=base+j['jointGeneration'];cases=[];info=[]
 def query(name,values):
  req=[];ans=[]
  for n,(start,confirm,include) in enumerate(values,1):
   req.append(request(g,n,start,confirm,include))
   if start is None:
    ans.append(proto('KaspadResponse',f'id:{n} getVirtualChainFromBlockResponse {{error {{message:"block not found in bounded archive"}}}}'));continue
   d=diff(g,t,tip,start,confirm,include);d.update(case=name,requestId=n);info.append(d);ans.append(response(n,d))
  return name,req,0,ans,path
 if rev==1:
  cases.append(query('all-accepted-original-chain',[(0,None,True),(211,None,True)]))
  cases.append(query('fork-and-sibling',[(256,None,True),(319,None,True),(320,None,True)]))
  cases.append(query('historical-score-filter',[(211,0,True),(211,5,True),(0,320,True),(211,5,False)]))
  cases.append(query('unknown-archive',[(None,None,True)]))
  good=cases[0][1][0];cases.extend([('malformed-after-valid',[good,b'\xaa'],3,[],path),('wrong-generation',[good],12,[],base+'ff'*32),('current-notify-refused',[proto('KaspadRequest','id:1 notifyVirtualChainChangedRequest {}')],12,[],path)])
  assert len(cases)==7
 else:
  cases.append(query('inverse-accepted-chain',[(0,None,True),(320,None,True),(319,None,True)]))
  cases.append(query('inverse-sibling-score-filter',[(207,None,True),(0,5,True),(211,None,True),(0,5,False)]))
  good=cases[0][1][0];old=json.loads((P/'archive-dynamic-joint-replay/oracle.json').read_text())['generations'][1]['jointGeneration']
  cases.extend([('old-high-generation',[good],12,[],base+old),('current-official-route',[good],12,[],'/protowire.RPC/MessageStream'),('malformed-hash',[proto('KaspadRequest','id:1 getVirtualChainFromBlockRequest {startHash:"bad"}')],3,[],path)])
  assert len(cases)==5
 return cases,dict(revision=rev,tip=tip,joint=j['jointGeneration'],pathResults=info)
def cases(rev):return build(rev)[0]
if __name__=='__main__':
 import argparse
 a=argparse.ArgumentParser();a.add_argument('--check',action='store_true');o=a.parse_args();g,t=table();rs=[]
 for rev in (1,2):
  c,info=build(rev,(g,t));rs.append(info)
  for name,req,code,ans,path in c:
   for b in ans:roundtrip('KaspadResponse',b)
  print('Independent accepted RPC',rev,len(c),sum(len(x[3])for x in c),'accepted root-path',[(x['case'],x['start'],len(x['removed']),len(x['added']),x['acceptedIds'])for x in info['pathResults']],flush=True)
 t['rpc']=rs;p=H/'ACCEPTANCE-ORACLE.json';text=json.dumps(t,indent=2)+'\n'
 if o.check:assert p.read_text()==text
 else:p.write_text(text)
 print('Independent actual archive accepted table',t['rows'],t['sourceGroups'],t['acceptedIds'],t['emptySourceGroups'],t['acceptanceTablePin'],flush=True)
