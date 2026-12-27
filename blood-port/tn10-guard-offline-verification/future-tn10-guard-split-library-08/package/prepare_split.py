#!/usr/bin/env python3
"""Exact in-memory rootless library + independent disabled binary workspace plan."""
import pathlib,sys,json,hashlib,re
sys.dont_write_bytecode=True
HERE=pathlib.Path(__file__).resolve().parent
W=HERE.parents[1]
PREVIOUS=W/'future-tn10-guard-probe-refusal-06/package'
RECEIPT=W/'future-tn10-guard-unwired-lint-07/package'
OLD=W/'future-tn10-guard-offline-runner-04/package'
H=lambda b:hashlib.sha256(b).hexdigest()
sys.path.insert(0,str(PREVIOUS))
import prepare_probe_fixed
sys.path.insert(0,str(OLD))
from prepare_stage import materialize,stage_verify
def manifest(root,expected):
    m=(root/'PACKAGE-SHA256.txt').read_bytes();assert H(m)==expected
    for line in m.decode().splitlines():
        h,f=line.split('  ',1);assert H((root/f).read_bytes())==h,f
def source_map(port,prior):
    manifest(PREVIOUS,'eb339e41e6bce38d3d3e4ce988ada7df4139685dd899b6013996ffeb683a3976')
    manifest(RECEIPT,'fea9213f7c591b2ce6e95b8a93b2f01b89bbb0c583eedafdb9fca392025e7a58')
    previous,oldplan=prepare_probe_fixed.verify_plan(port,prior)
    assert oldplan['stage_ledger_sha256']=='dd3c51610d61182591b6f40aefcb625b07a0c450939b41ff12a0f6f6c0cab693'
    files={'pure/'+p:b for p,b in previous.items()}
    origins={'pure/'+r['path']:r['source'] for r in oldplan['files']}
    # Library root removal and moving unchanged unconditional refusal assertion
    # into independent no-capability executable test. No guard logic changed.
    desc=previous['capture-guard/package.blood'].decode();a=' entry:"kaspa.captureguard.main"\n'
    assert desc.count(a)==1
    replacements={
      'pure/capture-guard/package.blood':('library_package.blood',desc.replace(a,'',1)),
      'pure/capture-guard/guard.blood':('library_guard.blood',previous['capture-guard/guard.blood'].decode().replace(
        '// Executable entry deliberately disabled. No CLI flags, env or transport.\npub fn main()->u8{3}\n',
        '// Rootless pure library. Disabled executable lives in a separate workspace;\n// no program root, CLI flags, environment or transport in this package.\n',1)),
      'pure/capture-guard/guard_tests.blood':('library_guard_tests.blood',previous['capture-guard/guard_tests.blood'].decode().replace(
        'test "disabled executable, private fixture constructor exact domain and time"{\n    assert main()==3\n',
        'test "rootless private fixture constructor exact domain and time"{\n',1))}
    for dest,(name,text) in replacements.items():
        assert (HERE/name).read_text()==text
        files[dest]=text.encode();origins[dest]='split_overlay/'+name
    for dest,name in [('disabled/workspace.blood','disabled_workspace.blood'),('disabled/app/package.blood','disabled_package.blood'),
                      ('disabled/app/main.blood','disabled_main.blood'),('disabled/app/main_tests.blood','disabled_main_tests.blood')]:
        files[dest]=(HERE/name).read_bytes();origins[dest]='split_overlay/'+name
    assert files['disabled/app/package.blood']==b'Package{name:"kaspa_tn10_disabled_entry",src:".",entry:"kaspa.capturedisabled.main",caps:[],deps:[]}\n'
    assert files['disabled/app/main.blood']==b'// Deliberately disabled executable; no live or test-only guard dependency.\nnamespace kaspa.capturedisabled\npub fn main()->u8{3}\n'
    assert files['disabled/app/main_tests.blood']==b'namespace kaspa.capturedisabled\ntest "standalone disabled entry always refuses"{assert main()==3}\n'
    assert files['disabled/workspace.blood']==b'Workspace {members: ["app"],toolchain:"0.0.22"}\n'
    matrix=json.loads((PREVIOUS/'PROBE-MATRIX.json').read_text())
    for p in matrix:p['target']='pure/'+p['target']
    assert matrix==json.loads((HERE/'PROBE-MATRIX.json').read_text())
    # Actual shipped compiler guide confirms warning is binary-root reachability.
    traps=(W/'blood-toolchain-resume/release/share/skill/references/traps.md').read_bytes()
    verify=(port/'pow-validation/VERIFICATION.md').read_bytes()
    assert H(traps)=='f181572f1dbd43c7aa734e48e0eae61b7463980589b02747b0d43d8d3f3e59b5'
    assert b'in binary packages' in traps and b'unwired_export' in traps
    assert H(verify)=='7107300c7f940e3ca2fb17d2c9ea7db2b185466c6eaa96c190379dece45e74de' and b'ok: 0 lint findings' in verify
    pure_tests=[];disabled_tests=[]
    for p,b in files.items():
        if p.startswith('pure/'):
            assert not re.search(rb'\b(?:pub\s+)?fn\s+main\s*\(',b),p
            if p.endswith('package.blood'):assert not re.search(rb'\bentry\s*:',b),p
        if p.endswith('package.blood'):assert re.search(rb'caps\s*:\s*\[\s*\]',b),p
        names=re.findall(rb'^test\s+"([^"]+)"',b,re.M)
        (pure_tests if p.startswith('pure/') else disabled_tests).extend(x.decode()for x in names)
    assert len(pure_tests)==26 and len(set(pure_tests))==26 and len(disabled_tests)==1
    rows=[{'path':p,'sha256':H(b),'bytes':len(b),'source':origins[p]}for p,b in sorted(files.items())]
    ledger=H(''.join(f"{q['sha256']}  {q['path']}\n"for q in rows).encode())
    plan={'scope':'source-only separate pure rootless library and independent disabled no-capability executable; no compiler or runtime',
      'previous_stage_ledger_sha256':oldplan['stage_ledger_sha256'],'actual_lint_receipt_manifest':'fea9213f7c591b2ce6e95b8a93b2f01b89bbb0c583eedafdb9fca392025e7a58',
      'compiler_guide_sha256':H(traps),'prior_rootless_pow_verification_sha256':H(verify),
      'stage_ledger_sha256':ledger,'source_files':len(rows),'source_bytes':sum(q['bytes']for q in rows),'files':rows,
      'pure_workspace':'pure','pure_members':oldplan['workspace_members'],'independent_disabled_workspace':'disabled','disabled_members':['app'],
      'fresh_guard_test_names':sorted(pure_tests),'library_test_count_unrun':26,'disabled_test_names':disabled_tests,'disabled_test_count_unrun':1,
      'private_probe_count_unrun':len(matrix),'test_count_unrun':27,'blood_compile':False,'network':False,'authority':False}
    return files,plan
def verify_plan(port,prior):
    files,plan=source_map(port,prior);assert plan==json.loads((HERE/'SPLIT-STAGE-PLAN.json').read_text())
    return files,plan
if __name__=='__main__':
    port=pathlib.Path(sys.argv[1]);prior=pathlib.Path(sys.argv[2])
    _,plan=source_map(port,prior) if '--make-plan'in sys.argv else verify_plan(port,prior)
    print(json.dumps(plan,indent=2,sort_keys=True))
