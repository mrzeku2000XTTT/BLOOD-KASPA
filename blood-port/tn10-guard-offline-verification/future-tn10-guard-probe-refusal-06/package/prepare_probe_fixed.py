#!/usr/bin/env python3
"""One external pure public positive-probe correction; no compile or staging."""
import pathlib,sys,json,hashlib
sys.dont_write_bytecode=True
HERE=pathlib.Path(__file__).resolve().parent
W=HERE.parents[1]
OLD=W/'future-tn10-guard-offline-runner-04/package'
PREVIOUS=W/'future-tn10-guard-check-refusal-05/package'
H=lambda b:hashlib.sha256(b).hexdigest()
sys.path.insert(0,str(PREVIOUS))
import prepare_fixed
def verify_plan(port,prior):
    manifest=(PREVIOUS/'PACKAGE-SHA256.txt').read_bytes()
    assert H(manifest)=='cc1c23e4deb2cd02e7bad37af9d5656e2c396b921ee4e7b934a1ee32bb30b6c1'
    for line in manifest.decode().splitlines():
        h,f=line.split('  ',1);assert H((PREVIOUS/f).read_bytes())==h,f
    files,plan=prepare_fixed.verify_plan(port,prior)
    assert plan['stage_ledger_sha256']=='0511a0c43aaca6bcfe494e63244435f9f6924c59c32b980f82ecd3422bf6086d'
    old=b'namespace guardprivacy\npub fn probe()->u8{kaspa.captureguard.main()}\n'
    fixed=b'namespace guardprivacy\npub fn probe()->bool{let empty:Vec<u8>=[];kaspa.captureguard.decode_locator(empty).is_some()}\n'
    target='guardprivacy/probe.blood'
    assert files[target]==old and (HERE/'privacy_probe_fixed.blood').read_bytes()==fixed
    matrix=json.loads((OLD/'PROBE-MATRIX.json').read_text())
    assert matrix[0]['case']=='outside-positive-public-package-resolution' and matrix[0]['source']==old.decode()
    matrix[0]['source']=fixed.decode()
    assert matrix==json.loads((HERE/'PROBE-MATRIX.json').read_text())
    files[target]=fixed
    row=next(r for r in plan['files']if r['path']==target)
    plan['source_bytes']+=len(fixed)-row['bytes']
    row.update(sha256=H(fixed),bytes=len(fixed),source='one_external_positive_harness_fix/privacy_probe_fixed.blood')
    r=(HERE/'ACTUAL-SECOND-RECEIPT.json').read_bytes()
    assert H(r)=='3e6a795b48961e292cbebfbc0b4147ee8387e7bf67369488713cb7a62e32d266'
    plan['scope']='source-only external positive harness correction after actual isolated guard type-check passed, lint precheck refused service_wiring; no retry'
    plan['previous_stage_ledger_sha256']=plan['stage_ledger_sha256']
    plan['stage_ledger_sha256']=H(''.join(f"{q['sha256']}  {q['path']}\n"for q in plan['files']).encode())
    plan['actual_failed_lint_precheck_receipt_sha256']=H(r)
    assert plan==json.loads((HERE/'FIXED-PROBE-STAGE-PLAN.json').read_text())
    return files,plan
if __name__=='__main__':
    _,plan=verify_plan(pathlib.Path(sys.argv[1]),pathlib.Path(sys.argv[2]));print(json.dumps(plan,indent=2,sort_keys=True))
