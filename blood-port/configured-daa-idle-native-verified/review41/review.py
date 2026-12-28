"""Independent source-only exact runner guard recheck. Pure AST predicates only."""
from pathlib import Path
import ast,difflib,hashlib,json
W=Path(__file__).resolve().parent.parent
P=W/'node-configured-daa-idle-runtime41-guard-plan'
Q=W/'node-configured-daa-idle-runtime40-plan'
sha=lambda b:hashlib.sha256(b).hexdigest()
def pin(p,z):
    assert p.is_file() and not p.is_symlink(),p
    b=p.read_bytes();assert sha(b)==z,p;return b
def ledger(b):
    l=[line.split('  ',1)for line in b.decode().splitlines()]
    assert len(l)==len({n for _,n in l})
    assert all(not Path(n).is_absolute() and '..' not in Path(n).parts for _,n in l)
    return {n:z for z,n in l}
def packet(p,z):
    l=ledger(pin(p/'PACKAGE-SHA256.txt',z))
    for n,h in l.items():pin(p/n,h)
    return l
A='4b22f5b8b07e250618dcdaf1b578791e878ff30f912f4a9f67eca69e088dccba'
B='88ec212903336115827e6e5feef85f36ca510be11a5922e411aeef78c77a8acb'
oldfiles=packet(Q,B);newfiles=packet(P,A)
for n in ('run_once.py','launch_once.sh'):
    old=pin(Q/n,oldfiles[n]).decode()
    new=pin(P/n,newfiles[n]).decode()
    diff=pin(P/(n+'.diff'),newfiles[n+'.diff']).decode()
    assert ''.join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),'a/'+n,'b/'+n)).splitlines(True)[2:]==diff.splitlines(True)[2:]
    if n.endswith('.py'):oldpy,newpy=old,new
    else:oldsh,newsh=old,new
ot,nt=ast.parse(oldpy),ast.parse(newpy)
def fn(t,n):return next(x for x in t.body if isinstance(x,ast.FunctionDef)and x.name==n)
def assign(t,n):
    a=[x for x in ast.walk(t)if isinstance(x,ast.Assign) and any(isinstance(y,ast.Name)and y.id==n for y in x.targets)]
    assert len(a)==1,(n,len(a));return ast.dump(a[0],include_attributes=False)
funcs=['pin','same_pin','ledger','verify_pkg','same_pkg','mem','usage','metrics','sanitize','readonly','assert_isolated','same_stage','fixture_copy']
for n in funcs:assert ast.dump(fn(ot,n),include_attributes=False)==ast.dump(fn(nt,n),include_attributes=False),n
assigns=['MIB','GIB','CAP','BASE','OLD','DAA_STAGE','PURE','NATIVE','DAA_MANIFEST','COMPOSED_MANIFEST','EVIDENCE_MANIFEST','TIMING_RUNNER_MANIFEST','REVIEW_MANIFEST','IDLE_MANIFEST','BLOOD','llvm','sysbin','libs','PROTOC','CURL','MOUNT','UNSHARE','PYEXE','toolpins','helpers','fs','fmanifest','aux','old_dir','saved','env','common']
for n in assigns:assert assign(ot,n)==assign(nt,n),n
def calls(t,nam):return [ast.dump(n,include_attributes=False)for n in ast.walk(t)if isinstance(n,ast.Call)and isinstance(n.func,ast.Name)and n.func.id==nam]
assert calls(ot,'run_lane')==calls(nt,'run_lane') and len(calls(nt,'run_lane'))==11
# Only the reviewed prefix/version/extra pin and guard changes; all nested actual lane arguments identical.
assert newsh==oldsh.replace('composed40-','composed41-').replace('python3.12 -B','python3.12 -E -B').replace('runtime40-plan','runtime41-guard-plan')
assert newsh.count('mount -')==4 and newsh.count('size=700m,nosuid,nodev,mode=700')==1
assert newpy.count("UNSHARE,'--pid','--fork','--kill-child=KILL'")==oldpy.count("UNSHARE,'--pid','--fork','--kill-child=KILL'")==2
assert 'try:os.killpg(p.pid,signal.SIGKILL)'in newpy and 'p.wait();break' in newpy
before=nt.body[:4]
assert isinstance(before[2],ast.If) and ast.unparse(before[2].test)=='not __debug__' and isinstance(before[2].body[0],ast.Raise)
assert 'assert_isolated();assert private_cap_is_actual()' in newpy
run=ast.get_source_segment(newpy,fn(nt,'run_lane'))
assert run.count('assert private_cap_is_actual()')==2
assert run.count('budget(m)')==3
assert "final_private_cap_verified']=private_cap_is_actual()" in newpy
assert "final_resource_reserve_ok']=budget(results['final']) and results['final_private_cap_verified']" in newpy
assert "final_isolation_unchanged']=readonly('/tmp') and readonly(W) and readonly('/workspace/shared') and results['final_private_cap_verified']" in newpy
fields=next(x for x in nt.body if isinstance(x,ast.Assign)and isinstance(x.targets[0],ast.Name)and x.targets[0].id=='fields')
oldfields=next(x for x in ot.body if isinstance(x,ast.Assign)and isinstance(x.targets[0],ast.Name)and x.targets[0].id=='fields')
oldvals=ast.literal_eval(oldfields.value);newvals=ast.literal_eval(fields.value)
assert tuple(x for x in newvals if x not in {'assertion_enabled','initial_private_cap_verified','final_private_cap_verified'})==oldvals
assert "sys.exit(0 if all(results.get(k)for k in fields) and not results.get('error_type')else 1)" in newpy
assert newpy.count('verify_pkg(RUNTIME40,RUNTIME40_MANIFEST)')==1 and newpy.count('same_pkg(RUNTIME40,RUNTIME40_MANIFEST)')==1
co=W/'node-configured-daa-idle-composed38';ev=W/'node-configured-daa-idle-evidence39'
packet(co,'19d85386bbbf9db934c6f29233a0b1f2f91f0c70eee9fecf256dd0f830857c9d')
packet(ev,'e29f16ba6a3af674455423bfe0da86500add45f50e3ddc091f2acacc16eeba8d')
pure=ledger(pin(co/'COMPOSED-PURE-SHA256.txt','70d8808eb543749aad89097c6f6227e01f3c3dd9a1cd7cbaae94914c4b8626e4'))
native=ledger(pin(co/'COMPOSED-NATIVE-SHA256.txt','712f562fc5cca1afdab5cb77df46bb9075e5c1699b44c5d9570699433daa8b79'))
assert len(pure)==475 and len(native)==476 and {k:v for k,v in native.items()if k!='dual/timing_native_tests.blood'}==pure
# Pure functions extracted only, no runner import, actual mountinfo read or process invocation.
MIB=1024**2;GIB=1024**3;CAP=700*MIB
ns=dict(MIB=MIB,GIB=GIB,CAP=CAP)
subset=ast.Module(body=[fn(nt,n)for n in ('cap_mount_ok','budget','private_cap_is_actual')],type_ignores=[])
exec(compile(ast.fix_missing_locations(subset),'<pure-source-review>','exec'),ns)
cap=ns['cap_mount_ok'];budget=ns['budget']
R='/tmp/configured-daa35-composed41-test'
base='100 12 0:44 / '+R+' rw,nosuid,nodev shared:12 - tmpfs tmpfs rw,size=716800k'
irrelevant='15 12 0:3 / /tmp ro,nosuid - ext4 /dev/x ro'
nested='101 100 0:44 /new-configured-native '+R+'/new-configured-native ro - tmpfs tmpfs rw'
mount_tests=[
    (base,True), (irrelevant+'\n'+base+'\n'+nested,True),(base+'\n'+base,False),
    ('',False),('malformed',False),(base.replace(' - tmpfs',' - ext4'),False),
    (base.replace(' rw,nosuid,nodev shared:12',' ro,nosuid,nodev shared:12'),False),
    (base.replace(' rw,size=',' ro,size='),False),(base.replace(' rw,size=',' rw,ro,size='),False),
    (base.replace(' rw,nosuid,nodev',' rw,ro,nosuid,nodev'),False),(base.replace(R,R+'X'),False),
    ('100 12 / '+R+' rw - tmpfs tmpfs rw',False),
    ('100 12 0:44 / '+R+' rw - tmpfs',False),(base+'\nmalformed',False),
    (base.replace(' shared:12',' master:5 propagate_from:4'),True),
    (base.replace(' rw,nosuid,nodev',' xx,nosuid,nodev'),False),
    (base.replace(' rw,size=',' xx,size='),False),
]
for data,want in mount_tests:assert cap(data,R)is want,(data,want)
g=dict(cap_total=CAP,cap_used=660*MIB-1,parent_tmp_free=int(2.6*GIB)+1,host_mem_available=int(4.2*GIB)+1,host_disk_free=int(1.15*GIB))
budget_tests=[({},True),({'cap_used':660*MIB},False),({'cap_total':CAP+1},False),({'cap_total':CAP-1},False),({'parent_tmp_free':int(2.6*GIB)},False),({'host_mem_available':int(4.2*GIB)},False),({'host_disk_free':int(1.15*GIB)-1},False),({'cap_used':0},True),({'host_disk_free':int(1.15*GIB)+1},True)]
for delta,want in budget_tests:assert budget(g|delta)is want
# Fake each private-cap input and ensure most-specific gates all required. No actual host I/O.
class FakePath:
    def __init__(self,filename):assert filename=='/proc/self/mountinfo'
    def read_text(self):return text
class FakeP:Path=FakePath
for sz,ro,text,want in [(CAP,False,base,True),(CAP-1,False,base,False),(CAP+1,False,base,False),(CAP,True,base,False),(CAP,False,base+'\n'+base,False),(CAP,False,base.replace(' - tmpfs',' - ext4'),False),(CAP,False,irrelevant,False)]:
    ns.update(R=R,usage=lambda p:(sz,0,sz),readonly=lambda p:ro,P=FakeP)
    assert ns['private_cap_is_actual']()is want
# Extract exact final expression, no sys.exit or actual run, ensure any false/absent field or error blocks.
ret=ast.parse(newpy.splitlines()[-1]).body[0].value.args[0]
expr=compile(ast.Expression(ret),'<pure-final-gate>','eval')
good=dict.fromkeys(newvals,True)
exitchecks=0
for d,want in [(good,0),(good|{'error_type':'OSError'},1)]+[(good|{k:False},1)for k in newvals]+[({x:v for x,v in good.items()if x!=k},1)for k in newvals]:
    assert eval(expr,{'results':d,'fields':newvals})==want;exitchecks+=1
print(json.dumps(dict(status='SOURCE_ONLY_INDEPENDENT_GUARD_PASS',new_manifest=A,old_manifest=B,diffs_exact=True,unchanged_function_asts=funcs,unchanged_assignment_asts=assigns,unchanged_run_lane_calls=11,unchanged_nested_pid1=2,pure_475_source_ledger=True,native_476_source_ledger=True,synthetic_cap_mountinfo_cases=len(mount_tests),synthetic_budget_cases=len(budget_tests),synthetic_private_cap_composition_cases=7,synthetic_final_exit_cases=exitchecks,actual_compiler=False,actual_runtime=False,actual_mountinfo_read=False,actual_namespace_mount_signal=False,actual_socket_fixture=False,owner_changed=False,parent_qualified_route_required=True),indent=2))
