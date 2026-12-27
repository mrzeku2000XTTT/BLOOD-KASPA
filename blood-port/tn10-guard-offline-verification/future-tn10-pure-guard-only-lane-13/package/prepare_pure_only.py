#!/usr/bin/env python3
"""Exact rootless pure-workspace subset, no disabled package or second cache."""
import pathlib,sys,json,hashlib,re
sys.dont_write_bytecode=True
HERE=pathlib.Path(__file__).resolve().parent;W=HERE.parents[1]
S=W/'future-tn10-guard-split-library-08/package'
D=W/'future-tn10-guard-disabled-runtime-12/package'
OLD=W/'future-tn10-guard-offline-runner-04/package'
H=lambda b:hashlib.sha256(b).hexdigest()
sys.path.insert(0,str(S))
import prepare_split
sys.path.insert(0,str(OLD))
from prepare_stage import materialize,stage_verify
def manifest(root,pin):
    m=(root/'PACKAGE-SHA256.txt').read_bytes();assert H(m)==pin
    for line in m.decode().splitlines():
        h,f=line.split('  ',1);assert H((root/f).read_bytes())==h,f
def source_map(port,prior):
    manifest(S,'393931c504b50ed13f366bdbd409a2e46acbaf670a563a6e452822753f872c41')
    manifest(D,'89c099fd1b7ff435607d83c78528cfb50684bf68fdedba7ba20070beb1597702')
    allfiles,oldplan=prepare_split.verify_plan(port,prior)
    assert oldplan['stage_ledger_sha256']=='bdb8906cbb937e4d9c46f2dadb343504b0b752b6ea1c2469aca279c7375884f6'
    actual=json.loads((D/'ACTUAL-SIXTH-RECEIPT.json').read_text())
    assert actual['disabled_vm_tests_passed']==actual['disabled_native_tests_passed']==1
    assert not actual['disabled_standalone_exit3_verified'] and actual['results'][-1]['monitor_stop']=='private capped tmpfs stop reserve'
    files={p:b for p,b in allfiles.items()if p.startswith('pure/')}
    rows=[r for r in oldplan['files']if r['path'].startswith('pure/')]
    removed=[r for r in oldplan['files']if r['path'].startswith('disabled/')]
    assert len(rows)==34 and len(removed)==4 and len(files)==34
    assert all(H(files[r['path']])==r['sha256'] and len(files[r['path']])==r['bytes']for r in rows)
    assert (HERE/'PROBE-MATRIX.json').read_bytes()==(S/'PROBE-MATRIX.json').read_bytes()
    for p,b in files.items():
        assert p.startswith('pure/') and not re.search(rb'\b(?:pub\s+)?fn\s+main\s*\(',b),p
        if p.endswith('package.blood'):
            assert not re.search(rb'\bentry\s*:',b) and re.search(rb'caps\s*:\s*\[\s*\]',b),p
    plan={'scope':'distinct pure-only rootless workspace source subset; disabled gate separately recorded; no retry of combined stopped lane',
      'previous_combined_stage_ledger_sha256':oldplan['stage_ledger_sha256'],'prior_disabled_runtime_manifest':'89c099fd1b7ff435607d83c78528cfb50684bf68fdedba7ba20070beb1597702',
      'stage_ledger_sha256':H(''.join(f"{q['sha256']}  {q['path']}\n"for q in rows).encode()),
      'source_files':len(rows),'source_bytes':sum(q['bytes']for q in rows),'files':rows,'omitted_disabled_workspace_files':removed,
      'pure_workspace':'pure','pure_members':oldplan['pure_members'],'fresh_guard_test_names':oldplan['fresh_guard_test_names'],
      'library_test_count_unrun':26,'private_probe_count_unrun':8,'test_count_unrun':26,'disabled_workspace_present':False,
      'blood_compile':False,'network':False,'authority':False}
    return files,plan
def verify_plan(port,prior):
    files,plan=source_map(port,prior);assert plan==json.loads((HERE/'PURE-ONLY-STAGE-PLAN.json').read_text());return files,plan
if __name__=='__main__':
    port=pathlib.Path(sys.argv[1]);prior=pathlib.Path(sys.argv[2])
    _,plan=source_map(port,prior)if '--make-plan'in sys.argv else verify_plan(port,prior)
    print(json.dumps(plan,indent=2,sort_keys=True))
