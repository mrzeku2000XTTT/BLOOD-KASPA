#!/usr/bin/env python3
"""Static exact matcher transform and actual log classification; no compiler."""
import ast,copy,pathlib,sys,json,hashlib,re
sys.dont_write_bytecode=True
HERE=pathlib.Path(__file__).resolve().parent;W=HERE.parents[1]
PREVIOUS=W/'future-tn10-guard-split-db-refusal-09/package'
S=W/'future-tn10-guard-split-library-08/package'
H=lambda b:hashlib.sha256(b).hexdigest()
m=(PREVIOUS/'PACKAGE-SHA256.txt').read_bytes()
assert H(m)=='fd2e720edb84fc68d1983ff8b4512295352945f385e80747ff3c5c4163f06dac'
for line in m.decode().splitlines():
 h,f=line.split('  ',1);assert H((PREVIOUS/f).read_bytes())==h,f
old=(PREVIOUS/'run_split_db_fixed.py').read_text()
new=(HERE/'run_private_diag_fixed.py').read_text()
a="return rc!=0 and re.search(q['required_diagnostic_regex'],msg) is not None and q['required_symbol'] in msg"
i=new.index("if rc!=0 and re.search(q['required_diagnostic_regex'],msg)");j=new.index("\n                package=",i)
replacement=new[i:j]
assert old.count(a)==1 and old.replace(a,replacement,1)==new
# Parse actual changed function only, no runner import/call.
tree=ast.parse(new)
fn=next(n for n in ast.walk(tree)if isinstance(n,ast.FunctionDef)and n.name=='judge')
nodes=ast.Module(body=[copy.deepcopy(fn)],type_ignores=[])
ast.fix_missing_locations(nodes)
matrix=json.loads((S/'PROBE-MATRIX.json').read_text())
bycase={q['case']:q for q in matrix}
ns={'re':re,'q':matrix[1],'check_ok':lambda rc,msg:rc==0 and 'ok: check' in msg}
exec(compile(nodes,'diagnostic_only','exec'),ns)
judge=ns['judge']
actual=(HERE/'EXACT-FIRST-PRIVATE-REFUSAL.txt').read_text()
assert H(actual.encode())=='1a3a7f6399754ad9ae4df121bc9d1f784ec17c31ba3f1cd34d31dc24df24641f'
r=json.loads((HERE/'ACTUAL-FIFTH-RECEIPT.json').read_text())
assert r['actual_private_guard_type_refused'] and not r['matcher_acceptance'] and not r['private_suite_passed']
assert r['actual_pure_lint_findings']==r['actual_disabled_lint_findings']==0 and r['actual_public_positive_probe_passed']
q=bycase['outside-private-guard-type']
controls=[
 ('actual exact Guard denial',1,actual,q,True),
 ('wrong Guard diagnostic code',1,actual.replace('unbound_name','type_mismatch'),q,False),
 ('wrong name in diagnostic, Guard only source tail',1,actual.replace('unbound_name: kaspa.captureguard.Guard','unbound_name: kaspa.captureguard.Other'),q,False),
 ('prefixed name impostor',1,actual.replace('unbound_name: kaspa.captureguard.Guard','unbound_name: kaspa.captureguard.GuardOther'),q,False),
 ('different source file',1,actual.replace('guardprivacy/probe.blood','other/probe.blood'),q,False),
 ('extra rejected definition',1,actual+'[check] rejected type_mismatch: unrelated at other:1:1\n',q,False),
 ('extra unrelated error',1,actual+'error: unrelated\n',q,False),
 ('nonzero unrelated exit2',2,actual,q,False),
 ('unexpected exit0',0,actual,q,False),
 ('cannot pass same denial as token case',1,actual,bycase['outside-private-token-type'],False),
 ('cannot pass unbound as move case',1,actual,bycase['inside-owner-token-reuse-after-move'],False),
 ('positive public resolution',0,'ok: check\n',matrix[0],True),
 ('public resolution negative is not private success',1,actual,matrix[0],False)]
for label,rc,msg,case,want in controls:assert judge(rc,msg,case)==want,label
# Other exact-name categories are expected diagnostic shapes, not real compiler results.
for name,code in [
 ('outside-private-token-type','kaspa.captureguard.NextWire'),
 ('outside-private-start','kaspa.captureguard.start_for_fixture'),
 ('outside-private-wire-getter','kaspa.captureguard.next_wire_bytes'),
 ('same-spelling-namespace-other-package-not-owner','start_for_fixture'),
 ('same-spelling-namespace-other-package-not-owner','kaspa.captureguard.start_for_fixture')]:
    q=bycase[name];msg=f'[load] rejected unbound_name: {code} (guardprivacy/probe.blood) at guardprivacy/probe.blood:2:16\n'
    assert judge(1,msg,q) and not judge(1,msg.replace(code,code+'Other'),q)
sys.path.insert(0,str(S))
import prepare_split
_,plan=prepare_split.verify_plan(W/'node-wave6-63a056f/blood-port',W/'future-tn10-pure-capture-guard-03/package')
assert plan['stage_ledger_sha256']=='bdb8906cbb937e4d9c46f2dadb343504b0b752b6ea1c2469aca279c7375884f6'
print(json.dumps({'scope':'static AST and diagnostic matcher only, no compiler or runtime',
 'actual_one_private_refusal_matches_corrected_exact_code_symbol':True,'actual_previous_harness_refused_acceptance':True,
 'actual_log_sha256':H(actual.encode()),'runner_sha256':H(new.encode()),'diagnostic_controls_passed':len(controls)+10,
 'other_expected_private_diagnostic_shapes_synthetic_only':True,'stage_ledger_sha256':plan['stage_ledger_sha256'],
 'stage_source_unchanged':True,'blood_compile':False,'vm_native':False,'authority':False,'network':False},indent=2,sort_keys=True))
