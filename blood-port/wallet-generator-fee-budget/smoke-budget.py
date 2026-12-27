#!/usr/bin/env python3
"""Extra real native CLI checks run against the exact same archived fixtures, no wallet."""
from pathlib import Path
import json,hashlib,subprocess,sys,tempfile
exe,seed,base,manifest=map(Path,sys.argv[1:])
root=base/'wallet-plan-smoke'
d=Path(tempfile.mkdtemp(prefix='budget-archive-',dir=root))
prefix=d/'private-public-fixture'
m=json.loads(manifest.read_text());w, dest, token=m['watch'],m['recipient'],m['token']
checks=[]
def tree():
    return {str(p.relative_to(d)):hashlib.sha256(p.read_bytes()).hexdigest()for p in d.rglob('*')if p.is_file()}
def run(prog,args,rc,error=None):
    res=subprocess.run([str(prog),*map(str,args)],text=True,capture_output=True,cwd=root,timeout=300)
    assert res.returncode==rc,(args[0],res.returncode,res.stdout[:200],res.stderr[:300])
    checks.append([prog.name,str(args[0]) if prog==exe else "provision-"+str(args[1]),rc])
    if rc!=0:
        assert not res.stdout.strip() and res.stderr.strip()
        if error is not None:assert res.stderr.strip()==error,(args,res.stderr,error)
    return res
for row in [4996,5000]:
    run(seed,[prefix,row],0)
    initial=tree()
    for v in [z for z in m['vectors'] if z['row']==row]:
        e=v['estimate'];mass=max(e['compute'],(e['transient']+1)//2,e['sdk_storage']);relay=e['min_relay_fee']
        assert mass==3154 and relay==315400
        args=[prefix,row,token,dest,w,v['amount'],v['fee'],v['fee'],v['order'],2]
        base_j=json.loads(run(exe,['archive-plan',*args,*v['priority']],0).stdout)
        assert base_j['canonicalUnsignedHex']==v['unsigned_hex']and base_j['unsignedTransactionId']==v['id']
        quote=base_j.pop('feeBudget')
        assert quote==dict(standardMass=mass,rateSompiPerMass=0,relayFloorSompi=str(relay),rateFloorSompi="0",prioritySompi="0",requiredFloorSompi=str(relay),liveFeeQuote=False)
        for rate,priority in [(0,1000000-relay),(100,1000000-relay),(300,1000000-300*mass)]:
            a=json.loads(run(exe,['archive-plan-budget',*args,rate,priority,*v['priority']],0).stdout)
            total=max(rate*mass,relay)+priority
            q=a.pop('feeBudget')
            assert a==base_j and total==v['fee']
            assert q==dict(standardMass=mass,rateSompiPerMass=rate,relayFloorSompi=str(relay),rateFloorSompi=str(rate*mass),prioritySompi=str(priority),requiredFloorSompi=str(total),liveFeeQuote=False)
            assert a['ownershipVerified'] is False and a['signaturesVerified'] is False and a['liveAdmissionAllowed'] is False
            run(exe,['archive-plan-budget',*args,rate,priority+1,*v['priority']],2,'No deterministic prefix under fee, mass and dust constraints')
        run(exe,['archive-plan-budget',*args,1000001,0,*v['priority']],2,'Explicit fee or fee ceiling invalid')
        run(exe,['archive-plan-budget',*args,'0.1',0,*v['priority']],2,'Explicit fee or fee ceiling invalid')
        run(exe,['archive-plan-budget',*args,300,1000001,*v['priority']],2,'Explicit fee or fee ceiling invalid')
        assert tree()==initial,'read-only fixture was mutated'
print(json.dumps(dict(budget_cli_subprocess_checks=len(checks),new_budget_requests=sum(c[1]=='archive-plan-budget'for c in checks),
   archive_drafts_checked=len(m['vectors']),equal_fee_floor_successes=3*len(m['vectors']),one_sompi_below_refused=3*len(m['vectors']),
   unchanged_canonical_unsigned=True,unchanged_archive_files=True,all_live_authority_false=True,exact_integer_rate_reference=True,checks=checks),indent=2))
