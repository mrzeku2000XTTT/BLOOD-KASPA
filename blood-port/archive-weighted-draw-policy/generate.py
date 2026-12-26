#!/usr/bin/env python3
"""Independent controlled weighted single-leaf reference arithmetic and selector rounds."""
import argparse,hashlib,json,struct,sys
from pathlib import Path
H=Path(__file__).resolve().parent;P=H.parent;R=P.parent
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
DEN=2**53;MAX=DEN-1
def bits(x):return struct.unpack('>Q',struct.pack('>d',x))[0]
def weight(x):
 f=float(x['fee'])/float(x['mass']);return f*f*f
def key(x):return (weight(x),x['fee'],x['id'])
def seq_order(items):return sorted(items,key=key)
def locate(items,prefix,d):
 # Explicit left fold matches Rust f64 Iterator::sum; Python 3.12
 # builtin sum uses compensated floating addition, a different reduction.
 total=0.0
 for x in items[:prefix]:total+=weight(x)
 q=(float(d)/float(DEN))*total;s=0.0;i=len(items)-1
 for j,x in enumerate(items):
  s+=weight(x)
  if q<s:i=j;break
 return i,bits(total),bits(q)
def event(item,c,prefix,disposition):return dict(id=item['id'],total_bits=c[1],query_bits=c[2],prefix_items=prefix,disposition=disposition)
def control(i,fee,mass,lane=1,gas=0):
 return dict(id=(bytes([i])*32).hex(),fee=fee,mass=mass,lane=(bytes([lane])*20).hex(),gas=gas)
def mutate(items,p,ops):
 active=seq_order(items);deferred=[];last={};lanes={};gap=p[0];rejects=0;rounds=0;results=[]
 for op in ops:
  if isinstance(op,list):
   last={};rounds+=1;active=seq_order(active+[x for x in deferred if x['mass']<=gap]);deferred=[];null=0;used=0;events=[];picked=[]
   while active and null<8:
    c=locate(active,len(active),op[used]);used+=1;prefix=len(active);q=active.pop(c[0]);k=q['id'];mass=q['mass'];gas=q['gas'];ln=q['lane']
    if mass>gap:
     deferred.append(q);null+=1;events.append(event(q,c,prefix,'DeferredMass'));continue
    count,g=lanes.get(ln,(0,0))
    if g+gas>p[2]or(count==0 and len(lanes)>=p[1]):
     events.append(event(q,c,prefix,'SkippedLane'));continue
    lanes[ln]=(count+1,g+gas);gap-=mass;last[k]=[q,False];picked.append(k);events.append(event(q,c,prefix,'Picked'))
   row=dict(op='round',tape=op,picked=picked,events=events,draws=used,nulls=null)
  else:
   q,was=last[op];assert not was;last[op][1]=True;ma=q['mass'];gas=q['gas'];ln=q['lane'];count,g=lanes[ln]
   if count==1:del lanes[ln]
   else:lanes[ln]=(count-1,g-gas)
   gap+=ma;rejects+=1;row=dict(op='reject',id=op)
  sm=p[0]-gap
  row.update(selected=[k for k,v in last.items()if not v[1]],mass=sm,active=len(active),deferred=len(deferred),occupied=len(lanes),rejections=rejects,rounds=rounds,successful=rejects==0 or float(sm)>float(p[0])*0.8 or float(rejects)<float(len(items))*0.2)
  results.append(row)
 return results
def inplace(items,p,tape):
 a=seq_order(items);prefix=len(a);seen=set();lanes=set();selected=[];events=[];completion=[];frozen=False;draws=0;collisions=0;sampled=0;gap=p[0];desired=int(float(p[0])*1.2);target=int(float(p[0])*0.05);null=0
 def cont():return sampled<=desired or(null<8 and gap>target)
 def record(x):
  nonlocal sampled,gap,null
  sampled+=x['mass']
  if x['mass']<=gap:gap-=x['mass']
  else:null+=1
 while len(seen)<len(a)and cont():
  c=locate(a,prefix,tape[draws]);draws+=1;q=a[c[0]];id=q['id'];ln=q['lane']
  if id in seen:
   collisions+=1;before=prefix
   if a[prefix-1]['id']in seen:
    while prefix and a[prefix-1]['id']in seen:prefix-=1
    if not prefix:break
   events.append(event(q,c,before,'NarrowedCollision'if prefix!=before else'Collision'));continue
  seen.add(id)
  if len(lanes)<p[1]:lanes.add(ln)
  elif ln not in lanes:frozen=True;events.append(event(q,c,prefix,'FrozenSpill'));break
  selected.append(id);record(q);events.append(event(q,c,prefix,'Picked'))
 if frozen:
  for q in reversed(a):
   if not cont():break
   if q['lane']in lanes and q['id']not in seen:completion.append(q['id']);selected.append(q['id']);record(q)
 return dict(tape=tape,selected=selected,events=events,frozen_completion=completion,frozen=frozen,collisions=collisions,draws=draws,sampled_mass=sampled,greedy_gap=gap,desired=desired,target_gap=target,nulls=null)
def lit(b):return '['+','.join(map(str,b))+']'
def idlit(h):return lit(bytes.fromhex(h))
def arrids(xs):return '['+','.join(idlit(x)for x in xs)+']'
def uarr(xs):return '['+','.join(str(x)+'u64'for x in xs)+']'
def item(x):return 'WeightedEntry{key:PriorityKey{id:'+idlit(x['id'])+',fee:'+str(x['fee'])+',mass:'+str(x['mass'])+'},lane:'+idlit(x['lane'])+',gas:'+str(x['gas'])+'}'
def policy(p):return f'SequencePolicy{{mass:{p[0]},lanes:{p[1]},gas:{p[2]}}}'
def mut_test(steps,scope):
 out=[]
 for q in steps:
  if q['op']=='round':
   out+=[' let .Ok(step)=mutating_weight_round(state,'+uarr(q['tape'])+') else{assert false;return};state=weighted_round_state(step)',
    ' assert weighted_round_picked(step)=='+arrids(q['picked'])+f'&&weighted_round_draw_count(step)=={q["draws"]}&&weighted_round_null_count(step)=={q["nulls"]}',
    f' let ev=weighted_round_events(step);assert ev.len()=={len(q["events"])}']
   for i,e in enumerate(q['events']):
    out+=[f' assert ev[{i}].id=='+idlit(e['id'])+f'&&ev[{i}].total_bits=={e["total_bits"]}u64&&ev[{i}].query_bits=={e["query_bits"]}u64&&ev[{i}].prefix_items=={e["prefix_items"]}&&ev[{i}].disposition==DrawDisposition.{e["disposition"]}']
  else:
   out+=[' let .Ok(n)=mutating_weight_reject(state,'+idlit(q['id'])+') else{assert false;return};state=move n',
    ' assert mutating_weight_reject(state,'+idlit(q['id'])+') is .Err(.AlreadyRejected)']
  out+=[' let r=mutating_weight_report(state);assert r.selected=='+arrids(q['selected'])+f'&&r.selected_mass=={q["mass"]}&&r.active=={q["active"]}&&r.deferred=={q["deferred"]}&&r.occupied=={q["occupied"]}&&r.rejections=={q["rejections"]}&&r.rounds=={q["rounds"]}&&r.successful=={str(q["successful"]).lower()}&&r.scope==PriorityScope.{scope}&&!r.current_admission']
 return out
def inplace_test(q,p,scope):
 out=[' let .Ok(r)=inplace_weight_sample(frontier,'+policy(p)+','+uarr(q['tape'])+') else{assert false;return}',
 ' assert r.selected=='+arrids(q['selected'])+'&&r.frozen_completion=='+arrids(q['frozen_completion'])+f'&&r.frozen=={str(q["frozen"]).lower()}&&r.collisions=={q["collisions"]}&&r.draws=={q["draws"]}&&r.sampled_mass=={q["sampled_mass"]}&&r.greedy_gap=={q["greedy_gap"]}&&r.desired=={q["desired"]}&&r.target_gap=={q["target_gap"]}&&r.nulls=={q["nulls"]}&&r.scope==PriorityScope.{scope}&&!r.current_admission',
 f' assert r.events.len()=={len(q["events"])}']
 for i,e in enumerate(q['events']):
  out+=[f' assert r.events[{i}].id=='+idlit(e['id'])+f'&&r.events[{i}].total_bits=={e["total_bits"]}u64&&r.events[{i}].query_bits=={e["query_bits"]}u64&&r.events[{i}].prefix_items=={e["prefix_items"]}&&r.events[{i}].disposition==DrawDisposition.{e["disposition"]}']
 return out
def main():
 a=argparse.ArgumentParser();a.add_argument('--check',action='store_true');o=a.parse_args();sys.dont_write_bytecode=True
 p=P/'archive-mempool-priority-sequence/priority-oracle.json';assert sha(p)=='2f7f1b16bf1b60aaff9049ccd9ece748eb0dabef31baba4598b4a7cb609bd7dc'
 orig=json.loads(p.read_text());refs={n:sha(R/n)for n in ('mining/src/mempool/model/frontier/search_tree.rs','mining/src/mempool/model/frontier/selectors.rs','mining/src/mempool/model/frontier/feerate_key.rs','mining/src/mempool/model/frontier.rs')}
 assert refs['mining/src/mempool/model/frontier/search_tree.rs']=='22923a0fd5c043f13c2cf8f88a63dc172c0f10816728c490f87a29cbaa64bc7a'
 actual=[dict(id=q['id'],fee=q['fee'],mass=q['mass'],lane='00'*20,gas=0,source_row=q['row'])for q in orig['ready']]
 # Explicit supplied draws (NOT production random seeds). Choose low and
 # high extremes, intentionally defer and release exact prior selections.
 am=mutate(actual,[4000,1,0],[[0,MAX,0,0,MAX,0],actual[-1]['id'],[MAX,0,MAX,0]])
 ai=inplace(actual,[2800,1,0],[MAX,MAX,MAX,0,0,MAX,0,MAX]*8)
 assert ai['collisions']>0 and any(x['disposition']=='NarrowedCollision'for x in ai['events'])
 extreme=[control(1,1,2000),control(2,2000000000000000000,1000),control(3,1,1000)]
 equal=[control(1,1,1),control(2,1,1)]
 null=[control(i,1,20)for i in range(1,10)]+[control(10,1,1)]
 lanes=[control(1,1,6,1,7),control(2,1,3,1,5),control(3,2,4,2,10),control(4,1,1,3,1),control(5,3,2,2,1)]
 freeze=[control(i,1,1,l)for i,l in enumerate([1,2,3,1,2],1)]
 mut=[
 ('extreme_recompute',extreme,[5000,1,0],mutate(extreme,[5000,1,0],[[MAX,0,0]])),
 ('equal_boundary',equal,[2,1,0],mutate(equal,[2,1,0],[[DEN//2,0]])),
 ('eight_null_attempts',null,[10,1,0],mutate(null,[10,1,0],[[0]*8,[0,0],null[-1]['id'],[]])),
 ('lane_skip_permanent',lanes,[20,2,10],mutate(lanes,[20,2,10],[[0]*5,lanes[0]['id'],[]]))]
 ip=[
 ('freeze_lane_finish',freeze,[10,2,0],inplace(freeze,[10,2,0],[0,0,DEN//4,DEN//2])),
 ('eight_null_attempts',null,[10,1,0],inplace(null,[10,1,0],[MAX,DEN*7//8]*32)),
 ('narrow_top',equal,[1,1,0],inplace(equal,[1,1,0],[MAX,MAX,MAX]))]
 obj=dict(scope='single leaf exact controlled normalized 53-bit fractions; no production random generator, no mining job or current authority',reference_sha256=refs,prior_ready_oracle_sha256=sha(p),actual_scope=dict(row=orig['row'],root=orig['root'],items=actual,mutating_policy=[4000,1,0],mutating_rounds=am,inplace_policy=[2800,1,0],inplace_sample=ai),synthetic_mutating=[dict(name=n,items=v,policy=k,rounds=r)for n,v,k,r in mut],synthetic_inplace=[dict(name=n,items=v,policy=k,sample=r)for n,v,k,r in ip])
 lines=['namespace kaspa.mempool_validation','test "native weighted actual six verified rooted ready candidates" {',
 ' let .Ok(b)=kaspa.historical_indexed.bind_source(.Custom450,ab688(),seed688()) else{assert false;return}',
 ' let .Ok(s)=kaspa.utxo_availability.from_archive(b) else{assert false;return}',
 ' let .Ok(pool)=new_fixture_pool(b,s,permissive_policy()) else{assert false;return}',
 ' for raw in priority_raws(){let .Ok(c)=prepare(raw) else{assert false;return};let .Ok(t)=submit_fixture(pool,b,s,c,Options{allow_orphan:false,rbf:.Forbidden}) else{assert false;return};pool=next_pool(t)}',
 ' let .Ok(p)=build_archive_priority(pool,b,s) else{assert false;return}',
 ' let .Ok(frontier)=weighted_archive(p) else{assert false;return}',
 ' let .Ok(state)=start_mutating_weight(frontier,'+policy([4000,1,0])+') else{assert false;return}',
 ' assert mutating_weight_round(state,[]) is .Err(.DrawExhausted)',
 ' assert mutating_weight_round(state,[DRAW_DEN]) is .Err(.BadDraw)']
 lines+=mut_test(am,'Archived')+inplace_test(ai,[2800,1,0],'Archived')
 lines+=[' assert r.row==.Some(688)&&r.root=='+lit(bytes.fromhex(orig['root'])),' let .Ok(seq)=start_archive_sequence(p,r.selected,'+policy([2800,1,0])+') else{assert false;return}',' let .Ok(step)=sequence_next(seq) else{assert false;return}',' assert sequence_chosen(step)==['+idlit(ai['selected'][0])+']','}']
 lines+=['test "vm weighted controlled draws leaf boundaries mass lanes collision narrowing" {']
 for n,v,k,r in mut:
  lines+=[' let .Ok(frontier)=weighted_control(['+','.join(item(x)for x in v)+']) else{assert false;return}',' let .Ok(state)=start_mutating_weight(frontier,'+policy(k)+') else{assert false;return}']+mut_test(r,'Control')
 for n,v,k,r in ip:
  lines+=[' let .Ok(frontier)=weighted_control(['+','.join(item(x)for x in v)+']) else{assert false;return}']+inplace_test(r,k,'Control')
 lines+=[' let .Ok(frontier)=weighted_control(['+','.join(item(x)for x in equal)+']) else{assert false;return}',
 ' let .Ok(boundary)=weighted_probe(frontier,DRAW_DEN/2) else{assert false;return}',
 ' assert boundary.id=='+idlit(equal[1]['id'])+'&&boundary.total_bits=='+str(bits(2.0))+'u64&&boundary.query_bits=='+str(bits(1.0))+'u64',
 ' assert weighted_probe(frontier,DRAW_DEN) is .Err(.BadDraw)',
 ' assert inplace_weight_sample(frontier,SequencePolicy{mass:1,lanes:1,gas:0},[]) is .Err(.DrawExhausted)',
 ' assert weighted_control([]) is .Err(.Bounds)',
 ' assert weighted_control(['+item(equal[0])+','+item(equal[0])+']) is .Err(.Duplicate)',
 ' assert weighted_control(['+item(control(1,0,1))+']) is .Err(.ZeroWeight)',
 ' assert weighted_control(['+item(control(1,1,0))+']) is .Err(.ZeroWeight)',
 ' let too_many:Vec<WeightedEntry>=[];for i in 0..65{too_many.push(WeightedEntry{key:PriorityKey{id:[i.to_u8();32],fee:1,mass:1},lane:[0u8;20],gas:0})}',
 ' assert weighted_control(too_many) is .Err(.Bounds)','}']
 for n,s in [('weighted-oracle.json',json.dumps(obj,indent=2,sort_keys=True)+'\n'),('weighted_tests.blood','\n'.join(lines)+'\n')]:
  if o.check:assert (H/n).read_text()==s,n
  else:(H/n).write_text(s)
 print('Independent controlled original ready6 mutating and in-place, exact leaf total/query bits, four synthetic mutating & three sampling cases')
if __name__=='__main__':main()
