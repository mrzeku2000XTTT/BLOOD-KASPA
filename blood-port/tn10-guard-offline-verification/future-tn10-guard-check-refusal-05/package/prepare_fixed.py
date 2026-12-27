#!/usr/bin/env python3
"""One typed-empty test correction only; no compiler, no stage allocation default."""
import pathlib,sys,json,hashlib
sys.dont_write_bytecode=True
HERE=pathlib.Path(__file__).resolve().parent
W=HERE.parents[1]
OLD=W/'future-tn10-guard-offline-runner-04/package'
PRIOR=W/'future-tn10-pure-capture-guard-03/package'
H=lambda b:hashlib.sha256(b).hexdigest()
sys.path.insert(0,str(OLD))
import prepare_stage
def verify_plan(port,prior):
    manifest=(OLD/'PACKAGE-SHA256.txt').read_bytes()
    assert H(manifest)=='3049add757891bd8ef937bbe03945e0f6a8e0ed5ea27e047184e41ac3c0a5f17'
    for line in manifest.decode().splitlines():
        h,f=line.split('  ',1);assert H((OLD/f).read_bytes())==h,f
    files,plan=prepare_stage.verify_plan(port,prior)
    assert plan['stage_ledger_sha256']=='022c6e3ab164c5581ebba4ecec6ba4c27860e485ae85ea64394f91ffb6e15f3f'
    r=(HERE/'CHECK-REFUSAL-RECEIPT.json').read_bytes()
    assert H(r)=='4218102f5783b0ce8ec56af9f7d27f3d60fb33f709d9fa0cf11824a03386c884'
    old=files['capture-guard/guard_tests.blood'].decode()
    a='    for bad in [[],singleton,duplicate,zero]{'
    b='    let empty:Vec<u8>=[]\n    for bad in [empty,singleton,duplicate,zero]{'
    assert old.count(a)==1
    fixed=old.replace(a,b,1).encode()
    assert fixed==(HERE/'guard_tests_fixed.blood').read_bytes()
    target='capture-guard/guard_tests.blood'
    files[target]=fixed
    row=next(q for q in plan['files'] if q['path']==target)
    plan['source_bytes']+=len(fixed)-row['bytes']
    row.update(sha256=H(fixed),bytes=len(fixed),source='one_line_typed_test_fixture_fix/guard_tests_fixed.blood')
    plan['scope']='source-only narrow correction after actual isolated type-check refusal; no retry, lint, VM or native'
    plan['previous_stage_ledger_sha256']=plan['stage_ledger_sha256']
    plan['stage_ledger_sha256']=H(''.join(f"{q['sha256']}  {q['path']}\n"for q in plan['files']).encode())
    plan['actual_failed_check_receipt_sha256']=H(r)
    assert plan==json.loads((HERE/'FIXED-STAGE-PLAN.json').read_text())
    return files,plan
if __name__=='__main__':
    _,plan=verify_plan(pathlib.Path(sys.argv[1]),pathlib.Path(sys.argv[2]))
    print(json.dumps(plan,indent=2,sort_keys=True))
