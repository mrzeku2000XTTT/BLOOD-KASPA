#!/usr/bin/env python3
"""Read-only source diff from exact last checked stage; no execution."""
from pathlib import Path
import sys,hashlib,json,difflib
prior,recheck,out=map(Path,sys.argv[1:])
sha=lambda x:hashlib.sha256(x).hexdigest()
a=json.loads(recheck.read_text());assert sha(recheck.read_bytes())=='3d2e64b6b21a2326aafe4c9c1119a04e8c7dfc12b2fd3c243febef47f9f27886'
p=json.loads((prior/'FINAL-STAGED-SHA256.json').read_text());assert sha((prior/'FINAL-STAGED-SHA256.json').read_bytes())=='30b2249f82bcac24ffd23f5988323366cc0c086c6d6e2db5a3355d6164dc138d'
assert sha((prior/'VERIFICATION.json').read_bytes())=='5a75a3bb38cf3f023c0378d6517ceeb8b784ae3ad06f160dd51c8f7a9e311cfc'
before={};after={}
def old(n):
 text=(prior/'overlay'/n).read_text();assert sha(text.encode())==p[n],n;before[n]=text;return text
def rep(s,x,y):
 assert s.count(x)==1,x;return s.replace(x,y)
n='wallet-plan/compound_schedule.blood';s=old(n)
s=rep(s,'''// The trusted pure scheduler alone computes original standard SDK
// mass/fees/relay surplus. This separate private geometric check binds''','''// All numerical fields must equal the exact same existing trusted pure
// scheduler output, not merely balance under a fee cap. Keep the shared
// arithmetic owner; do NOT approximate or duplicate fee/storage rules.
priv fn same_compound_numeric_schedule(a:kaspa.wallet_relay_stage.Schedule,
    b:kaspa.wallet_relay_stage.Schedule)->bool{
    if a.original_input_count!=b.original_input_count||a.original_input_value!=b.original_input_value||
       a.stages!=b.stages||a.transactions.len()!=b.transactions.len()||
       a.aggregate_fee!=b.aggregate_fee||a.final_output!=b.final_output||
       a.aggregate_mass!=b.aggregate_mass{return false}
    for i in 0..a.transactions.len(){
        if a.transactions[i]!=b.transactions[i]{return false}
    }
    true
}
// The trusted pure scheduler alone computes original standard SDK
// mass/fees/relay surplus. This private exact comparison AND geometric check bind''')
s=rep(s,'''    schedule:kaspa.wallet_relay_stage.Schedule,cap:u64)->bool{''','''    schedule:kaspa.wallet_relay_stage.Schedule,rate:u64,cap:u64)->bool{''')
s=rep(s,'''    let .Ok(values)=compound_schedule_values(r) else{return false}
    let expected_stages''','''    let .Ok(values)=compound_schedule_values(r) else{return false}
    // Exact numeric recomputation protects a future internal caller from
    // accepting a balanced but altered fee or contextual-storage value.
    // No detached public schedule or new authority is introduced.
    let .Ok(.Complete(expected))=kaspa.wallet_relay_stage.plan_relay_sweep(values,.Devnet,rate,cap) else{return false}
    if !same_compound_numeric_schedule(schedule,expected){return false}
    let expected_stages''')
s=rep(s,'''if !compound_schedule_matches(roster,schedule,cap){return .Err(.Mismatch)}''','''if !compound_schedule_matches(roster,schedule,rate,cap){return .Err(.Mismatch)}''')
after[n]=s
n='wallet-plan/compound_schedule_tests.blood';s=old(n)
for name,scheme in [('small','small_plan.schedule'),('small','source_plan.schedule'),('changed','small_plan.schedule'),('small','overlap'),('small','wrong')]:
 term=f'compound_schedule_matches({name},{scheme},50350000)'
 s=rep(s,term,f'compound_schedule_matches({name},{scheme},0,50350000)')
s=rep(s,'''    assert !compound_schedule_matches(small,wrong,0,50350000)
    let .Ok(old)=archive_fixture(4996)''','''    assert !compound_schedule_matches(small,wrong,0,50350000)
    // These two test-only edits are conservation-balanced and could pass
    // the former geometry-only checker. They must refuse under the exact
    // shared-scheduler recomputation; no accepted/provisional tx exists.
    let altered_fee=small_plan.schedule.clone()
    altered_fee.transactions[0].fee-=1
    altered_fee.transactions[0].output_value+=1
    altered_fee.transactions[2].input_value+=1
    altered_fee.transactions[2].output_value+=1
    altered_fee.aggregate_fee-=1
    altered_fee.final_output+=1
    assert !compound_schedule_matches(small,altered_fee,0,50350000)
    let altered_storage=small_plan.schedule.clone()
    assert altered_storage.transactions[1].contextual_storage==1429&&altered_storage.transactions[1].standard_mass==1624
    altered_storage.transactions[1].contextual_storage=0
    assert !compound_schedule_matches(small,altered_storage,0,50350000)
    // Different integer rate is not interchangeable with the prior plan,
    // even if its old conserved fee also falls under the higher cap.
    assert !compound_schedule_matches(small,small_plan.schedule,101,60000000)
    let .Ok(old)=archive_fixture(4996)''')
after[n]=s
for n,t in after.items():
 f=out/'overlay'/n;f.parent.mkdir(parents=True,exist_ok=True);f.write_text(t)
(out/'exact-numeric-hardening.diff').write_text(''.join(''.join(difflib.unified_diff(before[n].splitlines(True),after[n].splitlines(True),fromfile='a/'+n,tofile='b/'+n))for n in sorted(after)))
r={'scope':'UNRUN private defense-in-depth exact numerical recomputation using same existing pure scheduler prior to geometry; no authority changes.',
   'previous_checked_stage_sha256':sha((prior/'FINAL-STAGED-SHA256.json').read_bytes()),'previous_check_receipt_sha256':sha((prior/'VERIFICATION.json').read_bytes()),'cross_review_sha256':sha(recheck.read_bytes()),
   'old_files':{n:sha(t.encode())for n,t in before.items()},'new_files':{n:sha(t.encode())for n,t in after.items()},
   'proposed_full_stage_inventory':{**p,**{n:sha(t.encode())for n,t in after.items()}},
   'new_typecheck_runs':0,'new_vm_tests':0,'new_native_tests':0,'all_new_tests_unrun':True}
(out/'PATCH-PINS.json').write_text(json.dumps(r,indent=2,sort_keys=True)+'\n')
print('Reconstructed exact two-file unrun private checker/test hardening')
