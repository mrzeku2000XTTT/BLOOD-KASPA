#!/usr/bin/env python3
"""Exact lane-order change only; source map and privacy matcher unchanged."""
import pathlib,sys,hashlib,json,ast
sys.dont_write_bytecode=True
HERE=pathlib.Path(__file__).resolve().parent;W=HERE.parents[1]
P=W/'future-tn10-guard-private-diagnostic-10/package'
S=W/'future-tn10-guard-split-library-08/package'
H=lambda b:hashlib.sha256(b).hexdigest()
m=(P/'PACKAGE-SHA256.txt').read_bytes()
assert H(m)=='b2ed58282678f3e69b46c04a19c5389865d04402b85eb640f7bfeebaf56cc462'
for l in m.decode().splitlines():
 h,f=l.split('  ',1);assert H((P/f).read_bytes())==h,f
old=(P/'run_private_diag_fixed.py').read_text()
a=old.index('        # Privacy probe mutation')
b=old.index("        if a.phase in ('vm','all','native'):",a)
c=old.index("        stage_verify(stage,plan)\n        receipt['complete']=True",b)
privacy=old[a:b]
runtime="""        # Record independent actual runtime lanes before external privacy
        # harness. Any unsuccessful gate still immediately stops all later work.
        if a.phase in ('vm','all','native'):
            step('05-disabled-vm',disabled_cmd+['test','app','--engine','vm'],lambda r,m:r==0 and parse_counts(m,1),stage/'disabled')
            receipt['disabled_vm_tests_passed']=1;save()
        if a.phase in ('native','all'):
            step('06-disabled-native-one',disabled_cmd+['test','app','--engine','native'],lambda r,m:r==0 and parse_counts(m,1),stage/'disabled')
            receipt['disabled_native_tests_passed']=1;save()
            binary=runroot/'disabled-entry'
            step('07-disabled-standalone-build',disabled_cmd+['build','kaspa.capturedisabled.main','--release','-o',str(binary.resolve())],lambda r,m:r==0 and 'ok: built' in m,stage/'disabled')
            assert binary.is_file() and os.access(binary,os.X_OK)
            receipt['disabled_binary_sha256']=sha(binary);save()
            step('08-disabled-standalone-exit',[str(binary.resolve())],lambda r,m:r==3 and not m,stage/'disabled')
            receipt['disabled_standalone_exit3_verified']=True;save()
        if a.phase in ('vm','all','native'):
            for i,name in enumerate(VM_TESTS):
                step(f'05-vm-{i:02d}',cmd+['test','capture-guard','--engine','vm','-k',name],lambda r,m:r==0 and parse_counts(m,1))
                receipt['library_vm_groups_passed']=i+1;save()
        if a.phase in ('native','all'):
            step('06-native-all-26',cmd+['test','capture-guard','--engine','native'],lambda r,m:r==0 and parse_counts(m,26))
            receipt['library_native_groups_passed']=26;save()
"""
assert old[b:c].count("step(")==6 # original groups: VM filtered, disabled VM, native both, disabled build/exit
new=old[:a]+runtime+privacy+old[c:]
anchor="                step(f'04-privacy-{i:02d}-{q[\"case\"]}',cmd+['check',package],judge)\n            finally:target.write_bytes(baseline)\n        stage_verify(stage,plan)"
replacement="                step(f'04-privacy-{i:02d}-{q[\"case\"]}',cmd+['check',package],judge)\n                receipt['private_probe_lanes_matched']=i+1;save()\n            finally:target.write_bytes(baseline)\n        stage_verify(stage,plan)\n        receipt['privacy_all_probes_verified']=True;save()"
assert new.count(anchor)==1
new=new.replace(anchor,replacement,1)
anchor="'results':results,'complete':False,'authority':False,'network_connected':False}"
replacement="'results':results,'complete':False,'authority':False,'network_connected':False,\n        'library_vm_groups_passed':0,'library_native_groups_passed':0,'disabled_vm_tests_passed':0,\n        'disabled_native_tests_passed':0,'disabled_standalone_exit3_verified':False,\n        'private_probe_lanes_matched':0,'privacy_all_probes_verified':False}"
assert new.count(anchor)==1;new=new.replace(anchor,replacement,1)
# Check the new actual lane sequence and private matcher AST unchanged.
ot=ast.parse(old);nt=ast.parse(new)
oldjudge=next(n for n in ast.walk(ot)if isinstance(n,ast.FunctionDef)and n.name=='judge')
newjudge=next(n for n in ast.walk(nt)if isinstance(n,ast.FunctionDef)and n.name=='judge')
assert ast.dump(oldjudge,include_attributes=False)==ast.dump(newjudge,include_attributes=False)
assert new.index("step('08-disabled-standalone-exit'")<new.index("step(f'05-vm-")<new.index("step('06-native-all-26'")<new.index("step(f'04-privacy-")
assert new.count("receipt['privacy_all_probes_verified']=True")==1 and new.index("receipt['privacy_all_probes_verified']=True")>new.index("finally:target.write_bytes(baseline)")
if '--make' in sys.argv:(HERE/'run_reordered.py').write_text(new)
else:assert (HERE/'run_reordered.py').read_text()==new
sys.path.insert(0,str(S))
import prepare_split
_,plan=prepare_split.verify_plan(W/'node-wave6-63a056f/blood-port',W/'future-tn10-pure-capture-guard-03/package')
assert plan['stage_ledger_sha256']=='bdb8906cbb937e4d9c46f2dadb343504b0b752b6ea1c2469aca279c7375884f6'
print(json.dumps({'scope':'static runner reorder and unchanged privacy matcher AST; no compiler or tests',
'runner_sha256':H(new.encode()),'stage_ledger_sha256':plan['stage_ledger_sha256'],'stage_files':plan['source_files'],
'order':['both check/lint','disabled VM/native/standalone exit3','library 12 small VM','library native26','eight private probes'],
'private_matcher_unchanged':True,'privacy_flag_only_after_all_8':True,'blood_compile':False,'network':False,'authority':False},indent=2,sort_keys=True))
