#!/usr/bin/env python3
"""Actual original body-root and selected-path reference, no Blood output."""
from pathlib import Path
import sys,runpy,json,hashlib,struct,argparse
D=Path(__file__).resolve().parent;P=D.parent;sys.dont_write_bytecode=True
sha=lambda x:hashlib.sha256(x).hexdigest()
le=lambda n:struct.pack('<Q',n)
nums=lambda a:le(len(a))+b''.join(le(v)for v in a)
hx=bytes.fromhex
def build():
 expected={
  P/'archive-contextual-depth-pruning/generate.py':'26e524e187a78763c30af23bae02677e930940fc6091505fd5bfba6b1e78a14a',
  P/'archive-history-bridge/generate.py':'74fa4f5bc75e600053d108538c597cf3675253b1cc07807fff90d087825b1205',
  P.parent/'consensus/src/pipeline/virtual_processor/processor.rs':'dbee4f3fcb30c0ed9f4bc27db3c208f6233bf4493e8e7e51a4de7d069e22c5bb',
  P.parent/'consensus/src/processes/traversal_manager.rs':'f7aa688f5e1dfe13200656849754dfbf05dd4c5fe5502b9f78acf84fe61f21ae',
 }
 for source,pin in expected.items():assert sha(source.read_bytes())==pin,source
 # Prior independent complete source and exact typed UTXO receipt helpers.
 old=sys.argv;sys.argv=[str(P/'archive-contextual-depth-pruning/generate.py'),'--check']
 try:x=runpy.run_path(sys.argv[0],run_name='actual_virtual_depth_source')
 finally:sys.argv=old
 p=P/'archive-history-bridge/generate.py';q={'__file__':str(p)}
 exec(compile(p.read_text().split('\nrows=(0,211')[0],str(p),'exec'),q)
 r=x['rows'];anc=x['ancestor'];chain=x['chain'];headers=x['headers'];N=x['N'];point=206;high=320
 states=q['states'];assert sorted(states)==[0,*range(211,321)]
 assert r[point]['score']==204 and high+1<r[point]['score']+200
 v=b'KBAVIR01'+hx(x['PIN'])+hx(x['report']['digest'])+le(point)+le(high)
 prior=point;selected=q['selected'](prior);tips=[];records=[];reorg=changes=unchanged=fallback=filtered=0
 for i in range(high+1):
  tips=[t for t in tips if t not in r[i]['direct']]+[i]
  # Independent direct childless structural frontier oracle.
  parents={p for z in r[:i+1]for p in z['direct']}
  expect_tips=[j for j in range(i+1)if j not in parents]
  assert tips==expect_tips
  if i<211:continue
  frontier=[t for t in tips if anc(point,t)];eligible=frontier[:];filtered+=len(tips)-len(eligible)
  pop=[]
  while frontier:
   b=max(frontier,key=lambda j:(r[j]['work'],r[j]['id']));frontier.remove(b);pop.append(b)
   if chain(point,b):
    assert b in states;break
   for p0 in r[b]['direct']:
    if anc(point,p0) and not any(anc(p0,t)for t in frontier):frontier.append(p0)
  else:raise AssertionError('no archived state')
  # Independently, enumerate *all* ancestors of eligible tips, and choose
  # maximum proof-backed state on point selected-chain. No heap expansion.
  options=[j for j in range(i+1)if j in states and chain(point,j)and any(anc(j,t)for t in eligible)]
  assert b==max(options,key=lambda j:(r[j]['work'],r[j]['id']))
  new=q['selected'](b);common_len=0
  while common_len<min(len(selected),len(new)) and selected[common_len]==new[common_len]:common_len+=1
  assert common_len and point in selected[:common_len]
  common=selected[common_len-1];removed=selected[common_len:][::-1];added=new[common_len:]
  rest=sorted(frontier,key=lambda j:(r[j]['work'],r[j]['id']),reverse=True)
  assert x['depth'](r[b]['selected'],r[b]['score'],point,128)==N
  if len(pop)>1:fallback+=1
  if removed:reorg+=1
  if prior!=b:changes+=1
  else:unchanged+=1
  z=headers[b];root=z['utxoCommitment'];seq=z['acceptedIdMerkleRoot'];count=len(states[b])
  assert headers[b]['hash']==r[b]['id']
  v+=le(i)+le(prior)+le(b)+le(common)+nums(tips)+nums(eligible)+nums(pop)+nums(rest)+nums(removed)+nums(added)+hx(root)+hx(seq)+le(count)
  records.append(dict(prefix=i,prior=prior,sink=b,common=common,tips=tips[:],eligible=eligible,popped=pop,remaining=rest,removed=removed,added=added,root=root,sequence=seq,count=count))
  prior=b;selected=new
 assert prior==320
 actual_range=json.load(open(P/'archive-ibd-witness-loopback/FIXTURES.json'))['header_body_order']
 local_only=[dict(prefix=z['prefix'],sink=z['sink'])for z in records if z['sink'] not in actual_range]
 assert local_only==[dict(prefix=319,sink=319)] and not anc(319,high)
 largest=max(records,key=lambda item:len(item['removed']));assert (largest['prior'],largest['sink'])==(256,257)
 diff=q['diff'](256,257)
 reverse=q['diff'](257,256)
 assert diff['remove']==26 and diff['add']==29 and reverse['remove']==29 and reverse['add']==26
 out=dict(scope='actual archived prefix/body-state evidence and Rust sink/path reference, not observed node virtual database',source=x['PIN'],original_context=x['report']['digest'],point=point,high=high,point_score=r[point]['score'],max_virtual_blue_score=high+1,finality_point=point,reason='full retained prefix score upper bound < point blue score + finality200',digest=sha(v),prefixes=len(records),reorgs=reorg,changes=changes,unchanged=unchanged,finality_fallbacks=fallback,filtered_tip_observations=filtered,local_complement_sink_prefixes=local_only,largest_reorg=largest,forward_diff=diff,reverse_diff=reverse,records=records)
 return out
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--check',action='store_true');o=a.parse_args();out=build()
 d=json.dumps(out,indent=2,sort_keys=True)+'\n';p=D/'virtual-source-receipt.json'
 if o.check:assert p.read_text()==d
 else:p.write_text(d)
 print({k:v for k,v in out.items()if k!='records'},flush=True)
