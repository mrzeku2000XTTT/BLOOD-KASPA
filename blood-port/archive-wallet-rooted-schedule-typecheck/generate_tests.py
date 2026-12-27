#!/usr/bin/env python3
from pathlib import Path
import json,hashlib,sys
p,out=map(Path,sys.argv[1:])
b=p.read_bytes();assert hashlib.sha256(b).hexdigest()=='ca7e67350b0bffa4cafe1e4a4960c700b0343daa0026cd4861ca937b0e6a674c'
r=json.loads(b)
o=r['cases']
arr=lambda x:'['+','.join(str(y)for y in bytes.fromhex(x))+']'
def checks(name,x):
 s=f'    assert {name}.schedule.original_input_count==447&&{name}.schedule.original_input_value=={x["value"]}&&{name}.schedule.stages==2\n'
 s+=f'    assert {name}.schedule.aggregate_fee=={x["aggregate_fee"]}&&{name}.schedule.aggregate_mass=={x["aggregate_mass"]}&&{name}.schedule.final_output=={x["final_output"]}\n'
 s+=f'    assert {name}.rate==0&&{name}.fee_ceiling==50350000\n'
 s+=f'    assert {name}.schedule.transactions.len()==3&&compound_roster_order_audit({name}.roster)=={arr(x["order_audit_sha256"])}\n'
 for i,t in enumerate(x['transactions']):
  s+=f'    let {name}_t{i}={name}.schedule.transactions[{i}]\n'
  s+='    assert '+'&&'.join(f'{name}_t{i}.kind==kaspa.wallet_relay_stage.Kind.{v}'if k=='kind'else f'{name}_t{i}.{k}=={v}'for k,v in t.items())+'\n'
 return s
src='''// All positive records come from the same real sealed archive fixture.
// Expected exact numerical outputs are independently source-derived;
// no output is a new accepted/provisional UTXO.
namespace kaspa.wallet_plan
priv fn schedule_fixture_groups(rows:[kaspa.utxostate.Record])->Option<Vec<ArchiveRelayGroup>>{
    if rows.len()<447{return .None}
    let keys:Vec<kaspa.utxo_availability.Key>=[]
    for i in 0..447{keys.push(key(rows[i])?)}
    .Some([ArchiveRelayGroup{keys:keys[0..446].to_vec()},ArchiveRelayGroup{keys:keys[446..447].to_vec()}])
}
test "native proposed exact original rooted sweep schedule both proved row5000 orders" {
    let .Ok(f)=archive_fixture(5000) else{assert false;return}
    let .Ok(s)=kaspa.utxo_availability.from_archive(f.bound) else{assert false;return}
    let .Ok(w)=from_token("4b425741544348310401466b617370616465763a71726130766464347467786c6d71367978753934716e6667396a786d6d6176396b7a6e6834737a766133796a39386565353734676a346167757367793805501cb3633f316869e90e3d7beacf9f60b920992643aa49b0522695bf2d44ba") else{assert false;return}
    let .Ok(e)=candidates(f.bound,s,w) else{assert false;return}
    assert candidate_count(e)==6611
    let rows=candidate_rows(e)
    let .Some(small_groups)=schedule_fixture_groups(rows) else{assert false;return}
    let .Ok(small)=bind_archive_compound_roster(e,f.bound,s,small_groups) else{assert false;return}
    let .Ok(.Complete(small_plan))=bind_archive_compound_sweep(small,f.bound,s,0,50350000) else{assert false;return}
'''+checks('small_plan',o['wallet_smallest'])+'''
    assert bind_archive_compound_sweep(small,f.bound,s,0,50349999) is .Err(.Schedule(.FeeCap))
    let source_rows=candidate_rows(e);source_rows.sort_by(key_cmp)
    let .Some(source_groups)=schedule_fixture_groups(source_rows) else{assert false;return}
    let .Ok(source)=bind_archive_compound_roster(e,f.bound,s,source_groups) else{assert false;return}
    let .Ok(.Complete(source_plan))=bind_archive_compound_sweep(source,f.bound,s,0,50350000) else{assert false;return}
'''+checks('source_plan',o['source_key'])+'''
    assert bind_archive_compound_sweep(source,f.bound,s,0,50349999) is .Err(.Schedule(.FeeCap))
    assert compound_roster_order_audit(small_plan.roster)!=compound_roster_order_audit(source_plan.roster)
    // Same amounts at source offsets0/1, different actual original keys.
    // A test-only modified private roster cannot be used in place of
    // the already sealed order, even though numerical fees would match.
    let changed=small.clone()
    let a=changed.groups[0][0].clone();let b=changed.groups[0][1].clone()
    assert a.amount==2&&b.amount==2&&key(a)!=key(b)
    changed.groups[0][0]=b;changed.groups[0][1]=a
    assert bind_archive_compound_sweep(changed,f.bound,s,0,50350000) is .Err(.SourceOrder)
    // Never accept a raw detached schedule or a schedule against a
    // different roster. Only the internal generator can create the plan.
    assert compound_schedule_matches(small,small_plan.schedule,50350000)
    assert !compound_schedule_matches(small,source_plan.schedule,50350000)
    assert !compound_schedule_matches(changed,small_plan.schedule,50350000)
    let overlap=small_plan.schedule.clone();overlap.transactions[1].first=445
    assert !compound_schedule_matches(small,overlap,50350000)
    let wrong=small_plan.schedule.clone();wrong.transactions[2].input_value+=1
    assert !compound_schedule_matches(small,wrong,50350000)
    let .Ok(old)=archive_fixture(4996) else{assert false;return}
    assert bind_archive_compound_sweep(small,old.bound,s,0,50350000) is .Err(.WrongAnchor)
    let .Some(first)=key(rows[0]) else{assert false;return}
    let .Ok(single)=bind_archive_compound_roster(e,f.bound,s,[ArchiveRelayGroup{keys:[first]}]) else{assert false;return}
    assert bind_archive_compound_sweep(single,f.bound,s,0,0) is .Ok(.NoTransaction(.FewerThanTwo,0))
}
'''
out.write_text(src)
