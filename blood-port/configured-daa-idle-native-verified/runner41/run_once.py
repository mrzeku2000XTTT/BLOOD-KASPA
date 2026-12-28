"""PROPOSED combined configured DAA/timing/missing-method verification (runner guard correction41).
Explicit new exclusive serial authorization required; no public peers/current authority.
Exact prior #146 compiler/tool/fixture guards; one source-bound candidate binary.
"""
import os,sys,pathlib as P,hashlib,json,time,subprocess as S,signal,shutil,ast,importlib.util
# Never let optimized Python disable source, isolation, lifecycle or receipt gates.
if not __debug__:raise RuntimeError("assertion-free runtime invocation forbidden")
W=P.Path(sys.argv[1]).resolve()
R=P.Path(sys.argv[2]).resolve();OUTER=sys.argv[3];RUNNER_MANIFEST=sys.argv[4];H=P.Path(__file__).resolve().parent
MIB=1024**2;GIB=1024**3;CAP=700*MIB
REVIEW=W/'grok-pr139-622b6-configured-source-review35/package'
IDLE=W/'node-configured-idle-rpc-verified29/package'
DAA_VERIFIED=W/'grok-pr139-configured-native-verified37/package'
COMPOSED=W/'node-configured-daa-idle-composed38'
EVIDENCE=W/'node-configured-daa-idle-evidence39'
TIMING_RUNNER=W/'node-configured-idle-timing-runtime31-plan'
RUNTIME40=W/'node-configured-daa-idle-runtime40-plan'
RUNTIME40_MANIFEST='88ec212903336115827e6e5feef85f36ca510be11a5922e411aeef78c77a8acb'
BASE='2b6501d23f4540f5f3ed2e6e47d2515734879ec900943fe275e174f2add857ab';OLD='c4be53773542eef90f8d24625d653e8768dacf98f1d6a614ecac32f5928a1f46';DAA_STAGE='38fa77375ddd04838fba647f9938d986eb2f6f848df16ecf5eeef8480fa597ee'
PURE='70d8808eb543749aad89097c6f6227e01f3c3dd9a1cd7cbaae94914c4b8626e4'
NATIVE='712f562fc5cca1afdab5cb77df46bb9075e5c1699b44c5d9570699433daa8b79'
DAA_MANIFEST='867bcfbb23f7294ffaa1a7c70ce40b8243e7cdb1caf3988118f6bb0abb63b023'
COMPOSED_MANIFEST='19d85386bbbf9db934c6f29233a0b1f2f91f0c70eee9fecf256dd0f830857c9d'
EVIDENCE_MANIFEST='e29f16ba6a3af674455423bfe0da86500add45f50e3ddc091f2acacc16eeba8d'
TIMING_RUNNER_MANIFEST='950767ca3cdfd3fb16fa4410b4370794d04a4d1e09054e78401930068dd2fb25'
REVIEW_MANIFEST='225dce8682fa56deb1c191a5e2364ac73857e3444cc353ec8a84dfd31e38ffed'
IDLE_MANIFEST='88053e26e4f403ce1691a89c8e579fec9ca66a815108051af9219e8c78ff17c2'
BLOOD=W/'blood-toolchain-resume/release/blood';llvm=W/'blood-toolchain-resume/debian/stage/usr/lib/llvm-19/bin';sysbin=W/'blood-toolchain-resume/debian/stage/usr/bin';libs=W/'blood-toolchain-resume/debian/stage/usr/lib/x86_64-linux-gnu'
BP=W/'node-wave8-6a08c87/blood-port';RUST=W/'rusty-kaspa-reference-resume';FIX=W/'configured-native-hardcap-20261227/configured_listener_schema_fix.py';PRIOR=W/'configured-native-hardcap-20261227/VERIFICATION.json'
PROTOC=P.Path('/usr/bin/vtkprotoc-pv5.13');CURL=P.Path('/usr/bin/curl');MOUNT=P.Path('/usr/bin/mount');UNSHARE=P.Path('/usr/bin/unshare')
PYEXE=P.Path(sys.executable).resolve()
sha=lambda b:hashlib.sha256(b).hexdigest()
def pin(p,d):
 assert p.is_file() and not p.is_symlink(),str(p)
 b=p.read_bytes();assert sha(b)==d,str(p);return b
def same_pin(p,z):
 try:return p.is_file() and not p.is_symlink() and sha(p.read_bytes())==z
 except OSError:return False
def ledger(b):
 parts=[l.split('  ',1)for l in b.decode().splitlines()];assert len(parts)==len({p for h,p in parts})
 assert all(not P.Path(p).is_absolute() and '..' not in P.Path(p).parts for h,p in parts)
 return {p:h for h,p in parts}
def verify_pkg(p,z):
 a=ledger(pin(p/'PACKAGE-SHA256.txt',z))
 for n,h in a.items():pin(p/n,h)
 return a
def same_pkg(p,z):
 try:return bool(verify_pkg(p,z))
 except (AssertionError,OSError,ValueError):return False
def mem():return int(next(x.split()[1]for x in open('/proc/meminfo')if x.startswith('MemAvailable:')))*1024
def usage(p):
 s=os.statvfs(p);return s.f_blocks*s.f_frsize,(s.f_blocks-s.f_bfree)*s.f_frsize,s.f_bavail*s.f_frsize
def metrics():
 t,u,f=usage(R)
 return dict(cap_total=t,cap_used=u,cap_free=f,parent_tmp_free=usage('/tmp')[2],host_mem_available=mem(),host_disk_free=usage(W)[2])
def sanitize(s):return s.replace(str(R),'<capped-tmpfs>').replace(str(W),'<workspace>')
def readonly(p):return bool(os.statvfs(p).f_flag&os.ST_RDONLY)
def budget(m,stop=660*MIB):
 return m['cap_total']==CAP and m['cap_used']<stop and m['parent_tmp_free']>int(2.6*GIB) and m['host_mem_available']>int(4.2*GIB) and m['host_disk_free']>=int(1.15*GIB)
def assert_isolated():
 assert os.readlink('/proc/self/ns/net')!=OUTER
 assert [r.split(':',1)[0].strip()for r in P.Path('/proc/net/dev').read_text().splitlines()[2:]]==['lo']
 assert all(x.split()[0]=='lo' and x.split()[1]!='00000000'for x in P.Path('/proc/net/route').read_text().splitlines()[1:]if x.split())
 assert all(x.split()[-1]=='lo'for x in P.Path('/proc/net/ipv6_route').read_text().splitlines()if x.split())
def cap_mount_ok(mountinfo,path):
 # The exact cap must remain its own writable tmpfs mount, not just a same-sized other filesystem.
 matches=[]
 for line in mountinfo.splitlines():
  left,sep,right=line.partition(' - ')
  if not sep:return False
  f,g=left.split(),right.split()
  if len(f)<6 or len(g)<3:return False
  if f[4]==path:matches.append((f,g))
 return len(matches)==1 and matches[0][1][0]=='tmpfs' and 'rw' in matches[0][0][5].split(',') and 'ro' not in matches[0][0][5].split(',') and 'rw' in matches[0][1][2].split(',') and 'ro' not in matches[0][1][2].split(',')
def private_cap_is_actual():
 return usage(R)[0]==CAP and not readonly(R) and cap_mount_ok(P.Path('/proc/self/mountinfo').read_text(),str(R))
assert os.getpid()==1 and R.parent==P.Path('/tmp') and R.name.startswith('configured-daa35-composed41-')
assert_isolated();assert private_cap_is_actual()
assert readonly('/tmp') and readonly(W) and readonly('/workspace/shared') and not list(R.iterdir()) and budget(metrics())
print('PRECHECK',json.dumps(metrics()),flush=True)
# ALL source, helper, tool, original fixture and schema pins BEFORE compiler.
verify_pkg(H,RUNNER_MANIFEST);verify_pkg(RUNTIME40,RUNTIME40_MANIFEST);verify_pkg(REVIEW,REVIEW_MANIFEST);verify_pkg(IDLE,IDLE_MANIFEST)
verify_pkg(DAA_VERIFIED,DAA_MANIFEST);verify_pkg(COMPOSED,COMPOSED_MANIFEST);verify_pkg(EVIDENCE,EVIDENCE_MANIFEST);verify_pkg(TIMING_RUNNER,TIMING_RUNNER_MANIFEST)
prior_daa=json.loads(pin(DAA_VERIFIED/'NATIVE-SUMMARY.json','b609cb815998d8f59de7d76b636c9ff84c459ed6f253d9303a8c97151a78483b'))
assert prior_daa['source_stage_sha256']==DAA_STAGE and prior_daa['all_actual_local_services']==25 and prior_daa['build_count']==1
assert prior_daa['read_only_binary_rehashed'] and prior_daa['original_fixture_unchanged'] and not prior_daa['actual_current_adoption']
# Public pins describe exact c10a4648 source; no network lookup is made inside this lane.
public=json.loads(pin(COMPOSED/'MAIN-PUBLIC-PINS.json','d7fc89e44b3a035b6e4b7afcb32cd9a517c543dacdae10343ae2f5fc714bda2b'))
assert public['head']=='c10a46487cdd4acc78c96793dc18ffba61b12823' and public['unique_public_blob_pins']==55
evidence_pins=json.loads(pin(EVIDENCE/'EVIDENCE-PINS.json','e2d7a712d70226d5bfd294b573ac0840fe98b1b5a12648742bdf856c2782d681'))
assert evidence_pins['pure_ledger_sha256']==PURE and evidence_pins['native_ledger_sha256']==NATIVE and not evidence_pins['production_changes'] and not evidence_pins['actual_http_or_grpc_tests']
pin(W/'node-configured-idle-rpc-runtime29-v2/run_once.py','13b11959339836132d080fd0403697070496ad33bda85435402c5ff1d18c2e54')
pin(W/'node-configured-idle-rpc-runtime29-v2/run_listener_patch.py','7a4553a74c58de324a72efc5556c9d7c5bf689fe6308acfb4323eb6c4cd2c990')
prior_idle=json.loads(pin(IDLE/'VERIFICATION.json','3b3c4066ff472fe23cdd21fa885c57fafb04119147b9bff37e22e0f3fd2388e5'))
assert prior_idle['stage_manifest_sha256']==OLD and prior_idle['configured_full_regression_passed'] and prior_idle['stage_files']==475
prior=json.loads(pin(PRIOR,'131e41dae60a7e85c856190957e825865866f7524d9d84b66f42247af43683fc'))
assert prior['stage_manifest_sha256']==BASE and prior['stage_files']==475
toolpins={
 BLOOD:'00ef5d447d5caaf6ee633e00cf645aeb4904c7fd9f0e381145721d99067bfc88',
 llvm/'clang':'0a3c55936ac43954fbe4914e6e73b577ca9e35e75d89ef13d3e28c187f41ca1a',
 PYEXE:'ffa91f4fb142089dcfe1b2b874ce8641ef1a6f55c2505b8a81ca687ed7b8e796',
 PROTOC:'5f21f503333c338145290bbe40b68fe02e596ea847edab1f148e56c00ec96dd7',
 CURL:'52e9ceef96bd7c7dd4c2c9d8ac4c5f466c563dc0d16817720518b430da7a94b7',
 MOUNT:'2f36342bd2fef42343c4fa4a2a396a7f56c7c8f4ddcbd31c43205c62e152e6d4',
 UNSHARE:'e7d3961bd874d5a4fe531efe6feb61b358b8000bd8c5fe91c5f1bdd9af81a002',
 P.Path('/usr/bin/findmnt'):'598a23e36910f5cf7a99dfe83b6b29b54dae26ec73faa82fb097c0d5ddc36334',
 P.Path('/usr/bin/git'):'356db14e102d68a1a37d8a1ac577dfd678d45d46e92f468bef8b7154e7bfdc60',
}
for p,z in toolpins.items():pin(p,z)
original=BP/'tn10-configured-loopback-node/verify.py'
patched=EVIDENCE/'verify.py';wrapper=EVIDENCE/'verify_composed_strict_pinned_listener.py'
# Exact already verified DAA helper bytes + oracle in the published successor packet.
daa=DAA_VERIFIED/'configured_daa_probe.py';oracle=DAA_VERIFIED/'DAA-ORACLE.json'
activate=TIMING_RUNNER/'activate_local_only.py'
strict_diff=EVIDENCE/'STRICT-MISSING-VERIFIER.diff'
composition_source=COMPOSED/'derive_composition.py'
helpers={
 original:'4ee067602fa07753ffae7f4f9e335a47aeeffd583204506f067ef26eb5cf2065',patched:'450782e1bdb45e0dfe14c84c79a849b409fa1f7f43a5c16e3f744b70b4d47aef',
 wrapper:'016715abf6973d8f00cdc227470022208e775d1a12402e10e0aa6bfa6c738fc1',
 activate:'52f221a74900561eb6aa1f103950dd17ac0c9c9bf821434bada754306f974138',
 strict_diff:'b9a718ec5272d0e944d5c13a464ecbac0eb2a1172cab0158140856ddfecc7bf0',
 composition_source:'246c3b8590633c2e176491fbce76bb52967ebfd42374ca971ce265624f6f3ae8',
 IDLE/'overlay/verify.py':'a21efc01fdf9bb6a67c54b5f3fb797a4a4f8930365483f99ac9e025d30375263',
 IDLE/'verify_pinned_listener.py':'7a4553a74c58de324a72efc5556c9d7c5bf689fe6308acfb4323eb6c4cd2c990',
 FIX:'229983683e42ffb69cdd1d4b800f12ffbac41f24acae2f15cc43fdac38fbf63d',
 daa:'ab915107c94c9fe7e37936a98ddfe794317d61aa4ad907ecf582ab217225075b',oracle:'7dc0a8b50519cbb0ec2e5fe31c303eff240025736c864c7f06927317c42295a1',
 BP/'node-genesis-dual-service/verify_live.py':'6dc2211dbcca04e2b3b5b9f66c3f845ff5ed5e08041d94061ac765f7386842d4',
 BP/'peer-grpc-independent-loopback/verify_independent.py':'48f4e5a12452c39116c35819e38a2c05488514d2f6bc62fc4f94aa91813b3e0c',
 BP/'peer-rust-reference-loopback/isolation.py':'7e42261c62ceb410fa3be62a36c287272d7e2800713c859f29ba43b52b98a66c',
 BP/'tn10-native-catalog-extension/fixture-manifest.json':'6a898795b4abde56d9e63880693a40c2b187a6ec9580961a11c7e5cae5ebc034',
 BP/'node-genesis-dual-service/FIXTURES.json':'a92bf824160d8f80e26f460189cb2b06000c9bd6f7dcb492b245f3a09c918c1e',
 RUST/'rpc/grpc/core/proto/messages.proto':'d94b75a4b67e7d087353869b94b79a48b503716a54be3edfc6707d344651a31e',
 RUST/'rpc/grpc/core/proto/rpc.proto':'0527905aee91dd1f65615e2ab1147794d8f1a73f38f0989fafe23618a75dec06',
}
for p,z in helpers.items():
 b=pin(p,z)
 if p.suffix=='.py':ast.parse(b)
assert S.check_output(['/usr/bin/git','-C',str(RUST),'rev-parse','HEAD']).decode().strip()=='2607c4629fe3eddad4e957247c6955358fc96e04'
# Exact source map independently derived from full 475 retained prior source.
spec=importlib.util.spec_from_file_location('exact_source_review',REVIEW/'source_review.py')
review=importlib.util.module_from_spec(spec);spec.loader.exec_module(review)
source_audit,data=review.static_review(W)
assert source_audit==json.loads(pin(REVIEW/'SOURCE-REVIEW.json','cb2316febcd553fc37c753031045f8c643debc353b61055aabf3deda7ec20096'))
daa_ledger=ledger(pin(REVIEW/'SUCCESSOR-STAGE-SHA256.txt',DAA_STAGE));assert len(daa_ledger)==475 and {n:sha(b)for n,b in data.items()}==daa_ledger
assert pin(DAA_VERIFIED/'SUCCESSOR-STAGE-SHA256.txt',DAA_STAGE)==(REVIEW/'SUCCESSOR-STAGE-SHA256.txt').read_bytes()
# Derive combined source again in memory, with exact original DAA source map
# independently reproduced above and all 5 prior packet ledgers checked.
spec=importlib.util.spec_from_file_location('exact_composition',composition_source)
compose=importlib.util.module_from_spec(spec);spec.loader.exec_module(compose)
composition,ref_parent,composed_data,native_test,ref_timing,ref_composed,ref_wrapper=compose.compose(W)
assert composition==json.loads(pin(COMPOSED/'COMPOSITION.json','f1b7f1f0dfd68bd531bce2bf35144ee442756d32c1e97c5a45f7b94ed2e379c4'))
assert ref_parent==data and len(ref_parent)==475 and sum(map(len,ref_parent.values()))==9178497
assert ref_composed==pin(COMPOSED/'overlay/verify.py','eb8fcc2decfd771d601cce1e8484a1d4326937b9861834ac2516955c0ae75fe7')
assert ref_wrapper==pin(COMPOSED/'verify_composed_pinned_listener.py','e1173fd0055480dd828a2f84f27ac44e1ba784e6f422a003dc4180985a181ae8')
delta=compose.patches(pin(strict_diff,helpers[strict_diff]));assert set(delta)=={'verify.py'}
assert compose.replay(ref_composed,delta['verify.py'],helpers[patched])==pin(patched,helpers[patched])
# Same private source paths, same DAA module/manifest, exact pure/native ledgers.
new=ledger(pin(COMPOSED/'COMPOSED-PURE-SHA256.txt',PURE));native=ledger(pin(COMPOSED/'COMPOSED-NATIVE-SHA256.txt',NATIVE))
assert len(new)==475 and len(native)==476 and {n:sha(b)for n,b in composed_data.items()}==new
native_name='dual/timing_native_tests.blood'
assert {n:h for n,h in native.items()if n!=native_name}==new and sha(native_test)==native[native_name]
changes={n for n in new if new[n]!=daa_ledger[n]}
assert changes=={'dual/entry.blood','dual/state.blood','dual/state_tests.blood'}
assert all(composed_data[n]==pin(COMPOSED/'overlay'/n,new[n])for n in changes)
assert native_test==pin(COMPOSED/'overlay'/native_name,native[native_name])
assert composed_data['rpc-lab/package.blood']==pin(DAA_VERIFIED/'overlay/rpc-lab/package.blood',daa_ledger['rpc-lab/package.blood'])
assert composed_data['rpc-lab/protocol.blood']==pin(DAA_VERIFIED/'overlay/rpc-lab/protocol.blood',daa_ledger['rpc-lab/protocol.blood'])
ws=R/'ws';ws.mkdir()
for n,b in composed_data.items():
 p=ws/n;p.parent.mkdir(parents=True,exist_ok=True)
 with p.open('xb')as f:f.write(b)
assert {str(p.relative_to(ws)):sha(p.read_bytes())for p in ws.rglob('*')if p.is_file()}==new
assert sum(map(len,composed_data.values()))==9181348
def same_stage(expected):
 # Exact known paths and no unexpected Blood source path. Artifacts of
 # non-source suffix are not substituted for source. All bytes rehashed.
 if not all(same_pin(ws/n,h)for n,h in expected.items()):return False
 return all(str(p.relative_to(ws))in expected for p in ws.rglob('*.blood')if p.is_file() or p.is_symlink())
# Both exact historical fixture directories are copied before compilation.
old_dir=W/'daemon-configured-runtime-04b'
saved=prior['configured_listener_fixture_sha256'];assert len(saved)==73
fs={p.name:p for p in old_dir.iterdir()if p.name.startswith('private-node-') and p.is_file()}
assert set(fs)==set(saved)
for n,p in fs.items():pin(p,saved[n])
fmanifest=json.loads(pin(BP/'tn10-native-catalog-extension/fixture-manifest.json',helpers[BP/'tn10-native-catalog-extension/fixture-manifest.json']))
aux={n:d['sha256']for n,d in fmanifest['files'].items()};assert len(aux)==10
assert {p.name for p in (old_dir/'fixtures').iterdir()}==set(aux)
for n,z in aux.items():assert len(pin(old_dir/'fixtures'/n,z))==fmanifest['files'][n]['bytes']
def fixture_copy(name):
 runtime=R/name;runtime.mkdir();d=runtime/'fixtures';d.mkdir()
 for n,p in fs.items():shutil.copyfile(p,runtime/n)
 for n in aux:shutil.copyfile(old_dir/'fixtures'/n,d/n)
 assert {n:sha((runtime/n).read_bytes())for n in saved}==saved
 assert {n:sha((d/n).read_bytes())for n in aux}==aux
 return runtime
legacy_fixture=fixture_copy('legacy-fixture');daa_fixture=fixture_copy('daa-fixture')
for n in ('tmp','home','cache','config','data','logs'):(R/n).mkdir()
env=dict(PATH=str(llvm)+os.pathsep+str(sysbin)+os.pathsep+'/usr/local/bin:/usr/bin:/bin',LD_LIBRARY_PATH=str(libs),LANG='C.UTF-8',BLOOD_CC=str(llvm/'clang'),BLOOD_OFFLINE='1',BLOOD_TOOLCHAIN_AUTO='0',BLOOD_NO_VERDICT_CACHE='1',PYTHONDONTWRITEBYTECODE='1',HOME=str(R/'home'),TMPDIR=str(R/'tmp'),TMP=str(R/'tmp'),TEMP=str(R/'tmp'),XDG_CACHE_HOME=str(R/'cache'),XDG_CONFIG_HOME=str(R/'config'),XDG_DATA_HOME=str(R/'data'),XDG_RUNTIME_DIR=str(R/'tmp'))
results=dict(scope='Fresh candidate native configured archival DAA, timing and strict missing-method successor; cooperative only, no current authority',runner_manifest_sha256=RUNNER_MANIFEST,prior_runtime40_manifest_sha256=RUNTIME40_MANIFEST,assertion_enabled=__debug__,initial_private_cap_verified=private_cap_is_actual(),source_review_manifest_sha256=REVIEW_MANIFEST,prior_daa_verified_manifest_sha256=DAA_MANIFEST,composed_manifest_sha256=COMPOSED_MANIFEST,evidence_manifest_sha256=EVIDENCE_MANIFEST,timing_runner_manifest_sha256=TIMING_RUNNER_MANIFEST,prior_idle_manifest_sha256=OLD,prior_daa_stage_manifest_sha256=DAA_STAGE,pure_stage_manifest_sha256=PURE,native_stage_manifest_sha256=NATIVE,pure_stage_files=475,native_stage_files=476,unchanged_from_daa=472,pure_stage_bytes=9181348,native_stage_bytes=9183185,private_stage_native_added=False,loopback_activated_before_native=False,strict_verifier_sha256=helpers[patched],strict_wrapper_sha256=helpers[wrapper],compiler_sha256=toolpins[BLOOD],clang_sha256=toolpins[llvm/'clang'],python_sha256=toolpins[PYEXE],protoc_sha256=toolpins[PROTOC],curl_sha256=toolpins[CURL],readonly_workspace=True,readonly_parent_tmp=True,readonly_shared=True,private_tmpfs_limit_bytes=CAP,initial=metrics(),build_attempts=0,lanes=[],current_adoption=False,active_current_utxo=False,public_network=False,third_rpc_slot=False,hard_deadline_claim=False,fixture_source_count=73,fixture_aux_count=10,all_source_and_fixture_pins_prechecked=True)
print('ALL_PRECOMPILE_PINS_PASS',json.dumps(metrics()),flush=True)
def run_lane(name,args,cwd,timeout=300,want=None,private=False):
 assert_isolated();assert private_cap_is_actual() and readonly('/tmp') and readonly(W) and readonly('/workspace/shared');before=metrics();assert budget(before)
 log=R/'logs'/f'{name}.log';start=time.monotonic();mx=before['cap_used'];min_tmp=before['parent_tmp_free'];min_mem=before['host_mem_available'];min_disk=before['host_disk_free'];reason=None;last=start
 with log.open('xb') as f:
  p=S.Popen(list(map(str,args)),cwd=cwd,env=env,start_new_session=True,stdout=f,stderr=S.STDOUT)
  while p.poll() is None:
   m=metrics();mx=max(mx,m['cap_used']);min_tmp=min(min_tmp,m['parent_tmp_free']);min_mem=min(min_mem,m['host_mem_available']);min_disk=min(min_disk,m['host_disk_free']);now=time.monotonic()
   if now-last>5:
    print('PROGRESS',name,round(now-start,1),'capMiB',round(mx/MIB,1),'memGiB',round(min_mem/GIB,2),'diskGiB',round(min_disk/GIB,2),flush=True);last=now
   if not budget(m) or now-start>timeout:
    reason='resource reserve' if not budget(m) else 'timeout'
    try:os.killpg(p.pid,signal.SIGKILL)
    except ProcessLookupError:pass
    p.wait();break
   time.sleep(.1)
 m=metrics();mx=max(mx,m['cap_used']);min_tmp=min(min_tmp,m['parent_tmp_free']);min_mem=min(min_mem,m['host_mem_available']);min_disk=min(min_disk,m['host_disk_free'])
 raw=log.read_bytes();assert_isolated();assert private_cap_is_actual() and readonly('/tmp') and readonly(W) and readonly('/workspace/shared');okay=p.returncode==0 and reason is None and budget(m) and (want is None or want in raw)
 row=dict(lane=name,returncode=p.returncode,stop_reason=reason,expected_log_marker_observed=want is None or want in raw,passed=okay,elapsed=round(time.monotonic()-start,3),peak_capped_used_bytes=mx,min_parent_tmpfs_free_bytes=min_tmp,min_host_memavailable_bytes=min_mem,min_host_disk_free_bytes=min_disk,log_sha256=sha(raw),after=m)
 if not private:row['log_tail']=sanitize(raw.decode(errors='replace')[-6000:])
 else:row['private_log_omitted']=True
 results['lanes'].append(row);print('LANE',json.dumps(row),flush=True)
 return okay
try:
 ok=run_lane('reference-schema-sourcecheck',[PYEXE,'-B',FIX,'--check-source',original,RUST],R,timeout=30,want=b'no listener started')
 common=[BLOOD,'--db',R/'fresh-db']
 for pkg in ('rpc-lab','dual','native-node'):
  if ok:ok=run_lane('type-check-'+pkg,common+['check',pkg],ws,want=b'ok: check')
  if ok:ok=run_lane('lint-'+pkg,common+['lint',pkg],ws,want=b'ok: 0 lint findings')
 expected=b'picked=8 executed=8 passed=8 failed=0 skipped=0 refused=0'
 if ok:assert same_stage(new)
 if ok:ok=run_lane('vm-dual-all-eight',common+['test','dual','--engine','vm','--timeout','180'],ws,timeout=300,want=expected)
 if ok:
  # Native-only real local poll test never enters the VM stage. Native
  # manifest must match exactly on all source paths after one addition.
  assert same_stage(new)
  assert not (ws/native_name).exists() and not (ws/native_name).is_symlink()
  with (ws/native_name).open('xb')as f:f.write(native_test)
  results['private_stage_native_added']=True
  assert same_stage(native)
  assert sum((ws/n).stat().st_size for n in native)==9183185
  ok=run_lane('type-check-native-only-dual',common+['check','dual'],ws,want=b'ok: check')
  if ok:ok=run_lane('lint-native-only-dual',common+['lint','dual'],ws,want=b'ok: 0 lint findings')
 if ok:
  # Exact runtime31 helper only activates lo INSIDE this same already
  # isolated namespace. Strict route and positive local bind preflight.
  iso=BP/'peer-rust-reference-loopback/isolation.py'
  pin(iso,helpers[iso]);pin(activate,helpers[activate])
  ok=run_lane('activate-fresh-isolated-lo',[PYEXE,'-B',activate,iso,OUTER],R,timeout=30,want=b'local bind and routes verified')
  if ok:results['loopback_activated_before_native']=True
 expected=b'picked=9 executed=9 passed=9 failed=0 skipped=0 refused=0'
 if ok:assert same_stage(native)
 if ok:ok=run_lane('native-dual-all-nine',common+['test','dual','--engine','native','--release','--timeout','180'],ws,timeout=600,want=expected)
 if ok:
  assert same_stage(native)
  results['build_attempts']=1;binary=R/'new-configured-native'
  assert not binary.exists() and not binary.is_symlink()
  ok=run_lane('single-new-release',common+['build','kaspa.tn10_native_node.main','--release','-o',binary],ws,timeout=720)
 if ok:
  assert same_stage(native)
  assert binary.is_file() and not binary.is_symlink() and binary.stat().st_size>0 and os.access(binary,os.X_OK)
  results['native_binary_sha256']=sha(binary.read_bytes());results['native_binary_bytes']=binary.stat().st_size
  S.run([str(MOUNT),'--bind',str(binary),str(binary)],check=True);S.run([str(MOUNT),'-o','remount,bind,ro',str(binary)],check=True)
  assert readonly(binary) and sha(binary.read_bytes())==results['native_binary_sha256']
  print('BUILD_PASS',results['native_binary_sha256'],results['native_binary_bytes'],flush=True)
  # Both verifier lanes must remain separately supervised nested PID1.
  # Prior DAA helper cleanup is unmodified; even a child-cleanup exception
  # fails the lane and nested PID1 termination tears down its descendants.
  receipt=R/'legacy-receipt.json'
  assert not receipt.exists() and not receipt.is_symlink()
  ok=run_lane('actual-seven-legacy-eight-malformed-two-timing',
   [UNSHARE,'--pid','--fork','--kill-child=KILL',PYEXE,'-B',wrapper,FIX,original,patched,RUST,binary,legacy_fixture,PROTOC,OUTER,receipt],R,timeout=300,
   want=b'PASS configured native loopback: 5 original service runs, 2 extra pre-peer orderings, 12 preflight refusals, occupied RPC cleanup, fixed-port SIGKILL/recovery, exact independent RPC replies, 2 new cooperative timing refusals, 8 missing-method refusals',private=True)
  results['legacy_regression_passed']=ok
  if ok:
   raw=receipt.read_bytes();parsed=json.loads(raw)
   results['legacy_raw_ephemeral_receipt_sha256']=sha(raw)
   cases=parsed['timing_cases']
   assert [(x['case'],x['protocol'])for x in cases]==[('partial-preface-stall','11'),('paused-late-peer','10')]
   case_keys={'case','protocol','observed_server_settings','queued_local_peer','peer_protocol_bytes','failed_stopped_clean','nonmarker_unchanged','cooperative_only','third_rpc_opened','confirmed_child_pause','deliberate_hold_over_budget'}
   for x in cases:
    assert set(x)==case_keys and x['peer_protocol_bytes']==0 and x['third_rpc_opened'] is False
    assert all(x[k] is True for k in ('observed_server_settings','queued_local_peer','failed_stopped_clean','nonmarker_unchanged','cooperative_only'))
    assert x['confirmed_child_pause'] is x['deliberate_hold_over_budget'] is (x['case']=='paused-late-peer')
   # Require each actual phase/version/id own witness; no aggregate or
   # duplicated row can stand in for a missing service.
   rows=parsed['missing_method_cases'];assert len(rows)==8
   labels={'missing-id-nonzero':'a80601','missing-id-zero':'a80600'}
   planned={(v,ph,l,b)for v in ('10','11')for ph in ('prepeer','active')for l,b in labels.items()}
   assert {(x['protocol'],x['phase'],x['label'],x['payload'])for x in rows}==planned
   keys={'protocol','phase','label','payload','grpc_status','grpc_status_line_count','response_messages','response_bytes','pong','subsequent_fixed_replies','active_roster_decoded','post_empty_verified','rpc_slots_used','third_rpc_opened','clean_shutdown'}
   for x in rows:
    assert set(x)==keys and x['grpc_status']==3 and x['grpc_status_line_count']==1 and x['response_messages']==0 and x['response_bytes']==0
    assert x['pong'] is True and x['clean_shutdown'] is True and x['third_rpc_opened'] is False and x['rpc_slots_used']==2
    pre=x['phase']=='prepeer'
    assert x['subsequent_fixed_replies']==(13 if pre else 0) and x['active_roster_decoded'] is pre and x['post_empty_verified'] is (not pre)
   assert sum(x['subsequent_fixed_replies']for x in rows)==52 and sum(x['post_empty_verified']for x in rows)==4
   assert parsed['prepeer_groups']=={'valid_exact':2,'unsupported_refusals':1,'subsequent_active_runs':2,'active_fixed_replies':26,'third_rpc_opened':False}
   runs=parsed['fixed_and_ephemeral_runs'];assert len(runs)==5 and parsed['exact_total_rpc_replies']==65 and len(parsed['preflight_refusals'])==12
   assert all(x['peer_decoded'] is True and x['pong'] and x['clean_shutdown'] and x['matched_explicit_ports'] and x['exact_rpc_replies']==13 for x in runs)
   assert parsed['real_sigkill_and_explicit_recovery'] and parsed['occupied_rpc_clean_refusal'] and parsed['normal_dirty_refusal'] and parsed['non_lifecycle_files_unchanged'] and parsed['loopback_only'] is True and parsed['current_admission'] is False and parsed['active_current_utxo'] is False
   results['legacy_sanitized_receipt']={k:v for k,v in parsed.items()if k!='fixed_and_ephemeral_runs'}
   results['legacy_sanitized_receipt']['actual_baseline_runs']=[{k:x[k]for k in ('server_protocol','client_protocol','negotiated_protocol','matched_explicit_ports','pong','exact_rpc_replies','clean_shutdown','peer_decoded')}for x in runs]
 if ok:
  assert readonly(binary) and sha(binary.read_bytes())==results['native_binary_sha256']
  daa_receipt=R/'daa-receipt.json'
  assert not daa_receipt.exists() and not daa_receipt.is_symlink()
  ok=run_lane('actual-eighteen-daa-configured',[UNSHARE,'--pid','--fork','--kill-child=KILL',PYEXE,'-B',daa,W,R,binary,results['native_binary_sha256'],daa_fixture,OUTER,daa_receipt],R,timeout=300,
   want=b'PASS configured DAA: 18 separate native services, 26 exact active replies, 2 prepeer and 16 malformed refusals',private=True)
  results['daa_regression_passed']=ok
  if ok:
   raw=daa_receipt.read_bytes();d=json.loads(raw)
   assert d['candidate_binary_sha256']==results['native_binary_sha256'] and d['service_runs']==18 and d['exact_active_daa_replies']==26 and d['prepeer_daa_refusals']==2 and d['malformed_active_refusals']==16 and d['post_empty_rosters_preserved']==16
   assert d['non_lifecycle_files_unchanged'] and d['actual_loopback_only'] and not d['current_adoption'] and not d['active_current_utxo'] and not d['public_network'] and not d['third_rpc_opened']
   # Exact version/case labels and per-row guards, not aggregate alone.
   want_cases=json.loads(pin(oracle,helpers[oracle]));assert len(want_cases['valid'])==13 and len(want_cases['invalid'])==8
   expected_labels={(v,'v'+v+'-valid13')for v in ('10','11')}|{(v,'v'+v+'-'+x['label'])for v in ('10','11')for x in want_cases['invalid']}
   assert len(d['rows'])==18 and {(x['version'],x['label'])for x in d['rows']}==expected_labels
   for x in d['rows']:
    valid=x['label']=='v'+x['version']+'-valid13'
    assert x['pong'] is True and x['clean_shutdown'] is True and x['rpc_slots_used']==2 and x['third_rpc_opened'] is False
    assert x['prepeer_daa_refused'] is valid and x['active_peer_independent_decode'] is valid and x['post_empty_verified'] is (not valid)
    assert x['active_exact_daa_replies']==(13 if valid else 0) and x['active_status']==(0 if valid else 3)
   results['daa_raw_ephemeral_receipt_sha256']=sha(raw);results['daa_sanitized_receipt']=d
 results['all_gates_passed']=ok
except Exception as exc:
 results['error_type']=type(exc).__name__;print('ERROR_TYPE',type(exc).__name__,flush=True)
finally:
 results['old_source_unchanged']=all(sha((W/'configured-rpc-check-dec27-0725/ws'/n).read_bytes())==h for n,h in ledger(pin(IDLE/'BASE-STAGE-SHA256.txt',BASE)).items())
 final_expected=native if results['private_stage_native_added'] else new
 results['private_stage_unchanged']=same_stage(final_expected)
 results['native_source_stage_verified']=results['private_stage_native_added'] and results['private_stage_unchanged']
 results['all_proposed_input_packages_unchanged']=all(same_pkg(W/p,z)for p,z in composition['input_packages'].items()) and same_pkg(COMPOSED,COMPOSED_MANIFEST) and same_pkg(EVIDENCE,EVIDENCE_MANIFEST) and same_pkg(H,RUNNER_MANIFEST) and same_pkg(RUNTIME40,RUNTIME40_MANIFEST)
 results['tool_and_helper_pins_unchanged']=all(same_pin(p,z)for p,z in (toolpins|helpers).items())
 results['original_fixture_unchanged']=all(same_pin(p,saved[n])for n,p in fs.items()) and all(same_pin(old_dir/'fixtures'/n,z)for n,z in aux.items())
 results['new_source_package_unchanged']=same_pkg(REVIEW,REVIEW_MANIFEST)
 results['old_idle_package_unchanged']=same_pkg(IDLE,IDLE_MANIFEST)
 for name,runtime in [('legacy_copy',legacy_fixture),('daa_copy',daa_fixture)]:
  results[name+'_non_lifecycle_bytes_unchanged']=all(same_pin(runtime/n,z)for n,z in saved.items()if not n.endswith('-lifecycle')) and all(same_pin(runtime/'fixtures'/n,z)for n,z in aux.items())
 results['binary_unchanged']=bool(results.get('native_binary_sha256')) and same_pin(binary,results['native_binary_sha256']) and readonly(binary)
 results['final']=metrics()
 try:results['final_private_cap_verified']=private_cap_is_actual()
 except (AssertionError,OSError,ValueError):results['final_private_cap_verified']=False
 results['final_resource_reserve_ok']=budget(results['final']) and results['final_private_cap_verified']
 try:
  assert_isolated()
  results['final_isolation_unchanged']=readonly('/tmp') and readonly(W) and readonly('/workspace/shared') and results['final_private_cap_verified']
 except (AssertionError,OSError):results['final_isolation_unchanged']=False
 print('FINAL_RECEIPT '+json.dumps(results,sort_keys=True),flush=True)
fields=('all_gates_passed','assertion_enabled','initial_private_cap_verified','final_private_cap_verified','old_source_unchanged','private_stage_unchanged','native_source_stage_verified','loopback_activated_before_native','all_proposed_input_packages_unchanged','tool_and_helper_pins_unchanged','final_resource_reserve_ok','final_isolation_unchanged','original_fixture_unchanged','new_source_package_unchanged','old_idle_package_unchanged','legacy_copy_non_lifecycle_bytes_unchanged','daa_copy_non_lifecycle_bytes_unchanged','binary_unchanged')
sys.exit(0 if all(results.get(k)for k in fields) and not results.get('error_type')else 1)
