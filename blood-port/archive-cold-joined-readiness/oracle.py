"""Independent actual source selected parent, merge set, point and sample history oracle."""
from pathlib import Path
import json,gzip,hashlib
def generate(source,out):
 p=source/'testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz'
 assert hashlib.sha256(p.read_bytes()).hexdigest()=='b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970' 
 with gzip.open(p,'rt')as f:
  assert json.loads(next(f))['skip_proof_of_work'];h=[json.loads(next(f))['header']for _ in range(678)]
 ix={x['hash']:i for i,x in enumerate(h)};parents=[[]]+[[ix[y]for y in x['parentsByLevel'][0]]for x in h[1:]]
 point=[0]+[ix[x['pruningPoint']]for x in h[1:]];score=[x['blueScore']for x in h];past=[];sample=[0]
 for i,ps in enumerate(parents):
  past.append({i}.union(*(past[p]for p in ps)))
  if i:
   s=sample[ps[0]];sample.append(ps[0]if ps[0]and score[ps[0]]//200>score[s]//200 else s)
 def chain(i):
  a=[i]
  while i:i=parents[i][0];a.append(i)
  return a
 def line(i):
  a=[i]
  while i:i=sample[i];a.append(i)
  return a[::-1]
 def rank(i):return int(h[i]['blueWork'],16),bytes.fromhex(h[i]['hash'])
 def merge(i):p=parents[i][0];return [p]+sorted(past[i]-past[p]-{i},key=rank)
 def claim(a,c,**kw):
  d=dict(context=a,active=a,candidate=c,selected=parents[c][0],merges=merge(c),point=point[c],old=0,old_history=[0],new_history=[0,206]);d.update(kw);return d
 cases=[
  claim(657,660),claim(657,661),claim(657,660,old=206,old_history=[0,206]),
  claim(657,660,merges=[657,657]),claim(657,660,merges=[]),claim(657,660,active=656),
  claim(657,660,candidate=65535),claim(657,660,candidate=657),
  claim(657,660,selected=656),claim(657,660,merges=[656]),
  claim(657,662),claim(657,662,selected=657,merges=[657]),
  claim(660,664),claim(660,666),claim(660,664,merges=[660]),
  claim(660,664,merges=merge(664)[::-1]),claim(660,664,active=657),claim(660,661),
  claim(657,660,point=211),claim(657,660,point=205),claim(657,660,point=65535),
  claim(657,660,new_history=[0,211]),claim(657,660,new_history=[0,205]),claim(657,660,new_history=[206,0]),
  claim(657,660,old=211,old_history=[0,211],new_history=[0,211]),
  claim(657,660,old=205,old_history=[0,205],new_history=[0,206]),
  claim(657,660,old=402,old_history=[],new_history=[]),claim(657,661,old=602,old_history=[],new_history=[]),
  claim(657,660,old_history=[]),claim(657,660,new_history=[0,206,206]),
  claim(657,660,new_history=[0,658]),claim(657,660,old_history=[0,206]),
  # Deliberately same-state sibling header but an old marker not on chain:
  claim(657,661,old=656,old_history=[0,656],new_history=[0,206]),
  claim(660,666,point=211,merges=[660]), # missing merges cannot be bypassed by a point claim
 ]
 def expected(x):
  a=x['context'];c=x['candidate'];cchain=chain(a)
  if not x['merges']or any(len(y)!=len(set(y))for y in [x['merges'],x['old_history'],x['new_history']]):return 1
  if x['active']!=a:return 2
  if not a<c<=a+16:return 3
  if x['selected']!=parents[c][0]:return 4
  m=merge(c)
  if x['merges']!=m:return 5
  if x['selected']!=a:return 6
  if any(y not in past[a]for y in m):return 7
  if x['point']!=point[c]:return 8
  old=x['old'];declared=point[a]
  if old not in cchain or old and score[old]//200<=score[parents[old][0]]//200:return 9
  if any(y>a for y in x['old_history']+x['new_history']):return 9
  if old and score[a]-score[old]<450:return 9 if x['old_history']or x['new_history']else 10
  target=declared if score[declared]>score[old]else old
  if x['old_history']!=line(old)or x['new_history']!=line(target):return 9
  if target!=point[c]:return 8
  return 0
 for x in cases:x['expect']=expected(x)
 assert {x['expect']for x in cases}==set(range(11))
 (out/'vectors.json').write_text(json.dumps(cases,indent=2)+'\n')
 s=['namespace kaspa.archive_virtual_selection','priv struct ReadinessVector{context:u64,active:u64,candidate:u64,selected:u64,merges:Vec<u64>,point:u64,old:u64,old_history:Vec<u64>,new_history:Vec<u64>,expect:u8}','priv fn readiness_vectors()->Vec<ReadinessVector>{[']
 for x in cases:
  fields=[f'{k}:{x[k]}'for k in ('context','active','candidate','selected','point','old','expect')]+[k+':['+','.join(map(str,x[k]))+']'for k in ('merges','old_history','new_history')]
  s.append('ReadinessVector{'+','.join(fields)+'},')
 (out/'vectors.blood').write_text('\n'.join(s+ [']}'])+'\n');return cases
