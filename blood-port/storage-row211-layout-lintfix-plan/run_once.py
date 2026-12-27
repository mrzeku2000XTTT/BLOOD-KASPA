"""FUTURE single combined row211 verification native test in fresh tmpfs only.
No host cache/DB mutation, standalone private witness bytes, read-only original sources.
Report actual lanes even on failure; never retry a build automatically."""
import os,sys,pathlib as P,hashlib,json,time,subprocess as S,signal,traceback
from prepare_exact import prepare,tree,ledger,SHA
W=P.Path(sys.argv[1]).resolve();R=P.Path(sys.argv[2]).resolve();OUTER=sys.argv[3]
MIB=1024**2;GIB=1024**3;CAP=512*MIB
H=P.Path(__file__).resolve().parent
BLOOD=W/'blood-toolchain-resume/release/blood'
llvm=W/'blood-toolchain-resume/debian/stage/usr/lib/llvm-19/bin'
sysbin=W/'blood-toolchain-resume/debian/stage/usr/bin'
libs=W/'blood-toolchain-resume/debian/stage/usr/lib/x86_64-linux-gnu'
def mem():return int(next(x.split()[1]for x in open('/proc/meminfo')if x.startswith('MemAvailable:')))*1024
def usage(p):
 s=os.statvfs(p)
 return s.f_blocks*s.f_frsize,(s.f_blocks-s.f_bfree)*s.f_frsize,s.f_bavail*s.f_frsize
def metrics():
 t,u,f=usage(R)
 return dict(cap_total=t,cap_used=u,cap_free=f,parent_tmp_free=usage('/tmp')[2],host_mem_available=mem(),host_disk_free=usage(W)[2])
def sanitize(s):return s.replace(str(R),'<capped-tmpfs>').replace(str(W),'<workspace>')
def read_only(p):return bool(os.statvfs(p).f_flag&os.ST_RDONLY)
assert R!=W and R.parent==P.Path('/tmp') and R.name.startswith('row211-layout-')
assert os.readlink('/proc/self/ns/net')!=OUTER
assert usage(R)[0]==CAP and not read_only(R)
assert read_only(W) and read_only('/tmp') and read_only('/workspace/shared')
assert not list(R.iterdir())
print('PRECHECK',json.dumps(metrics()),flush=True)
# Exact stage/fixture plan checked once in read-only workspace.
# Source files, all old DBs and proof trees stay on read-only mounts.
plan=prepare(W,R,OUTER)
ws=R/'ws';manifest=(H/'FINAL-STAGE-SHA256.txt').read_bytes()
assert SHA(manifest)==plan['source_stage_manifest_sha256']
for n in ('home','tmp','cache','config','data','logs'): (R/n).mkdir()
env=dict(PATH=str(llvm)+os.pathsep+str(sysbin)+os.pathsep+'/usr/local/bin:/usr/bin:/bin',
 LD_LIBRARY_PATH=str(libs),LANG='C.UTF-8',
 BLOOD_CC=str(llvm/'clang'),BLOOD_OFFLINE='1',BLOOD_TOOLCHAIN_AUTO='0',BLOOD_NO_VERDICT_CACHE='1',
 PYTHONDONTWRITEBYTECODE='1',HOME=str(R/'home'),TMPDIR=str(R/'tmp'),TMP=str(R/'tmp'),TEMP=str(R/'tmp'),
 XDG_CACHE_HOME=str(R/'cache'),XDG_CONFIG_HOME=str(R/'config'),XDG_DATA_HOME=str(R/'data'),XDG_RUNTIME_DIR=str(R/'tmp'))
results=dict(
 scope='historical row211 supplied serialized layout comparison in existing private verify-read owner only; 03/04 modeled layout, not original serializer output',
 stage_manifest_sha256=plan['source_stage_manifest_sha256'],stage_files=plan['source_stage_files'],stage_bytes=plan['source_stage_bytes'],
 compiler_sha256=plan['compiler_sha256'],clang_sha256=plan['clang_sha256'],fixture_sha256=plan['fixture_sha256'],
 readonly_workspace=True,readonly_parent_tmp=True,readonly_shared=True,private_tmpfs_limit_bytes=CAP,initial=metrics(),
 build_attempts=0,lanes=[],current_admission=False,actual_status=False,actual_write=False,common_consensus_generation=False,
 actual_physical_full_records=False,published=False,public_network=False)
def run_lane(name,args,cwd,timeout=600,stop_at=480*MIB,want=None):
 before=metrics()
 assert before['cap_used']<stop_at and before['parent_tmp_free']>int(2.6*GIB) and before['host_mem_available']>int(4.2*GIB) and before['host_disk_free']>=int(1.15*GIB),('resource preflight',before)
 log=R/'logs'/f'{name}.log';start=time.monotonic();maxused=before['cap_used'];leastparent=before['parent_tmp_free'];leastmem=before['host_mem_available'];leastdisk=before['host_disk_free'];reason=None;last=start
 with log.open('xb')as f:
  p=S.Popen(list(map(str,args)),cwd=cwd,env=env,start_new_session=True,stdout=f,stderr=S.STDOUT)
  while p.poll() is None:
   m=metrics();maxused=max(maxused,m['cap_used']);leastparent=min(leastparent,m['parent_tmp_free']);leastmem=min(leastmem,m['host_mem_available']);leastdisk=min(leastdisk,m['host_disk_free']);now=time.monotonic()
   if now-last>5:
    print('PROGRESS',name,round(now-start,1),'capMiB',round(maxused/MIB,1),'memGiB',round(leastmem/GIB,2),flush=True);last=now
   if m['cap_used']>=stop_at:reason='private tmpfs guard'
   elif m['parent_tmp_free']<=int(2.6*GIB):reason='parent tmpfs reserve'
   elif m['host_mem_available']<=int(4.2*GIB):reason='host memory reserve'
   elif m['host_disk_free']<int(1.15*GIB):reason='host disk reserve'
   elif now-start>timeout:reason='timeout'
   if reason:
    try:os.killpg(p.pid,signal.SIGKILL)
    except ProcessLookupError:pass
    p.wait();break
   time.sleep(.10)
 m=metrics();maxused=max(maxused,m['cap_used']);leastparent=min(leastparent,m['parent_tmp_free']);leastmem=min(leastmem,m['host_mem_available']);leastdisk=min(leastdisk,m['host_disk_free'])
 b=log.read_bytes()
 row=dict(lane=name,returncode=p.returncode,stop_reason=reason,elapsed=round(time.monotonic()-start,3),
 peak_capped_used_bytes=maxused,min_parent_tmpfs_free_bytes=leastparent,min_host_memavailable_bytes=leastmem,min_host_disk_free_bytes=leastdisk,
 log_sha256=SHA(b),log_tail=sanitize(b.decode(errors='replace')[-6000:]),after=m)
 results['lanes'].append(row);print('LANE',json.dumps(row),flush=True)
 return p.returncode==0 and reason is None and (want is None or want in b)
def inputs_unchanged():
 for n,h in plan['original_input_bytes_sha256'].items():assert SHA((W/n).read_bytes())==h,n
 assert SHA(ledger(tree((W/plan['proof_prefix']).parent)))==plan['proof_state_tree_sha256']
 assert SHA(ledger(tree(W/plan['physical_owner'])))==plan['physical_owner_tree_sha256']
 assert SHA(ledger(tree(W/plan['bad_owner'])))==plan['bad_owner_tree_sha256']
 assert SHA((W/plan['physical_archive']).read_bytes())==plan['physical_archive_sha256']
 assert SHA((R/'witness/layout.bin').read_bytes())==plan['fixture_sha256']
 assert ledger(tree(ws))==manifest
try:
 db=R/'fresh-db';common=[BLOOD,'--db',db]
 ok=run_lane('type-check',common+['check','independent211'],ws,timeout=300,want=b'ok: check')
 if ok:ok=run_lane('lint-new-complete',common+['lint','complete'],ws,timeout=300,want=b'ok: 0 lint findings')
 if ok:ok=run_lane('lint-entry',common+['lint','independent211'],ws,timeout=300,want=b'ok: 0 lint findings')
 # These are only old small VM regressions, not the new strict layout witness.
 if ok:ok=run_lane('prior-vm-small-digest',common+['test','complete','--engine','vm','-k','vm exact small archive digest'],ws,timeout=300,want=b'picked=1 executed=1 passed=1 failed=0 skipped=0 refused=0')
 if ok:ok=run_lane('prior-vm-stream-parser',common+['test','complete','--engine','vm','-k','vm one-stream parser'],ws,timeout=300,want=b'picked=1 executed=1 passed=1 failed=0 skipped=0 refused=0')
 if ok:
  results['build_attempts']=1
  exe=R/'new-verify-read'
  ok=run_lane('single-release',common+['build','row211.verify.main','--release','-o',exe],ws,timeout=720)
 if ok:
  assert exe.is_file() and exe.stat().st_size>0 and os.access(exe,os.X_OK)
  results['native_binary_sha256']=SHA(exe.read_bytes());results['native_binary_bytes']=exe.stat().st_size
  print('BUILD_PASS',results['native_binary_sha256'],results['native_binary_bytes'],flush=True)
  runner=W/'storage-row211-supplied-layout-integration-08/package/run_layouts.py'
  args=[sys.executable,'-B',runner,exe,W/plan['input_dir'],W/plan['whole'],W/plan['proof_prefix'],W/plan['physical_owner'],W/plan['physical_archive'],
   R/'witness/layout.bin',W/plan['prior_semantic_receipt'],W/plan['prior_cross_receipt'],W/plan['bad_owner'],R/'native-results']
  ok=run_lane('actual-supplied-layouts',args,R,timeout=1200)
  if ok:
   b=(R/'native-results/receipt.json').read_bytes();q=json.loads(b)
   assert q['binary_sha']==results['native_binary_sha256'] and q['fixture_sha']==plan['fixture_sha256']
   assert len(q['actual_native_runs'])==plan['expected_native_driver_calls'] and sum(i['exit']==0 for i in q['actual_native_runs'])==plan['expected_native_positive_calls']
   assert q['new_layout_reads']==4 and q['new_read_processes']==2 and q['cases_per_read']==105 and q['prefix_refusals_per_read']==1780
   assert q['modeled_03_04_only'] and q['fixture_only'] and not q['current_admission'] and q['proof_state_files_unchanged']==43
   results['actual_native_receipt_sha256']=SHA(b);results['actual_native_receipt']=q
   results['new_native_layout_case_evaluations']=420;results['new_native_prefix_refusals']=7120
 inputs_unchanged();results['all_prior_bytes_and_source_unchanged']=True
except Exception as e:
 results['error']=sanitize(repr(e));print('ERROR',sanitize(traceback.format_exc()[-6000:]),flush=True)
finally:
 results['final']=metrics()
 results['native_binary_completed']=bool(results.get('native_binary_sha256'))
 results['supplied_layout_verified']=bool(results.get('actual_native_receipt_sha256'))
 print('FINAL_RECEIPT '+json.dumps(results,sort_keys=True),flush=True)
 # An incomplete lane is explicit failure/stop, not a successful test run.
 if not results['supplied_layout_verified'] or not results.get('all_prior_bytes_and_source_unchanged'):raise SystemExit(1)
