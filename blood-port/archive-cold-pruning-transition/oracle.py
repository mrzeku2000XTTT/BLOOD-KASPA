"""Independent sample-link history and exact archive transition oracle."""
from pathlib import Path
import json,gzip,hashlib
def generate(source,out):
 p=source/'testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz'
 assert hashlib.sha256(p.read_bytes()).hexdigest()=='b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970'
 with gzip.open(p,'rt')as f:
  assert json.loads(next(f))['skip_proof_of_work'];h=[json.loads(next(f))['header']for _ in range(680)]
 ix={x['hash']:i for i,x in enumerate(h)};parents=[-1]+[ix[x['parentsByLevel'][0][0]]for x in h[1:]]
 scores=[x['blueScore']for x in h];points=[0]+[ix[x['pruningPoint']]for x in h[1:]];samples=[0]
 for i in range(1,len(h)):
  p=parents[i];s=samples[p];samples.append(p if p and scores[p]//200>scores[s]//200 else s)
 def lineage(point):
  rev=[point]
  while point:point=samples[point];rev.append(point)
  return rev[::-1]
 def selected(tip):
  rows=[]
  while tip>=0:rows.append(tip);tip=parents[tip]
  return rows[::-1]
 cases=[]
 for active in (657,660):
  chain=selected(active);current=points[active];assert current==206
  # Every input is a genuinely archived identity (including the actual
  # same-score sibling, non-sample age ceiling, and future header).
  requests=[(0,[0],[0,206]),(206,[0,206],[0,206]),(402,[],[]),(602,[],[]),
   (211,[],[]),(205,[],[]),(0,[],[0,206]),(0,[0],[0]),(0,[0],[0,211]),
   (206,[0,206],[0,205]),(0,[0],[206,0]),(206,[0,206,206],[0,206]),
   (402,[0,206,402],[0,206,402]),(active+1,[],[]),(0,[0],[0,active+1]),(0,[206],[0,206]),(206,[0,206],[206])]
  assert 205 not in chain and 211 in chain and scores[205]==scores[206] and not scores[211]//200>scores[parents[211]]//200
  for old,oh,nh in requests:
   d=dict(active=active,old=old,old_history=oh,new_history=nh,target=old,next=[],future=[])
   if old>active:d['expect']=8
   elif old not in chain:d['expect']=4
   elif old!=0 and scores[old]//200<=scores[parents[old]]//200:d['expect']=3
   elif any(x>active for x in oh+nh):d['expect']=8
   elif any(scores[a]>=scores[b]for hs in (oh,nh)for a,b in zip(hs,hs[1:])):d['expect']=6
   elif old!=0 and scores[active]-scores[old]<450:d['expect']=7 if oh or nh else 2
   else:
    oldlist=lineage(old);target=current if scores[current]>scores[old]else old;newlist=lineage(target)
    assert newlist[:len(oldlist)]==oldlist
    if oldlist!=oh or newlist!=nh:d['expect']=5
    else:
     # Exact original newest-to-oldest known pointed queue from sink
     # to old; any before the old marker is the future-point roster.
     pp=[]
     for at in reversed(chain[chain.index(old)+1:]):
      if not pp or pp[-1]!=points[at]:pp.append(points[at])
     assert old in pp
     d.update(expect=0 if target!=old else 1,target=target,next=newlist[len(oldlist):],future=pp[:pp.index(old)])
   cases.append(d)
 assert {x['expect']for x in cases}==set(range(9))
 (out/'vectors.json').write_text(json.dumps(cases,indent=2)+'\n')
 s=['namespace kaspa.archive_virtual_selection','priv struct TransitionVector{active:u64,old:u64,old_history:Vec<u64>,new_history:Vec<u64>,target:u64,next:Vec<u64>,future:Vec<u64>,expect:u8}','priv fn transition_vectors()->Vec<TransitionVector>{[']
 for x in cases:
  fields=[f'{k}:{x[k]}'for k in ('active','old','target','expect')]+[k+':['+','.join(map(str,x[k]))+']'for k in ('old_history','new_history','next','future')]
  s.append('TransitionVector{'+','.join(fields)+'},')
 (out/'vectors.blood').write_text('\n'.join(s+ [']}'])+'\n')
 return cases
