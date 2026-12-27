"""Independent selected-chain ordering and pruning score boundary oracle."""
from pathlib import Path
import json,gzip,hashlib,bisect,collections
def generate(source,out):
 p=source/'testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz';assert hashlib.sha256(p.read_bytes()).hexdigest()=='b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970'
 with gzip.open(p,'rt')as f:
  assert json.loads(next(f))['skip_proof_of_work'];h=[json.loads(next(f))['header']for _ in range(661)]
 ix={x['hash']:i for i,x in enumerate(h)};p=[-1]+[ix[x['parentsByLevel'][0][0]]for x in h[1:]];scores=[x['blueScore']for x in h]
 result=[]
 for active in [657,660]:
  reverse=[];i=active
  while i>=0:reverse.append(i);i=p[i]
  chain=reverse[::-1];on=set(chain);ss=[scores[x]for x in chain];assert ss==sorted(set(ss))
  t=max(scores[active]-450,0);high=chain[bisect.bisect_right(ss,t)-1];at=chain[bisect.bisect_left(ss,t)]
  vals=[chain[bisect.bisect_left(ss,n)]for n in range(scores[active]+1)]
  roster=[0 if x==0 else 2 if x not in on else 1 if scores[active]-scores[x]>=450 else 3 for x in range(active+1)]
  epoch=[False]+[scores[x]//200>scores[p[x]]//200 for x in range(1,active+1)]
  # Original is_valid_pruning_point is NOT "sample epoch" membership.
  assert high==211 and roster[high]==1 and not epoch[high]
  same_score_forks=sum(1 for x in range(active+1)if scores[x]in ss and roster[x]==2)
  result.append(dict(active=active,score=scores[active],threshold=t,highest=high,high_score=scores[high],at=at,at_score=scores[at],exact=scores[at]==t,point=ix[h[active]['pruningPoint']],roster=roster,epoch=epoch,lowest=vals,same_score_forks=same_score_forks))
 (out/'vectors.json').write_text(json.dumps(result,indent=2)+'\n')
 s=['namespace kaspa.archive_virtual_selection','priv struct PointVector{active:u64,score:u64,threshold:u64,highest:u64,high_score:u64,at:u64,at_score:u64,exact:bool,point:u64,roster:Vec<u8>,epoch:Vec<bool>,lowest:Vec<u64>}','priv fn point_vectors()->Vec<PointVector>{[']
 for x in result:
  parts=[f'{k}:{x[k]}'for k in ('active','score','threshold','highest','high_score','at','at_score','point')]+[f'exact:{str(x["exact"]).lower()}']
  for k in ('roster','epoch','lowest'):parts.append(k+':['+','.join(str(i).lower()for i in x[k])+']')
  s.append('PointVector{'+','.join(parts)+'},')
 (out/'vectors.blood').write_text('\n'.join(s+ [']}'])+'\n')
 return result
