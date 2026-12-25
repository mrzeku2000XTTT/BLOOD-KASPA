"""Independent exact canonical original archive, scalable bounded root/shape oracle."""
from pathlib import Path
import hashlib,json,runpy,sys,re,inspect,collections
H=Path(__file__).resolve().parent;P=H.parent
N=2054
sha=lambda b:hashlib.sha256(b).digest()
le=lambda i:i.to_bytes(8,'little')
rv=lambda v:le(len(v))+b''.join(le(i)for i in v)
arr=lambda a:'['+','.join(map(str,a))+']'
def bits(n):
 while n:
  y=n&-n;n^=y;yield y.bit_length()-1
def oracle(ids,own,parents,k):
 # Independent exhaustive anticone cardinalities, not inherited counts or
 # native selected-context lists. Bitset arithmetic avoids huge Python sets.
 past=[];future=[0]*len(ids)
 for row,ps in enumerate(parents):
  v=1<<row
  for p in ps:v|=past[p]
  past.append(v)
  for p in bits(v):future[p]|=1<<row
 rows=[(len(ids),[],[],0,0)]
 for i in range(1,len(ids)):
  sp=max(parents[i],key=lambda j:(rows[j][4],ids[j]))
  before=past[i]^(1<<i)
  assert all((before&~(past[x]|future[x])).bit_count()<=k for x in bits(before))
  merge=[sp]+sorted(bits(before&~past[sp]),key=lambda j:(rows[j][4],ids[j]))
  rows.append((sp,merge,[],before.bit_count(),sum(own[x]for x in bits(before))))
 return rows
class Mask:
 def __init__(self,v):self.v=v
 def __contains__(self,x):return bool((self.v>>x)&1)
def masks(parents):
 out=[Mask(1)]
 for row,ps in enumerate(parents[1:],1):
  v=1<<row
  for p in ps:v|=out[p].v
  out.append(Mask(v))
 return out
p=P/'archive-context-windows/generate.py';s=p.read_text().split('stats=dict')[0]
assert s.count('range(321)')==1
s=s.replace('range(321)',f'range({N+1})')
s=s.replace('colors=dag_env["oracle"](ids,own,parents,20)','colors=oracle(ids,own,parents,20)')
s=s.replace('past=[{0}]\nfor i,ps in enumerate(parents[1:],1):past.append({i}.union(*(past[p] for p in ps)))','past=masks(parents)')
# Derive exact pruning point and sample from independently enumerated selected
# chain epoch crossings; not native incremental sample-and-point function.
s=s.replace('C=[]\nfor i in range(1,len(H)):', 'epochs=[[0]];points=[0];samples=[0]\nC=[]\nfor i in range(1,len(H)):')
s=s.replace('assert h["pruningPoint"]==H[0]["hash"]','''ep=epochs[sp].copy();sample=ep[-1];self_sample=score//200>H[sp]["blueScore"]//200
    for step,q0 in enumerate(reversed(ep),1):
        if q0==0 or score-H[q0]["blueScore"]>=450 or (self_sample and step==3) or q0==points[sp]:
            point=q0;break
    if self_sample:ep.append(i)
    epochs.append(ep);points.append(point);samples.append(sample)
    assert h["pruningPoint"]==H[point]["hash"]''')
g={'__file__':str(p),'oracle':oracle,'masks':masks};exec(compile(s,str(p),'exec'),g)
C,B,headers,ids,source,points,samples=(g[k]for k in('C','data','H','ids','source','points','samples'))
assert len(C)==N
changes=[];prior_points=[0]
for row in range(1,N+1):
 if points[row]!=points[row-1]:
  old=points[row-1];point=points[row];prior_points.append(point);changes.append(dict(row=row,selected=C[row-1]['window']['selected'],old=old,point=point,history=list(prior_points)))
  assert points[C[row-1]['window']['selected']]==old
assert [(x['row'],x['point'])for x in changes]==[(657,206),(855,402),(1052,602),(1252,802),(1452,1003),(1652,1202),(1855,1403),(2054,1601)]
print('independent canonical header context and pruning',len(C)+1,changes,flush=True)
# Reuse independent full cryptographic replay, but don't hold a duplicate
# full-state list for every step. Keep only actual chosen captures.
q=runpy.run_path(str(P/'historical-transaction-replay-later/generate_vectors.py'),run_name='independent_full_oracle')
replay=inspect.getsource(q['replay']);assert replay.count('rows=list(state.values()),coinbase_add=cb')==1
scope=q['replay'].__globals__.copy();exec(compile(replay.replace('rows=list(state.values()),coinbase_add=cb','coinbase_add=cb'),'<independent bounded retained witness>','exec'),scope)
keep={316,402,602,641,645,657,855,1052,N}
for x in changes:keep.add(x['row']);keep.add(x['point'])
steps,states,order,stats=scope['replay']('Custom450',B,N,321,keep,None)
assert set(steps)==set(range(321,N+1)) and stats['declined_source_evaluations']==0
# Exact native roster. Source genesis pin is canonical domain and ordered
# header bytes with independent SHA-256. No copied header authority.
raw0=g['env']['hbytes'](headers[0])
pin=sha(b'KBPFAU01'+le(N+1)+ids[0]+le(len(raw0))+raw0+b''.join(x['id']+le(len(x['header_preimage']))+x['header_preimage']for x in source))
roster=['namespace kaspa.scalable_transactions','priv fn expected_hash(c:Corpus,row:u64)->Option<[u8;32]>{',' if c!=Corpus.Custom450{return .None}']
for i in range(316,N+1):roster.append(f' if row=={i}{{return .Some({arr(ids[i])})}}')
roster+=[' .None','}','priv fn expected_merges(c:Corpus,selected:u64,child:u64)->Option<Vec<u64>>{',' if c!=Corpus.Custom450{return .None}']
for i in range(321,N+1):
 r=steps[i];assert r['merges']==C[i-1]['window']['ordered_mergeset'];roster.append(f' if selected=={r["selected"]}&&child=={i}{{return .Some({arr(r["merges"][1:])})}}')
roster+=[' .None','}'];roster='\n'.join(roster)+'\n'
# Split fixed IDs into small chunks rather than a huge one expression.
parts=['namespace kaspa.scalable_context']
for start in range(0,N,64):
 parts.append(f'priv fn known_chunk{start//64}()->Vec<Vec<u8>>{{['+','.join(arr(x)for x in ids[start+1:min(N,start+64)+1])+']}')
parts.append('priv fn archive_hashes()->Vec<Vec<u8>>{let out:Vec<Vec<u8>>=[];'+''.join(f'for v in known_chunk{i}(){{out.push(v.clone())}};'for i in range((N+63)//64))+'out}')
parts.append(f'priv fn expected_source_pin(n:u64)->Option<Vec<u8>>{{if n=={N}{{return .Some({arr(pin)})}};if n==1{{return .Some({arr(sha(b"KBPFAU01"+le(2)+ids[0]+le(len(raw0))+raw0+source[0]["id"]+le(len(source[0]["header_preimage"]))+source[0]["header_preimage"]))})}};.None}}')
ids_source='\n'.join(parts)+'\n'
fd=[];cd=[];frames=[]
for i in range(321,N+1):
 r=steps[i];c=C[i-1];h=headers[i];w=c['window'];assert r['root'].hex()==h['utxoCommitment'] and r['declined']==0
 d=ids[i]+le(i)+le(r['selected'])+rv(r['merges'])+r['root']+bytes.fromhex(h['acceptedIdMerkleRoot'])+le(r['row_count'])+le(r['accepted'])+le(r['declined'])+le(len(r['own']))+le(r['fees'])+b''.join(le(x)for x in r['masses'])
 fd.append(sha(d));cd.append(sha(ids[i]+le(i)+le(c['bits'])+le(w['daa_score'])+le(w['pmt'])+rv(w['difficulty_samples'])+rv(w['pmt_samples'])+le(c['block_level'])+c['evaluated_pow_le']))
 frames.append(dict(row=i,id=ids[i].hex(),selected=r['selected'],merges=r['merges'],root=r['root'].hex(),sequence=h['acceptedIdMerkleRoot'],count=r['row_count'],accepted=r['accepted'],declined=r['declined'],own=len(r['own']),fees=r['fees'],masses=r['masses'],bits=c['bits'],daa=w['daa_score'],pmt=w['pmt'],daa_samples=w['difficulty_samples'],pmt_samples=w['pmt_samples'],level=c['block_level']))
state_receipts={}
for row,v in states.items():
 raw=sorted((q['rb'](r)for r in v),key=lambda b:b[:36]);d=sha(le(len(raw))+b''.join(le(len(x))+x for x in raw));state_receipts[str(row)]=dict(count=len(v),root=headers[row]['utxoCommitment'],state_digest=d.hex())
prior=json.loads((P/'archive-continuous-pruning-later/source-receipt.json').read_text())
assert sha(b''.join(fd[:732])).hex()==prior['frame_digest'] and sha(b''.join(cd[:732])).hex()==prior['context_digest']
assert all(state_receipts[k]==v for k,v in prior['states'].items())
for x in changes:
 r=x['row'];x.update(id=ids[r].hex(),sequence=headers[r]['acceptedIdMerkleRoot'],state=state_receipts[str(r)],point_id=ids[x['point']].hex(),point_sequence=headers[x['point']]['acceptedIdMerkleRoot'],point_state=state_receipts[str(x['point'])])
# An immutable proof needn't retain every large state. Compute exact last
# selected use and expected live resource peak from independent topology.
last=[0]*(N+1)
for i in range(1,N+1):last[C[i-1]['window']['selected']]=i
retained=sorted(keep-{316,206});max_live=0;live=set([316]);branch=set(x for x in range(321)if last[x]>320);max_branch=len(branch)
for row in range(321,N+1):
 sp=C[row-1]['window']['selected'];assert sp in live and sp in branch
 if last[row]>row or row in keep:live.add(row)
 if last[row]>row:branch.add(row)
 if last[sp]==row:
  if sp not in keep:live.remove(sp)
  branch.remove(sp)
 max_live=max(max_live,len(live));max_branch=max(max_branch,len(branch))
print('independent root replay',stats,'peak retained',max_live,'peak branch',max_branch,flush=True)
receipt=dict(scope='Exact original Custom450 archive skip-PoW scalable retained-state continuation',source_rows=N,source_pin=pin.hex(),original_source_sha256=sha(g['P'].read_bytes()).hex(),frame_digest=sha(b''.join(fd)).hex(),context_digest=sha(b''.join(cd)).hex(),prior_frame_digest=prior['frame_digest'],prior_context_digest=prior['context_digest'],states=state_receipts,changes=changes,stats=stats,retained=retained,max_retained=max_live,max_branches=max_branch,frames=frames,
 later_own=sum(f['own']for f in frames if f['row']>1052),later_accepted=sum(f['accepted']for f in frames if f['row']>1052),later_nonzero_mass_own=sum(r['own'][0]['storage']>0 for i,r in steps.items()if i>1052))
files={'archive_roster.blood':roster,'archive_ids.blood':ids_source,'source-receipt.json':json.dumps(receipt,indent=2)+'\n'}
for n,text in files.items():
 dest=H/n
 if '--check'in sys.argv:assert dest.read_text()==text,n
 else:dest.write_text(text)
if '--fixture' in sys.argv:
 dest=Path(sys.argv[sys.argv.index('--fixture')+1]);parts=['namespace kaspa.archive_scalable']
 for i,x in enumerate(source,1):
  parts.append(f'fn src{i}()->kaspa.archive_context.SourceBlock{{kaspa.archive_context.SourceBlock{{id:bytes({arr(x["id"])}),header_preimage:unhex(b"{x["header_preimage"].hex()}"),body_wire:unhex(b"{x["body_wire"].hex()}")}}}}')
 dest.write_text('\n'.join(parts)+'\n')
print('exact original full digests',receipt['frame_digest'],receipt['context_digest'],'changes',changes,flush=True)
