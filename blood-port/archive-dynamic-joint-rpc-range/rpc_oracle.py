#!/usr/bin/env python3
"""Independent pinned original source graph / Rust GetBlocks range oracle.
Archive tips define this bounded view, not actual current virtual parents."""
from pathlib import Path
import runpy,json,sys
H=Path(__file__).resolve().parent;P=H.parent;sys.dont_write_bytecode=True
prior=runpy.run_path(str(P/'archive-dynamic-joint-rpc-body/rpc_oracle.py'),run_name='prior_exact_body_rpc_oracle')
proto,roundtrip,source,tx_text=(prior[x]for x in ('proto','roundtrip','source','tx_text'))
BUDGET=65
def topology():
 g=source();assert g['conf']['skip_proof_of_work'] and g['conf']['blockrate']['mergeset_size_limit']==64;blocks=g['blocks'];ids=[b['header']['hash']for b in blocks];idx={h:i for i,h in enumerate(ids)}
 work=[int(b['header']['blueWork'],16)for b in blocks];parents=[];past=[];selected=[];merges=[]
 for i,b in enumerate(blocks):
  h=b['header'];ps=[idx[x]for x in h['parentsByLevel'][0]]if h['parentsByLevel']else[];assert all(x<i for x in ps)
  p={i}
  for j in ps:p|=past[j]
  parents.append(ps);past.append(p);s=ps[0]if ps else None;selected.append(s)
  m=[s]+sorted(p-{i}-past[s],key=lambda k:(work[k],bytes.fromhex(ids[k])))if ps else[]
  assert len(m)<=64;merges.append(m);assert g['selected'](i)==chain_from(selected,i)
 # Cross-check independently reconstructed exact merge ordering for every
 # original non-genesis row against previously verified source contexts.
 frames=json.loads((P/'archive-context-windows/source-receipt.json').read_text())['frames'];assert len(frames)==320
 for f in frames:
  i=f['row'];w=f['window'];assert 1<=i<=320 and w['selected']==selected[i] and w['ordered_mergeset']==merges[i]
 return dict(blocks=blocks,ids=ids,idx=idx,work=work,parents=parents,past=past,selected=selected,merges=merges)
def chain_from(sp,i):
 out=[i]
 while i:i=sp[i];out.append(i)
 return out[::-1]
def graph(g,tip):
 ids,work,parents,past,sp=(g[k]for k in ('ids','work','parents','past','selected'))
 chain=chain_from(sp,tip);tips=set(range(tip+1))-{j for i in range(tip+1)for j in parents[i]}
 tips=sorted(tips,key=lambda k:(work[k],bytes.fromhex(ids[k])),reverse=True);assert tips[0]==tip
 # Rust traversal_manager::antipast_traversal(queue tips, anticone_only)
 from collections import deque
 q=deque(tips);seen=set(tips);anticone=[]
 while q:
  x=q.popleft()
  if x in past[tip]:continue
  if tip not in past[x]:anticone.append(x)
  for p in parents[x]:
   if p not in seen:seen.add(p);q.append(p)
 assert set(anticone)==set(range(tip+1))-past[tip]
 return dict(tip=tip,chain=chain,tips=tips,anticone=anticone)
def page(g,view,low):
 chain,tip,a=(view[k]for k in ('chain','tip','anticone'));assert 0<=low<=tip
 # Pinned sync/mod.rs: common selected chain, original low filter,
 # exact unfiltered mergeset size granularity, highest reached explicit.
 prev=next(i for i in reversed(chain_from(g['selected'],low))if i in chain);high=prev;v=[]
 for i in chain[chain.index(prev)+1:]:
  ms=g['merges'][i]
  if len(v)+len(ms)>BUDGET:break
  v.extend(x for x in ms if x not in g['past'][low]);high=i
 if high!=prev:v.append(high)
 r=[low]+v;tail=[x for x in a if x not in set(r)]if high==tip else[]
 r+=tail;assert len(set(r))==len(r);assert len(r)<=BUDGET+2+len(a)
 return dict(low=low,highest=high,terminal=high==tip,rows=r,tail=tail,lowHash=g['ids'][low],highestHash=g['ids'][high],hashes=[g['ids'][x]for x in r])
def get_request(n,low_hash,blocks,tx):
 h='' if low_hash is None else f'lowHash:"{low_hash}" '
 return proto('KaspadRequest',f'id:{n} getBlocksRequest {{ {h} includeBlocks:{str(blocks).lower()} includeTransactions:{str(tx).lower()} }}')
def block_text(b,tx):
 h=b['header'];f=[]
 for k in ('version','timestamp','bits','nonce','daaScore','blueScore'):f.append(f'{k}:{h[k]}')
 for k in ('hashMerkleRoot','acceptedIdMerkleRoot','utxoCommitment','pruningPoint','hash'):f.append(f'{k}:"{h[k]}"')
 f.append(f'blueWork:"{int(h["blueWork"],16):x}"')
 for level in h['parentsByLevel']:f.append('parents { '+' '.join(f'parentHashes:"{x}"'for x in level)+' }')
 return 'blocks { header { '+' '.join(f)+' } '+(' '.join(tx_text(t)for t in b['transactions'])if tx else '')+' }'
def response(g,n,p,blocks,tx):
 f=' '.join(f'blockHashes:"{x}"'for x in p['hashes'])
 if blocks:f+=' '+' '.join(block_text(g['blocks'][i],tx)for i in p['rows'])
 return proto('KaspadResponse',f'id:{n} getBlocksResponse {{ {f} }}')
def error(n,msg):return proto('KaspadResponse',f'id:{n} getBlocksResponse {{ error {{message:"{msg}"}} }}')
def build(rev):
 g=topology();j=json.loads((P/'archive-dynamic-joint-replay/oracle.json').read_text())['generations'][rev];tip=j['row'];v=graph(g,tip);assert [g['ids'][x]for x in v['chain']]==j['selectedIDs']
 path='/blood.archive.v1.ChainArchive/MessageStream_'+j['jointGeneration'];base='/blood.archive.v1.ChainArchive/MessageStream_'
 pages=[];tests=[];lo=0;allrows=[]
 flags=[(False,False),(True,False),(True,True),(False,False),(True,True)]if rev==1 else[(False,False),(False,False),(False,False),(True,True)]
 for k,(blocks,tx)in enumerate(flags):
  p=page(g,v,lo);req=get_request(1,None if k==0 else p['lowHash'],blocks,tx);ans=response(g,1,p,blocks,tx);name=f'page-{k+1:02d}'
  pages.append(dict(name=name,includeBlocks=blocks,includeTransactions=tx,**p,transactionCount=sum(len(g['blocks'][x]['transactions'])for x in p['rows'])if tx else 0))
  tests.append((name,[req],0,[ans],path));allrows.extend(p['rows']if k==0 else p['rows'][1:]);lo=p['highest']
  assert p['terminal']==(k==len(flags)-1)
 assert len(set(allrows))==tip+1 and len(allrows)==tip+1 and sorted(allrows)==list(range(tip+1))
 extra=[]
 def extra_page(name,low,blocks,tx):
  p=page(g,v,low);extra.append(dict(name=name,includeBlocks=blocks,includeTransactions=tx,**p,transactionCount=sum(len(g['blocks'][x]['transactions'])for x in p['rows'])if tx else 0));return name,[get_request(1,p['lowHash'],blocks,tx)],0,[response(g,1,p,blocks,tx)],path
 if rev==1:
  tests.extend([extra_page('sibling-319-body',319,True,True),extra_page('sink-320-hashes',320,False,False)])
  q=[get_request(1,'ff'*32,True,True),get_request(2,None,False,True)];a=[error(1,'block not found in bounded archive'),error(2,'If includeTransactions is set, then includeBlockVerboseData must be set as well.')]
  good=tests[0][1][0]
  tests.extend([('range-explicit-errors',q,0,a,path),('wrong-generation',[good],12,[],base+'ff'*32),('malformed-after-valid',[good,b'\xaa'],3,[],path),('current-official-path',[good],12,[],'/protowire.RPC/MessageStream')]);assert len(tests)==11
 else:
  tests.append(extra_page('sibling-207-headers',207,True,False));p=page(g,v,211);extra.append(dict(name='sink-211-hashes',includeBlocks=False,includeTransactions=False,**p,transactionCount=0))
  tests.append(('coverage-and-sink',[get_request(1,g['ids'][320],True,True),get_request(2,g['ids'][211],False,False)],0,[error(1,'low block outside active archival coverage'),response(g,2,p,False,False)],path))
  old=json.loads((P/'archive-dynamic-joint-replay/oracle.json').read_text())['generations'][1]['jointGeneration'];good=tests[0][1][0]
  tests.extend([('old-high-generation',[good],12,[],base+old),('current-official-path-inverse',[good],12,[],'/protowire.RPC/MessageStream')]);assert len(tests)==8
 info=dict(revision=rev,tip=tip,tipHash=g['ids'][tip],coverageRows=tip+1,coverageTips=v['tips'],anticone=v['anticone'],jointGeneration=j['jointGeneration'],budget=BUDGET,pages=pages,extra=extra,hashCoverageExact=True,actualCurrentVirtualParents=False)
 return tests,info
def cases(rev):return build(rev)[0]
def manifest():return dict(scope='complete bounded original skip-PoW archival prefix and explicit sorted tip coverage only',generations=[build(i)[1]for i in (1,2)],max_merge_set=64,max_between_budget=65,source_context_rows_crosschecked=320)
if __name__=='__main__':
 import argparse
 a=argparse.ArgumentParser();a.add_argument('--check',action='store_true');o=a.parse_args();tests=[];infos=[]
 for rev in (1,2):
  c,i=build(rev);infos.append(i)
  for name,req,code,ans,path in c:
   for b in ans:roundtrip('KaspadResponse',b)
  print('Independent official GetBlocks responses',rev,len(c),sum(len(x[3])for x in c),'page sizes',[len(p['rows'])for p in i['pages']],'coverage',i['coverageRows'],'tips',i['coverageTips'],'anticone',i['anticone'],flush=True)
 d=dict(scope='complete bounded original skip-PoW archival prefix and explicit sorted tip coverage only',generations=infos,max_merge_set=64,max_between_budget=65,source_context_rows_crosschecked=320)
 f=H/'RANGE-ORACLE.json';text=json.dumps(d,indent=2)+'\n'
 if o.check:assert f.read_text()==text
 else:f.write_text(text)
