#!/usr/bin/env python3
"""Deterministic source transform of already frozen capped runner; never compiles."""
import pathlib,sys
H=pathlib.Path(__file__).resolve().parent;W=H.parents[1]
old=(W/'future-tn10-guard-offline-runner-04/package/run_offline.py').read_text()
changes=[
('from prepare_stage import HERE,verify_plan,materialize,stage_verify','from prepare_split import HERE,verify_plan,materialize,stage_verify'),
("'disabled executable, private fixture constructor exact domain and time',","'rootless private fixture constructor exact domain and time',"),
("def step(label,commands,judge):","def step(label,commands,judge,cwd=None):"),
("p=subprocess.Popen(commands,cwd=stage,stdout=out,","p=subprocess.Popen(commands,cwd=cwd if cwd is not None else stage/'pure',stdout=out,"),
("step('03-guard-lint',cmd+['lint','capture-guard'],lint_ok)","step('03-guard-lint',cmd+['lint','capture-guard'],lint_ok)\n        step('03b-disabled-check',cmd+['check','app'],check_ok,stage/'disabled')\n        step('03c-disabled-lint',cmd+['lint','app'],lint_ok,stage/'disabled')"),
("q['target'].startswith('guardprivacy/')","q['target'].startswith('pure/guardprivacy/')"),
("if a.phase in ('native','all'):\n            step('06-native-all-26',cmd+['test','capture-guard','--engine','native'],lambda r,m:r==0 and parse_counts(m,26))",
 "if a.phase in ('vm','all','native'):\n            step('05-disabled-vm',cmd+['test','app','--engine','vm'],lambda r,m:r==0 and parse_counts(m,1),stage/'disabled')\n        if a.phase in ('native','all'):\n            step('06-native-all-26',cmd+['test','capture-guard','--engine','native'],lambda r,m:r==0 and parse_counts(m,26))\n            step('06-disabled-native-one',cmd+['test','app','--engine','native'],lambda r,m:r==0 and parse_counts(m,1),stage/'disabled')\n            binary=runroot/'disabled-entry'\n            step('07-disabled-standalone-build',cmd+['build','kaspa.capturedisabled.main','--release','-o',str(binary.resolve())],lambda r,m:r==0 and 'ok: built' in m,stage/'disabled')\n            assert binary.is_file() and os.access(binary,os.X_OK)\n            receipt['disabled_binary_sha256']=sha(binary)\n            step('08-disabled-standalone-exit',[str(binary.resolve())],lambda r,m:r==3 and not m,stage/'disabled')"),
("receipt['vm_expected_groups']=len(VM_TESTS) if a.phase in ('vm','all','native') else 0\n        receipt['native_expected_groups']=26 if a.phase in ('native','all') else 0",
 "receipt['library_vm_expected_groups']=len(VM_TESTS) if a.phase in ('vm','all','native') else 0\n        receipt['disabled_vm_expected_groups']=1 if a.phase in ('vm','all','native') else 0\n        receipt['library_native_expected_groups']=26 if a.phase in ('native','all') else 0\n        receipt['disabled_native_expected_groups']=1 if a.phase in ('native','all') else 0")]
for a,b in changes:
    assert old.count(a)==1,(a,old.count(a))
    old=old.replace(a,b,1)
if '--check' in sys.argv:assert (H/'run_split.py').read_text()==old
else:(H/'run_split.py').write_text(old)
