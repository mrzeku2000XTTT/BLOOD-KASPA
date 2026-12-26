#!/usr/bin/env python3
"""Independent original archive signature/rank evidence and bounded selector oracle."""
from pathlib import Path
import json,hashlib,runpy,argparse,sys
H=Path(__file__).resolve().parent;P=H.parent;R=P.parent;sys.dont_write_bytecode=True
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def lit(b):return '['+','.join(map(str,b))+']'
def ident(n):return lit(bytes([n])*32)
def lane(n):return lit(bytes([n])*20)
def main():
 a=argparse.ArgumentParser();a.add_argument('--check',action='store_true');o=a.parse_args()
 p=P/'historical-indexed-state-replay/source-receipt.json';assert sha(p)=='67c5e580fe55a943ca97bfb64addc67b0dfb42d920832b5db5a44c6c78d6bd53'
 previous=P/'archive-mempool-template-selection/selection-oracle.json'
 refs={n:sha(R/n)for n in ('mining/src/mempool/model/frontier.rs','mining/src/mempool/model/frontier/selectors.rs','mining/src/mempool/model/frontier/feerate_key.rs','mining/src/mempool/model/transactions_pool.rs','mining/src/mempool/check_transaction_standard.rs','mining/src/mempool/check_transaction_limits.rs','mining/src/mempool/replace_by_fee.rs','consensus/core/src/mass/mod.rs','consensus/core/src/config/constants.rs')}
 x=runpy.run_path(str(P/'historical-indexed-state-replay/generate_vectors.py'),run_name='original_priority_oracle')
 _,blocks,archive=x['x']['load']('goref_custom_pruning_depth','b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970')
 original=json.loads(p.read_text());base=original['selected_seeds']['688'];child=original['actual_children']['691']
 keys={(r['id'],r['index']):r for r in base['rows']};later={(r['id'],r['index']):r for r in child['rows']}
 pov=blocks[688]['header']['daaScore'];assert pov==686 and len(keys)==1158
 def typed(r):return {**r,'id':bytes.fromhex(r['id']),'script':bytes.fromhex(r['script'])}
 def tx(row):return blocks[row]['transactions'][1]
 def ref(t):
  k=t['inputs'][0]['previousOutpoint'];return k['transactionId'],k['index']
 def witness(row,view,daa):
  t=tx(row);r=view[ref(t)];v=x['verify'](t,[typed(r)],daa,row,1)
  return dict(row=row,id=x['tid'](t).hex(),full=x['txhash'](t).hex(),raw=x['full'](t).hex(),outpoint=ref(t),input_amount=r['value'],input_daa=r['daa'],input_coinbase=r['coinbase'],fee=v['fee'],compute=v['compute'],transient=v['transient'],storage=v['storage'],mass=max(v['compute'],(v['transient']+1)//2,v['storage']))
 rows=[witness(r,keys,pov)for r in (687,688,689,690,699,710)]
 assert [(q['row'],q['fee'],q['mass'])for q in rows]==[(687,1,1667),(688,1,2036),(689,2,2036),(690,1,2036),(699,2,2036),(710,2,2036)]
 assert len({q['outpoint']for q in rows})==6
 def weight(q):
  v=float(q['fee'])/float(q['mass']);return v*v*v
 ready=sorted(rows,key=lambda q:(weight(q),q['fee'],q['id']),reverse=True)
 assert [q['row']for q in ready]==[710,689,699,687,690,688]
 d=witness(694,later,blocks[691]['header']['daaScore'])
 assert d['outpoint']==(rows[2]['id'],1)and d['outpoint']not in keys and d['fee']==2 and d['mass']==2036
 assert any(a['id']==rows[2]['id']for s in child['sources']for a in s['accepted'])
 im=tx(691);r=keys[ref(im)];assert r['coinbase']and pov-r['daa']==198
 old=tx(1984);assert ref(old)not in keys
 # Independent exact reproduction of post-sampling SequenceSelector
 # resource counters, lane occupancy and strict success thresholds.
 def run(items,policy,steps):
  m,ln,gas=policy;remain=list(items);resources={};total=0;last={};rej=0;rounds=0;out=[]
  for op in steps:
   if op=='select':
    rounds+=1;last={};next_rem=[];chosen=[]
    for i,ma,l,g in remain:
     c,a=resources.get(l,(0,0))
     if total+ma>m or a+g>gas or (not c and len(resources)>=ln):next_rem.append((i,ma,l,g));continue
     resources[l]=(c+1,a+g);total+=ma;last[i]=[ma,l,g,False];chosen.append(i)
    remain=next_rem
   else:
    chosen=None;ma,l,g,b=last[op];assert not b;last[op][3]=True
    c,a=resources[l];total-=ma;rej+=1
    if c==1:del resources[l]
    else:resources[l]=(c-1,a-g)
   out.append(dict(op=op,chosen=chosen,selected=[k for k,v in last.items()if not v[3]],total=total,remaining=len(remain),lanes=len(resources),rejections=rej,rounds=rounds,successful=rej==0 or float(total)>float(m)*0.8 or float(rej)<float(len(items))*0.2))
  return out
 actual_plan=[(q['id'],q['mass'],0,0)for q in ready]
 actual=run(actual_plan,[2800,1,0],['select',ready[0]['id'],'select',ready[1]['id'],'select','select'])
 scenarios=[]
 for name,items,policy,ops in [
 ('gap_fill',[(1,7,1,0),(2,5,1,0),(3,3,2,0),(4,2,2,0)],[10,2,10],['select',1,'select',2,'select']),
 ('lane_gas',[(1,6,1,7),(2,3,1,5),(3,4,2,10),(4,1,3,1),(5,2,2,1)],[20,2,10],['select',1,'select',2,'select','select']),
 ('strict_threshold',[(n,2,1,0)for n in range(1,6)],[10,1,0],['select',1])]:
  scenarios.append(dict(name=name,items=items,policy=policy,steps=run(items,policy,ops)))
 total=sum(q['mass']for q in ready);assert total>4*2800 and total<=4*4000
 obj=dict(scope='actual original public archived rooted ready candidate priority plus explicit independent post-sampling sequence and synthetic lane controls; no random selection or mining',archive_sha256=archive,source_receipt_sha256=sha(p),reference_sha256=refs,row=688,root=base['root'],daa=pov,ready=ready,actual_total_mass=total,actual_total_fee=sum(q['fee']for q in ready),actual_sequence=actual,descendant=d,immature=dict(row=691,id=x['tid'](im).hex(),input_daa=r['daa'],candidate_daa=pov),missing_original=dict(row=1984,id=x['tid'](old).hex()),child691_root=child['root'],child691_accepted=[a['id']for s in child['sources']for a in s['accepted']],synthetic=scenarios,rounding_control={'fee_a':1000000000000000001,'mass_a':1000,'fee_b':2000000000000000000,'mass_b':2000,'rational_a_higher':True,'float_weight_b_higher_on_fee_tie':True})
 # Generate focused native actual test; prior sealed root fixture helpers
 # are pinned in staging, not duplicated from user's private data.
 lines=['namespace kaspa.mempool_validation',
 'priv fn priority_raws()->Vec<Vec<u8>>{['+','.join(lit(bytes.fromhex(q['raw']))for q in rows)+']}',
 'priv fn priority_ids()->Vec<[u8;32]>{['+','.join(lit(bytes.fromhex(q['id']))for q in ready)+']}',
 'test "native actual rooted mixed fee priority and genuine ancestor gate" {',
 ' let .Ok(b)=kaspa.historical_indexed.bind_source(.Custom450,ab688(),seed688()) else{assert false;return}',
 ' let .Ok(s)=kaspa.utxo_availability.from_archive(b) else{assert false;return}',
 ' assert kaspa.historical_indexed.root(b)=='+lit(bytes.fromhex(base['root'])),
 ' let .Ok(p)=new_fixture_pool(b,s,permissive_policy()) else{assert false;return}',
 ' let .Ok(strict)=new_fixture_pool(b,s,strict_policy()) else{assert false;return}',
 ' let opts=Options{allow_orphan:true,rbf:.Forbidden}',
 ' let .Ok(dep)=prepare('+lit(bytes.fromhex(d['raw']))+') else{assert false;return}',
 ' let .Ok(missing)=prepare('+lit(x['full'](old))+') else{assert false;return}',
 ' let .Ok(t)=submit_fixture(p,b,s,dep,opts) else{assert false;return};p=next_pool(t)',
 ' assert outcome(t).disposition==Disposition.OrphanFixture&&outcome(t).missing.len()==1',
 ' let .Ok(t2)=submit_fixture(p,b,s,missing,opts) else{assert false;return};p=next_pool(t2)',
 ' let .Ok(immature)=prepare('+lit(x['full'](im))+') else{assert false;return}',
 ' assert submit_fixture(p,b,s,immature,opts) is .Err(.CoinbaseMaturity)',
 ' let raws=priority_raws()']
 for i,q in enumerate(rows):
  lines += [f' let .Ok(c{i})=prepare(raws[{i}]) else{{assert false;return}}',
    f' assert c{i}.id=='+lit(bytes.fromhex(q['id']))+f'&&c{i}.full=='+lit(bytes.fromhex(q['full'])),
    f' assert submit_fixture(strict,b,s,c{i},opts) is .Err(.RejectInsufficientComputeFee({q["fee"]},{q["compute"]*100}))',
    f' let .Ok(v{i})=submit_fixture(p,b,s,c{i},opts) else{{assert false;return}};p=next_pool(v{i})',
    f' let .Some(k{i})=outcome(v{i}).rank else{{assert false;return}};assert k{i}.fee=={q["fee"]}&&k{i}.mass=={q["mass"]}']
 lines+=[' assert ready_count(p)==6&&orphan_count(p)==2&&ready_count(strict)==0',
 ' assert retry_orphan(p,p,b,s,dep.id,opts) is .Err(.AwaitingParentContext)',
 ' let .Ok(f)=build_archive_priority(p,b,s) else{assert false;return}',
 ' let r=archive_priority_report(f);assert r.row==688&&r.orphans==2&&r.accepted==0&&r.archival_only&&!r.current_admission',
 f' assert r.total_mass=={total}&&r.total_fees=={obj["actual_total_fee"]}',
 ' let ids=priority_ids();assert r.items.len()==ids.len()',
 ' for i in 0..ids.len(){assert r.items[i].key.id==ids[i]&&ready_order(p)[i].id==ids[i]}',
 ' assert source_priority_branch(r.total_mass,500000)==.Some(.TakeAll)&&source_priority_branch(r.total_mass,4000)==.Some(.MutatingTree)&&source_priority_branch(r.total_mass,2800)==.Some(.Sequence)',
 ' let policy=SequencePolicy{mass:2800,lanes:1,gas:0}',
 ' assert start_archive_sequence(f,[[255u8;32]],policy) is .Err(.Unknown)',
 ' assert start_archive_sequence(f,[ids[0],ids[0]],policy) is .Err(.Duplicate)',
 ' let .Ok(seq)=start_archive_sequence(f,ids,policy) else{assert false;return}']
 def control_test_lines(steps,actual=False):
  v=[]
  def item(z):return lit(bytes.fromhex(z))if actual else ident(z)
  def array(xs):return '['+','.join(item(z)for z in xs)+']'
  for i,z in enumerate(steps):
   if z['op']=='select':
    v+=[' let .Ok(step)=sequence_next(seq) else{assert false;return};seq=sequence_state(step)',f' assert sequence_chosen(step)=={array(z["chosen"])}']
   else:v+=[f' let .Ok(next)=sequence_reject(seq,{item(z["op"])}) else{{assert false;return}};seq=move next',f' assert sequence_reject(seq,{item(z["op"])}) is .Err(.AlreadyRejected)']
   v+=[f' let r=sequence_report(seq);assert r.total_mass=={z["total"]}&&r.remaining=={z["remaining"]}&&r.occupied_lanes=={z["lanes"]}&&r.rejections=={z["rejections"]}&&r.rounds=={z["rounds"]}&&r.successful=={str(z["successful"]).lower()}&&r.selected=={array(z["selected"])}&&!r.current_admission',
   f' assert r.scope==PriorityScope.{"Archived" if actual else "Control"}']
  return v
 lines+=control_test_lines(actual,True)
 lines+=[' let cap=permissive_policy();cap.ready_limit=2;',
 ' let .Ok(cap_pool)=new_fixture_pool(b,s,cap) else{assert false;return}',
 ' let .Ok(a)=submit_fixture(cap_pool,b,s,c0,opts) else{assert false;return}',
 ' let .Ok(bb)=submit_fixture(next_pool(a),b,s,c1,opts) else{assert false;return};let full=next_pool(bb)',
 ' assert submit_fixture(full,b,s,c2,opts) is .Err(.RejectPoolFull)&&ready_count(full)==2',
 ' let bc=permissive_policy();bc.byte_limit=c0.raw.len();',
 ' let .Ok(bp)=new_fixture_pool(b,s,bc) else{assert false;return}',
 ' let .Ok(bt)=submit_fixture(bp,b,s,c0,opts) else{assert false;return}',
 ' assert submit_fixture(next_pool(bt),b,s,c1,opts) is .Err(.RejectPoolFull)',
 ' let oc=permissive_policy();oc.orphan_limit=1;',
 ' let .Ok(op)=new_fixture_pool(b,s,oc) else{assert false;return}',
 ' let .Ok(ot)=submit_fixture(op,b,s,dep,opts) else{assert false;return}',
 ' assert submit_fixture(next_pool(ot),b,s,missing,opts) is .Err(.RejectOrphanPoolFull)&&orphan_count(next_pool(ot))==1',
 ' let .Ok(proof)=kaspa.historical_indexed.accept_child(b,[ab690(),ab687(),ab689()],ab691()) else{assert false;return}',
 ' let cb=kaspa.historical_indexed.child_bound(proof);let .Ok(cs)=kaspa.utxo_availability.from_archive(cb) else{assert false;return}',
 ' assert kaspa.historical_indexed.root(cb)=='+lit(bytes.fromhex(child['root'])),
 ' let .Ok(cp)=new_fixture_pool(cb,cs,permissive_policy()) else{assert false;return}',
 ' let .Ok(ac)=register_archive_accepted(cp,proof) else{assert false;return}',
 ' assert accepted_count(ac)==4&&submit_fixture(ac,cb,cs,c2,opts) is .Err(.RejectAlreadyAccepted)',
 ' let .Ok(promote)=retry_orphan(p,ac,cb,cs,dep.id,opts) else{assert false;return}',
 ' let .Some(rank)=outcome(promote).rank else{assert false;return};assert rank.id==dep.id&&rank.fee==2&&rank.mass==2036',
 ' assert ready_count(next_pool(promote))==1&&orphan_count(next_pool(promote))==0&&orphan_count(p)==2',
 '}']
 lines+=['test "vm reference f64 priority tie rounding and explicit sequence controls" {',
 ' let a=PriorityKey{id:[1u8;32],fee:1000000000000000001,mass:1000};let b=PriorityKey{id:[2u8;32],fee:2000000000000000000,mass:2000}',
 ' assert reference_weight_order(a,b)==.Some(.Less)',
 ' assert rate_cmp(Rank{id:a.id,fee:a.fee,mass:a.mass},Rank{id:b.id,fee:b.fee,mass:b.mass})==.Greater',
 ' assert reference_weight_order(PriorityKey{id:[1u8;32],fee:100,mass:100},PriorityKey{id:[2u8;32],fee:200,mass:200})==.Some(.Less)',
 ' assert reference_weight_order(PriorityKey{id:[9u8;32],fee:100,mass:100},PriorityKey{id:[2u8;32],fee:100,mass:100})==.Some(.Greater)',
 ' assert reference_weight_order(PriorityKey{id:[0u8;32],fee:0,mass:0},b).is_none()',
 ' assert source_priority_branch(100,100)==.Some(.TakeAll)&&source_priority_branch(101,100)==.Some(.MutatingTree)&&source_priority_branch(400,100)==.Some(.MutatingTree)&&source_priority_branch(401,100)==.Some(.Sequence)']
 for c in scenarios:
  expr='['+','.join('SequenceItem{id:'+ident(i)+',mass:'+str(ma)+',lane:'+lane(l)+',gas:'+str(g)+'}'for i,ma,l,g in c['items'])+']'
  m,l,g=c['policy'];lines+=[f' let .Ok(seq)=start_sequence_control({expr},SequencePolicy{{mass:{m},lanes:{l},gas:{g}}}) else{{assert false;return}}']+control_test_lines(c['steps'])
 lines+=[' assert sequence_reject(seq,[255u8;32]) is .Err(.NotSelected)',' assert start_sequence_control([],SequencePolicy{mass:0,lanes:1,gas:0}) is .Err(.Bounds)','}']
 for n,s in [('priority-oracle.json',json.dumps(obj,indent=2,sort_keys=True)+'\n'),('priority_tests.blood','\n'.join(lines)+'\n')]:
  if o.check:assert (H/n).read_text()==s,n
  else:(H/n).write_text(s)
 print('Independent original 6 signed ready mixed priorities, genuine immature and two missing cases, descendant rooted promotion, explicit SequenceSelector controls')
if __name__=='__main__':main()
