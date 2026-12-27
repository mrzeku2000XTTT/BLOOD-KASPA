#!/usr/bin/env python3
"""Static exact runner-only correction and both workspace pins; no compilation."""
import pathlib,sys,json,hashlib,ast
sys.dont_write_bytecode=True
H=pathlib.Path(__file__).resolve().parent;W=H.parents[1]
S=W/'future-tn10-guard-split-library-08/package'
HSH=lambda b:hashlib.sha256(b).hexdigest()
m=(S/'PACKAGE-SHA256.txt').read_bytes()
assert HSH(m)=='393931c504b50ed13f366bdbd409a2e46acbaf670a563a6e452822753f872c41'
for l in m.decode().splitlines():
 p,n=l.split('  ',1);assert HSH((S/n).read_bytes())==p,n
receipt=(H/'ACTUAL-FOURTH-RECEIPT.json').read_bytes()
assert HSH(receipt)=='831a4cf817f412c80ea75741d23d7cb9456aa80777d3de3414154fcf34cdb703'
r=json.loads(receipt)
assert r['actual_rootless_typecheck_passed'] and r['actual_rootless_lint_passed'] and r['actual_rootless_lint_findings']==0
assert r['disabled_check_workspace_cache_failure'] and not r['disabled_typecheck_passed'] and not r['privacy_probes_run']
s=(S/'run_split.py').read_text()
changes=[
("cmd=[str(blood),'--db',str((runroot/'cache').resolve())]","cmd=[str(blood),'--db',str((runroot/'cache').resolve())]\n    # Blood binds each DB to one checkout root. Keep independent disabled\n    # root's tiny fresh cache in the same kernel-capped tmpfs; never copy old caches.\n    disabled_cmd=[str(blood),'--db',str((runroot/'cache-disabled').resolve())]"),
("step('03b-disabled-check',cmd+['check','app']","step('03b-disabled-check',disabled_cmd+['check','app']"),
("step('03c-disabled-lint',cmd+['lint','app']","step('03c-disabled-lint',disabled_cmd+['lint','app']"),
("step('05-disabled-vm',cmd+['test','app','--engine','vm']","step('05-disabled-vm',disabled_cmd+['test','app','--engine','vm']"),
("step('06-disabled-native-one',cmd+['test','app','--engine','native']","step('06-disabled-native-one',disabled_cmd+['test','app','--engine','native']"),
("step('07-disabled-standalone-build',cmd+['build','kaspa.capturedisabled.main'","step('07-disabled-standalone-build',disabled_cmd+['build','kaspa.capturedisabled.main'")]
for a,b in changes:
 assert s.count(a)==1,a;s=s.replace(a,b,1)
f=(H/'run_split_db_fixed.py').read_text()
assert f==s
tree=ast.parse(f)
expected={'03b-disabled-check','03c-disabled-lint','05-disabled-vm','06-disabled-native-one','07-disabled-standalone-build'}
disabled=set();pure=set()
for n in ast.walk(tree):
 if isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id=='step' and len(n.args)>=2:
  label=n.args[0].value if isinstance(n.args[0],ast.Constant) else None
  if isinstance(n.args[1],ast.BinOp) and isinstance(n.args[1].left,ast.Name):
   base=n.args[1].left.id
   if base=='disabled_cmd':
    assert label in expected and len(n.args)==4 and ast.unparse(n.args[3])=="stage / 'disabled'",label
    disabled.add(label)
   elif base=='cmd':
    assert label not in expected;pure.add(label or 'dynamic pure probe/VM')
assert disabled==expected
assert "disabled_cmd=[str(blood),'--db',str((runroot/'cache-disabled').resolve())]"in f
assert "cmd=[str(blood),'--db',str((runroot/'cache').resolve())]"in f
sys.path.insert(0,str(S))
import prepare_split
_,plan=prepare_split.verify_plan(W/'node-wave6-63a056f/blood-port',W/'future-tn10-pure-capture-guard-03/package')
assert plan['stage_ledger_sha256']=='bdb8906cbb937e4d9c46f2dadb343504b0b752b6ea1c2469aca279c7375884f6'
print(json.dumps({'scope':'static AST/source/pin check, no compiler/runtime',
 'source_stage_unchanged':True,'stage_ledger_sha256':plan['stage_ledger_sha256'],'stage_files':plan['source_files'],
 'runner_sha256':HSH(f.encode()),'actual_previous_receipt_sha256':HSH(receipt),'disabled_db_steps':sorted(disabled),
 'pure_db_steps':sorted(pure),'isolated_cap_bytes':268435456,'new_db_inside_same_cap':True,'source_stage_duplicate':False,
 'blood_compile':False,'network':False,'authority':False},indent=2,sort_keys=True))
