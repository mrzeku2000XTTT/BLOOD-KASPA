from pathlib import Path
import json,argparse
H=Path(__file__).resolve().parent;v=lambda a:'['+','.join(map(str,a))+']';h=lambda a:v(bytes.fromhex(a));G=['GeometryOnly','BlueScore','BlueWork','MergeSize','BoundedRed'];g=lambda a:'['+','.join('.'+G[x]for x in a)+']'
def emit(write=False):
 f=json.load(open(H/'FIXTURES.json'));r=json.load(open(H/'RUST-REFERENCE.json'));s=['namespace kaspa.archive_virtual_selection','priv struct GuardCase{old:u64,cut:u64,point:u64,dq:Vec<u64>,drop:Vec<u64>,omit:Vec<u64>,fp:u64,tips:Vec<u64>,filtered:Vec<u64>,attempts:Vec<u64>,rev:Vec<u64>,fwd:Vec<u64>,gate:u64,sink:u64,candidates:Vec<u64>,parents:Vec<u64>,blue:Vec<u64>,red:Vec<u64>,score:u64,work:Vec<u8>,mr:u64,cf:u64,vf:u64,missing:u64,pre:u64,geometry:Vec<GeometryGate>}','priv fn guard_cases()->Vec<GuardCase>{[']
 for a,b in zip(f['archive_cases'],r['archive_cases']):
  z=dict(old=a['old'],cut=a['cutoff'],point=a['point'],dq=a['disqualified'],drop=a['drop'],omit=a['omit'],fp=b['fp'],tips=b['tips'],filtered=b['filtered'],attempts=b['attempts'],rev=b['reverse'],fwd=b['forward'],gate=b['gate'],sink=b.get('sink',65535),candidates=b.get('candidates',[]),parents=b.get('parents',[]),blue=b.get('blues',[]),red=b.get('reds',[]),score=b.get('score',0),work=list(bytes.fromhex(b.get('work_le',''))),mr=b.get('merge_root',65535),cf=b.get('computed_finality',65535),vf=b.get('virtual_finality',65535),missing=b.get('missing_child',65535),pre=b.get('missing_parent',65535))
  s.append('GuardCase{'+','.join(k+':'+(v(x)if isinstance(x,list)else str(x))for k,x in z.items())+',geometry:'+g(b.get('geometry',[]))+'},')
 s+= [']}'];ar='\n'.join(s)+'\n';s=['namespace kaspa.scalable_proof']
 for i,(m,o)in enumerate(zip(f['models'],r['models'])):
  edges=[];offs=[0]
  for p in m['parents']:edges+=p;offs.append(len(edges))
  s.append(f'test "original partial geometry virtual branch {i}"{{let .Ok(m)=build_red_model(red_test_text(['+','.join(json.dumps(x)for x in m['ids'])+f'],{m["own"]}u64),{v(offs)},{v(edges)},{m["k"]},{m["md"]},{m["fd"]}) else{{assert false;return}}')
  for j,(c,q)in enumerate(zip(m['cases'],o['cases'])):
   if c['kind']==0:s.append(f'let .Ok(f{j})=filter_virtual_row(m,{c["row"]}) else{{assert false;return}};assert f{j}.after_parents=={v(q["after"])}')
   else:s.append(f'let .Ok(f{j})=controlled_pick(m,{q["before"]["selected"]},{v([x for x in c["parents"] if x!=q["before"]["selected"]])},{c["cap"]},{c["budget"]},0) else{{assert false;return}};assert f{j}.parents=={v(q["after"])}&&f{j}.rejected_candidates>0')
   for label,parents in [('before',q['parents']),('post',q['after'])]:
    z=q[label];w=z['work_le'];nextwork=(int.from_bytes(bytes.fromhex(w),'little')+1).to_bytes(24,'little').hex()
    for k,(sc,wk,budget)in enumerate([(z['score'],w,c['budget']),(z['score']+1,w,c['budget']),(z['score'],nextwork,c['budget']),(z['score'],w,0)]):
     s.append(f'let .Ok(g{j}{label}{k})=geometry_guard(m,{v(parents)},{sc},{h(wk)},{budget}) else{{assert false;return}};assert g{j}{label}{k}.gate==.{G[z["geometry"][k]]}&&g{j}{label}{k}.selected=={z["selected"]}&&g{j}{label}{k}.blues=={v(z["blues"])}&&g{j}{label}{k}.reds=={v(z["reds"])}&&g{j}{label}{k}.score=={z["score"]}&&g{j}{label}{k}.work_le=={h(w)}&&g{j}{label}{k}.merge_root=={z["merge_root"]}&&g{j}{label}{k}.finality=={z["finality"]}&&!g{j}{label}{k}.current_admission')
  s.append('}')
 gen='\n'.join(s)+'\n'
 for n,t in [('archive_vectors.blood',ar),('generic_tests.blood',gen)]:
  p=H/n;p.write_text(t)if write else None
  if not write:assert p.read_text()==t
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--write',action='store_true');emit(p.parse_args().write)
