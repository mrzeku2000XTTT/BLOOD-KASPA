#!/usr/bin/env python3
"""Pinned integration over exact parent snapshot and the earlier iterator source."""
from pathlib import Path
import hashlib,sys,subprocess,shutil
h=Path(__file__).resolve().parent
pkg,old=map(lambda p:Path(p).resolve(),sys.argv[1:])
ws=pkg.parent
def file(path,want):
    b=path.read_bytes()
    if hashlib.sha256(b).hexdigest()!=want:raise SystemExit(f'Unexpected pinned file: {path}')
    return b.decode()
entry=file(pkg/'entry.blood','6074221f964813755df0852d2491b3c19577975800a662932be8420c6fac7897')
sdk=old/'wallet-versioned-mass-estimate'
m=file(sdk/'package.blood','722f59dc0326c93fc338bb34ca86062e934e398b3520e6544e05c123a64b4a7e')
v=file(sdk/'estimate.blood','ee3ece2c3ccf3984e9ec2f32cb14ee473dd6b80223462b5466d07ca9bf49c72c')
subprocess.run([sys.executable,str(h/'activate-iterator.py'),str(pkg)],check=True)
def replace(s,a,b):
    assert s.count(a)==1,a
    return s.replace(a,b)
sel=(pkg/'selection.blood').read_text()
sel=replace(sel,'priv estimate:Estimate,priv total:u64','priv estimate:Estimate,priv budget:FeeQuote,priv rate:u64,priv total:u64')
# Replace the prior redundant estimator with the canonical versioned SDK code.
# Keep the distinct 10,000-parameter historic archive storage calculation.
left=sel.index('pub fn estimate_v0(');right=sel.index('priv fn candidate_intake(')
sel=sel[:left]+'''pub fn estimate_v0(input_amounts:[u64],input_script_lengths:[u64],output_amounts:[u64],output_script_lengths:[u64])->Result<Estimate,Error>{
    if input_amounts.len()==0||input_amounts.len()>128||input_amounts.len()!=input_script_lengths.len()||
       output_amounts.len()==0||output_amounts.len()>2||output_amounts.len()!=output_script_lengths.len(){return .Err(.Bounds)}
    let ins:Vec<kaspa.mass.Cell>=[];let outs:Vec<kaspa.mass.Cell>=[]
    let sdk_ins:Vec<kaspa.wallet_mass_estimate.Input>=[];let sdk_outs:Vec<kaspa.wallet_mass_estimate.Output>=[]
    for j in 0..input_amounts.len(){
        if input_script_lengths[j]!=34{return .Err(.UnsupportedScript)}
        ins.push(kaspa.mass.Cell{amount:input_amounts[j],plurality:1})
        sdk_ins.push(kaspa.wallet_mass_estimate.Input{witness_bytes:0,commitment:.Sigops(1),amount:input_amounts[j],prior_script_bytes:34,covenant:false})
    }
    for j in 0..output_amounts.len(){
        let n=output_script_lengths[j]
        if n!=34&&n!=35{return .Err(.UnsupportedScript)}
        let .Some(k)=kaspa.mass.plurality(n,false) else{return .Err(.Amount)}
        outs.push(kaspa.mass.Cell{amount:output_amounts[j],plurality:k})
        sdk_outs.push(kaspa.wallet_mass_estimate.Output{value:output_amounts[j],script_bytes:n,covenant:false})
    }
    let .Ok(sdk)=kaspa.wallet_mass_estimate.estimate(0,sdk_ins,sdk_outs,0,1,0) else{return .Err(.Amount)}
    let .Some(historical)=kaspa.mass.calculate(false,ins,outs,10000) else{return .Err(.Amount)}
    .Ok(Estimate{estimated_size:sdk.full.estimated_bytes,compute:sdk.full.compute,transient:sdk.full.transient,
        min_relay_fee:sdk.min_relay_heuristic,archive_storage:historical,sdk_storage:sdk.storage_exact})
}
'''+sel[right:]
needle='pub fn select_unsigned(e:Eligible,b:kaspa.historical_indexed.Bound,s:kaspa.utxo_availability.FullState,p:Payment)->Result<Plan,Error>{'
sel=replace(sel,needle,needle+'''
    select_unsigned_with_budget(e,b,s,p,FeeBudget{sompi_per_mass:0,priority_sompi:0})
}
pub fn select_unsigned_with_budget(e:Eligible,b:kaspa.historical_indexed.Bound,s:kaspa.utxo_availability.FullState,p:Payment,budget:FeeBudget)->Result<Plan,Error>{
    if !valid_budget(budget)||budget.priority_sompi>p.explicit_fee{return .Err(.FeeCap)}''')
sel=replace(sel,'let est=estimate_v0(amounts,scripts,oa,ol)?\n        if est.compute>500000||est.transient>1000000||est.archive_storage>500000||est.sdk_storage>500000||p.explicit_fee<est.min_relay_fee{continue}', '''
        let est=estimate_v0(amounts,scripts,oa,ol)?
        if standard_mass(est)>500000||est.archive_storage>500000{continue}
        let pricing=quote_fee(est,budget)?
        if p.explicit_fee<pricing.total_floor{continue}'''.strip())
sel=replace(sel,'estimate:est,total:sum','estimate:est,budget:pricing,rate:budget.sompi_per_mass,total:sum')

(pkg/'selection.blood').write_text(sel)
# Preserve old arguments; rate-aware command consumes two additional positional integers, never silently raises fee.
entry=replace(entry,'    if a.len()>=11&&a[0]=="archive-plan"{','    if (a.len()>=11&&a[0]=="archive-plan")||(a.len()>=13&&a[0]=="archive-plan-budget"){')
entry=replace(entry,'''        let priorities:Vec<kaspa.utxo_availability.Key>=[]
        for j in 11..a.len()''','''        let policy=FeeBudget{sompi_per_mass:0,priority_sompi:0}
        let start:u64=11
        if a[0]=="archive-plan-budget"{
            let .Some(rate)=number(a[11]) else{return error(.FeeCap)}
            let .Some(priority_fee)=number(a[12]) else{return error(.FeeCap)}
            policy.sompi_per_mass=rate;policy.priority_sompi=priority_fee;start=13
            if !valid_budget(policy)||policy.priority_sompi>fee{return error(.FeeCap)}
        }
        let priorities:Vec<kaspa.utxo_availability.Key>=[]
        for j in start..a.len()''')
entry=replace(entry,'select_unsigned(e,root.bound,root.state,p)','if a[0]=="archive-plan"{select_unsigned(e,root.bound,root.state,p)}else{select_unsigned_with_budget(e,root.bound,root.state,p,policy)}')
entry=replace(entry,'let e=p.eligible\n    .Ok(', 'let e=p.eligible;let b=p.budget\n    .Ok(')
tail=r'\"historicalStorageMass\":${s.archive_storage}'
entry=replace(entry,tail,r'\"feeBudget\":{\"standardMass\":${b.exact_standard_mass},\"rateSompiPerMass\":${p.rate},\"relayFloorSompi\":\"${b.relay_floor}\",\"rateFloorSompi\":\"${b.rate_floor}\",\"prioritySompi\":\"${b.priority_sompi}\",\"requiredFloorSompi\":\"${b.total_floor}\",\"liveFeeQuote\":false},'+tail)
entry=replace(entry,r'[txid:index ...]\ncurrent-plan',r'[txid:index ...]\narchive-plan-budget <existing-prefix> <4996|5000> <watch-token> <recipient> <watched-change> <amount-sompi> <fixed-fee-sompi> <fee-ceiling-sompi> <smallest|largest> <max-inputs> <rate-sompi-per-mass> <priority-sompi> [txid:index ...]\ncurrent-plan')
(pkg/'entry.blood').write_text(entry)
shutil.copyfile(h/'budget.blood',pkg/'budget.blood')
shutil.copyfile(h/'budget_tests.blood',pkg/'budget_tests.blood')
man=pkg/'package.blood'
man.write_text(replace(man.read_text(),'deps:[','deps:[Dep{name:"kaspa_wallet_versioned_mass_estimate"},'))
p=ws/'wallet-versioned-mass'
p.mkdir()
(p/'package.blood').write_text(m);(p/'estimate.blood').write_text(v)
cfg=ws/'workspace.blood';cfg.write_text(replace(cfg.read_text(),'"wallet-iterator"','"wallet-iterator","wallet-versioned-mass"'))
