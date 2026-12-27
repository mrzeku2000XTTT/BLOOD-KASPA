#!/usr/bin/env python3
"""Exact runner-only pure gate subset; disabled app separately verified."""
import pathlib,sys,json,hashlib,ast
sys.dont_write_bytecode=True
HERE=pathlib.Path(__file__).resolve().parent;W=HERE.parents[1]
R=W/'future-tn10-guard-reordered-lane-11/package'
H=lambda b:hashlib.sha256(b).hexdigest()
m=(R/'PACKAGE-SHA256.txt').read_bytes()
assert H(m)=='21ee2312e5f7594b7f8785561f09f972f1c7ae68831ec20edcf43f9a2e22b8f8'
for l in m.decode().splitlines():
 h,f=l.split('  ',1);assert H((R/f).read_bytes())==h,f
old=(R/'run_reordered.py').read_text();new=old
changes=[
('from prepare_split import HERE,verify_plan,materialize,stage_verify','from prepare_pure_only import HERE,verify_plan,materialize,stage_verify'),
("    # Blood binds each DB to one checkout root. Keep independent disabled\n    # root's tiny fresh cache in the same kernel-capped tmpfs; never copy old caches.\n    disabled_cmd=[str(blood),'--db',str((runroot/'cache-disabled').resolve())]\n",''),
("'library_vm_groups_passed':0,'library_native_groups_passed':0,'disabled_vm_tests_passed':0,\n        'disabled_native_tests_passed':0,'disabled_standalone_exit3_verified':False,","'library_vm_groups_passed':0,'library_native_groups_passed':0,'disabled_workspace_present':False,"),
("        step('03b-disabled-check',disabled_cmd+['check','app'],check_ok,stage/'disabled')\n        step('03c-disabled-lint',disabled_cmd+['lint','app'],lint_ok,stage/'disabled')\n",''),
("        if a.phase in ('vm','all','native'):\n            step('05-disabled-vm',disabled_cmd+['test','app','--engine','vm'],lambda r,m:r==0 and parse_counts(m,1),stage/'disabled')\n            receipt['disabled_vm_tests_passed']=1;save()\n        if a.phase in ('native','all'):\n            step('06-disabled-native-one',disabled_cmd+['test','app','--engine','native'],lambda r,m:r==0 and parse_counts(m,1),stage/'disabled')\n            receipt['disabled_native_tests_passed']=1;save()\n            binary=runroot/'disabled-entry'\n            step('07-disabled-standalone-build',disabled_cmd+['build','kaspa.capturedisabled.main','--release','-o',str(binary.resolve())],lambda r,m:r==0 and 'ok: built' in m,stage/'disabled')\n            assert binary.is_file() and os.access(binary,os.X_OK)\n            receipt['disabled_binary_sha256']=sha(binary);save()\n            step('08-disabled-standalone-exit',[str(binary.resolve())],lambda r,m:r==3 and not m,stage/'disabled')\n            receipt['disabled_standalone_exit3_verified']=True;save()\n",''),
("        receipt['disabled_vm_expected_groups']=1 if a.phase in ('vm','all','native') else 0\n",''),
("        receipt['disabled_native_expected_groups']=1 if a.phase in ('native','all') else 0\n",'')]
for a,b in changes:
 assert new.count(a)==1,a;new=new.replace(a,b,1)
assert 'disabled_cmd' not in new and 'cache-disabled' not in new and "stage/'disabled'" not in new and 'kaspa.capturedisabled.main' not in new
assert new.count("'--db'")==1
ot=ast.parse(old);nt=ast.parse(new)
def judge(t):return next(n for n in ast.walk(t)if isinstance(n,ast.FunctionDef) and n.name=='judge')
assert ast.dump(judge(ot),include_attributes=False)==ast.dump(judge(nt),include_attributes=False)
assert new.index("step(f'05-vm-")<new.index("step('06-native-all-26'")<new.index("step(f'04-privacy-")
assert new.count("receipt['privacy_all_probes_verified']=True")==1
if '--make'in sys.argv:(HERE/'run_pure_only.py').write_text(new)
else:assert (HERE/'run_pure_only.py').read_text()==new
sys.path.insert(0,str(HERE))
import prepare_pure_only
_,plan=prepare_pure_only.verify_plan(W/'node-wave6-63a056f/blood-port',W/'future-tn10-pure-capture-guard-03/package')
assert plan['stage_ledger_sha256']=='2df6b965de5f7b8b68fdc2ed7d7fd103ef1428eaa2d79a15d1c33ea9f2f9b280'
print(json.dumps({'scope':'static distinct pure-only workspace stage and runner, no actual compilation/runtime',
 'runner_sha256':H(new.encode()),'stage_ledger_sha256':plan['stage_ledger_sha256'],'stage_files':plan['source_files'],
 'stage_source_bytes':plan['source_bytes'],'one_fresh_cache':True,'disabled_workspace_present':False,
 'private_matcher_ast_unchanged':True,'pure_check_lint_then_12vm_26native_then_8probes':True,'blood_compile':False,'network':False,'authority':False},indent=2,sort_keys=True))
