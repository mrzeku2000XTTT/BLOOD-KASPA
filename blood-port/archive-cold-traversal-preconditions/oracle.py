"""Independent source traversal oracle for the actual original public archive."""
from pathlib import Path
import json,gzip,hashlib
def generate(source,out):
 p=source/'testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz'
 assert hashlib.sha256(p.read_bytes()).hexdigest()=='b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970'
 with gzip.open(p,'rt')as f:
  assert json.loads(next(f))['skip_proof_of_work'];h=[json.loads(next(f))['header']for _ in range(1200)]
 idx={x['hash']:n for n,x in enumerate(h)};assert len(idx)==len(h)
 parents=[[] if i==0 else [idx[x]for x in b['parentsByLevel'][0]]for i,b in enumerate(h)];past=[]
 for i,ps in enumerate(parents):past.append({i}.union(*(past[p]for p in ps)))
 def rank(r):return int(h[r]['blueWork'],16),bytes.fromhex(h[r]['hash'])
 def tips(cut):return sorted(set(range(cut+1))-{p for ps in parents[:cut+1]for p in ps},key=rank,reverse=True)
 def walk(b,t,anti):
  # Mirror exact original traversal_manager.rs algorithm, using an independent
  # Python graph representation (sets not Blood bit-matrix).
  q=t.copy();seen=set(t);i=0;count=0;rows=[]
  while i<len(q):
   v=q[i];i+=1
   if v in past[b]:continue
   count+=1
   if not anti or b not in past[v]:rows.append(v)
   for p in parents[v]:
    if p not in seen:seen.add(p);q.append(p)
  return dict(ordered=rows,count=count,queued=len(q))
 def sample(i):
  if i==0:return 0
  sp=parents[i][0];previous=samples[sp]
  return sp if sp!=0 and h[sp]['blueScore']//200>h[previous]['blueScore']//200 else previous
 samples=[]
 for i in range(len(h)):samples.append(sample(i))
 Q=[];C=[]
 for active in [657,660]:
  point=idx[h[active]['pruningPoint']];front=tips(active)
  for block,ts in [(point,front),(active,front),(655,front),(656,list(reversed(front))),(650,[active]),(657,[active]),(0,[active])]:
   for anti in [True,False]:
    outresult=walk(block,ts,anti);Q.append(dict(active=active,block=block,tips=ts,anti=anti,point=point,frontier=(block==point and ts==front),**outresult))
  for row in range(active+1,active+17):
   sp=parents[row][0];raw=walk(sp,parents[row],False)
   merged=[sp]+sorted(past[row]-past[sp]-{row},key=rank);assert set(raw['ordered'])==set(merged[1:])
   missing=[x for x in merged if x not in past[active]];point=idx[h[row]['pruningPoint']]
   assert point==0 or (point in past[row] and h[row]['blueScore']-h[point]['blueScore']>=450)
   gate='SelectedParentStateMissing'if sp!=active else'MergeSourceStateMissing'if missing else'HeaderPrerequisitesOnly'
   C.append(dict(active=active,row=row,id=h[row]['hash'],selected=sp,point=point,sample=samples[row],merged=merged,missing=missing,gate=gate,**raw))
 # Each scenario compared in the native independently recreated context.
 def vec(x):return '['+','.join(map(str,x))+']'
 def hx(x):return vec(bytes.fromhex(x))
 s=['namespace kaspa.archive_virtual_selection','priv struct WalkVector{active:u64,block:u64,tips:Vec<u64>,mode:ColdWalkMode,point:u64,frontier:bool,ordered:Vec<u64>,count:u64,queued:u64}','priv fn walk_vectors()->Vec<WalkVector>{[']
 for x in Q:s.append(f'WalkVector{{active:{x["active"]},block:{x["block"]},tips:{vec(x["tips"])},mode:.{"Anticone" if x["anti"] else "Antipast"},point:{x["point"]},frontier:{str(x["frontier"]).lower()},ordered:{vec(x["ordered"])},count:{x["count"]},queued:{x["queued"]}}},')
 s+= [']}','priv struct CandidateVector{active:u64,row:u64,id:Vec<u8>,selected:u64,point:u64,sample:u64,ordered:Vec<u64>,count:u64,queued:u64,merged:Vec<u64>,missing:Vec<u64>,gate:CandidatePrerequisite}','priv fn candidate_vectors()->Vec<CandidateVector>{[']
 for x in C:s.append(f'CandidateVector{{active:{x["active"]},row:{x["row"]},id:{hx(x["id"])},selected:{x["selected"]},point:{x["point"]},sample:{x["sample"]},ordered:{vec(x["ordered"])},count:{x["count"]},queued:{x["queued"]},merged:{vec(x["merged"])},missing:{vec(x["missing"])},gate:.{x["gate"]}}},')
 (out/'vectors.blood').write_text('\n'.join(s+ [']}'])+'\n')
 document=dict(walks=Q,candidates=C);(out/'vectors.json').write_text(json.dumps(document,indent=2)+'\n')
 return document
