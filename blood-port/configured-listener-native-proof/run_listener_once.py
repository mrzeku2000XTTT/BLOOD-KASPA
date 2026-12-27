#!/usr/bin/env python3
"""One new configured listener verification release in authorized hard-capped tmpfs.
No host disk cache writes, no deletion, no public network. Receipt to stdout only.
"""
import os,sys,pathlib as P,hashlib,json,time,subprocess as S,signal,stat,shutil,traceback
W=P.Path(sys.argv[1]).resolve();R=P.Path(sys.argv[2]).resolve();OUTER=sys.argv[3]
MIB=1024**2;GIB=1024**3;CAP=700*MIB
SOURCE=W/'configured-rpc-check-dec27-0725/ws'; MANIFEST=W/'configured-rpc-typevm-20261227/FINAL-STAGE-SHA256.txt'; expected_manifest='2b6501d23f4540f5f3ed2e6e47d2515734879ec900943fe275e174f2add857ab'
FOOTPRINT=W/'configured-rpc-build-footprint-20261227'; HARNESS=W/'archive-front-driver-harness-20261227/verify_archive_driver.py'
BLOOD=W/'blood-toolchain-resume/release/blood';llvm=W/'blood-toolchain-resume/debian/stage/usr/lib/llvm-19/bin';sysbin=W/'blood-toolchain-resume/debian/stage/usr/bin';libs=W/'blood-toolchain-resume/debian/stage/usr/lib/x86_64-linux-gnu'
BP=W/'node-wave8-6a08c87/blood-port';RUST=W/'rusty-kaspa-reference-resume'; WRITER=W/'audit-qualified-color-rpc-20261227/fresh/writer-exe'
sha=lambda b:hashlib.sha256(b).hexdigest()
def mem():return int(next(x.split()[1] for x in open('/proc/meminfo') if x.startswith('MemAvailable:')))*1024
def usage(p):
 s=os.statvfs(p);return s.f_blocks*s.f_frsize,(s.f_blocks-s.f_bfree)*s.f_frsize,s.f_bavail*s.f_frsize
def metrics():
 t,u,f=usage(R);p=usage('/tmp');return dict(cap_total=t,cap_used=u,cap_free=f,parent_tmp_free=p[2],host_mem_available=mem())
def sanitize(s):return s.replace(str(R),'<capped-tmpfs>').replace(str(W),'<workspace>')
def readonly(p):return bool(os.statvfs(p).f_flag&os.ST_RDONLY)
assert os.readlink('/proc/self/ns/net')!=OUTER;assert usage(R)[0]==CAP and not readonly(R)
assert readonly('/tmp') and readonly(W) and readonly('/workspace/shared'), 'read-only mount guards unavailable'
assert usage('/tmp')[2] >= int(2.5*GIB) and mem()>=4*GIB
assert not list(R.iterdir());print('PRECHECK',json.dumps(metrics()),flush=True)
# Copy only already corrected exact source manifest; no retained DB copied.
raw=MANIFEST.read_bytes();assert sha(raw)==expected_manifest
source_hashes={n:h for h,n in (l.split('  ',1) for l in raw.decode().splitlines())};assert len(source_hashes)==475
ws=R/'ws';ws.mkdir();total=0
for n,h in source_hashes.items():
 src=SOURCE/n;assert src.is_file() and not src.is_symlink();b=src.read_bytes();assert sha(b)==h,n;total+=len(b)
 p=ws/n;p.parent.mkdir(parents=True,exist_ok=True)
 with p.open('xb') as f:f.write(b)
assert total==9170596
assert {str(x.relative_to(ws)):sha(x.read_bytes()) for x in ws.rglob('*') if x.is_file()}==source_hashes
for n in ('tmp','home','cache','config','data','logs'): (R/n).mkdir()
env=dict(os.environ,BLOOD_OFFLINE='1',BLOOD_TOOLCHAIN_AUTO='0',BLOOD_NO_VERDICT_CACHE='1',PYTHONDONTWRITEBYTECODE='1',HOME=str(R/'home'),TMPDIR=str(R/'tmp'),TMP=str(R/'tmp'),TEMP=str(R/'tmp'),XDG_CACHE_HOME=str(R/'cache'),XDG_CONFIG_HOME=str(R/'config'),XDG_DATA_HOME=str(R/'data'),XDG_RUNTIME_DIR=str(R/'tmp'),BLOOD_CC=str(llvm/'clang'))
env['PATH']=str(llvm)+os.pathsep+str(sysbin)+os.pathsep+env['PATH'];env['LD_LIBRARY_PATH']=str(libs)+os.pathsep+env.get('LD_LIBRARY_PATH','')
results={'scope':'fresh exact same configured full daemon source, corrected original schema include test of actual isolated configured network listener, no current adoption','stage_manifest_sha256':expected_manifest,'stage_files':len(source_hashes),'stage_bytes':total,'compiler_sha256':sha(BLOOD.read_bytes()),'readonly_workspace':True,'readonly_parent_tmp':True,'readonly_shared':True,'tmpfs_limit_bytes':CAP,'initial':metrics(),'build_attempts':0,'lanes':[],'current_adoption':False,'public_network':False}
def run_lane(name,args,cwd,timeout=720,stop_at=660*MIB):
 before=metrics();assert before['cap_used'] < stop_at and before['parent_tmp_free']>int(2.6*GIB) and before['host_mem_available']>int(4.2*GIB),('resource preflight',before)
 log=R/'logs'/f'{name}.log';start=time.monotonic();maxused=before['cap_used'];leastparent=before['parent_tmp_free'];leastmem=before['host_mem_available'];reason=None;last=start
 with log.open('xb') as f:
  p=S.Popen(list(map(str,args)),cwd=cwd,env=env,start_new_session=True,stdout=f,stderr=S.STDOUT)
  while p.poll() is None:
   m=metrics();maxused=max(maxused,m['cap_used']);leastparent=min(leastparent,m['parent_tmp_free']);leastmem=min(leastmem,m['host_mem_available']);now=time.monotonic()
   if now-last>5:print('PROGRESS',name,round(now-start,1),'capMiB',round(maxused/MIB,1),'memGiB',round(leastmem/GIB,2),'parentTmpGiB',round(leastparent/GIB,2),flush=True);last=now
   if m['cap_used']>=stop_at or m['parent_tmp_free']<=int(2.6*GIB) or m['host_mem_available']<=int(4.2*GIB) or now-start>timeout:
    reason='private tmpfs guard' if m['cap_used']>=stop_at else 'parent tmpfs reserve' if m['parent_tmp_free']<=int(2.6*GIB) else 'host memory reserve' if m['host_mem_available']<=int(4.2*GIB) else 'timeout'
    try:os.killpg(p.pid,signal.SIGKILL)
    except ProcessLookupError:pass
    p.wait();break
   time.sleep(.10)
 m=metrics();maxused=max(maxused,m['cap_used']);leastparent=min(leastparent,m['parent_tmp_free']);leastmem=min(leastmem,m['host_mem_available'])
 r=dict(lane=name,returncode=p.returncode,stop_reason=reason,elapsed=round(time.monotonic()-start,3),peak_capped_used_bytes=maxused,min_parent_tmpfs_free_bytes=leastparent,min_host_memavailable_bytes=leastmem,log_sha256=sha(log.read_bytes()),log_tail=sanitize(log.read_text(errors='replace')[-6000:]),after=m)
 results['lanes'].append(r);print('LANE',json.dumps(r),flush=True)
 return p.returncode==0 and reason is None# Exact original reference helper/source check is also run before native
# build; no test process is started if the source/path proof fails.
FIX=W/'configured-native-hardcap-20261227/configured_listener_schema_fix.py'
FIX_SHA='229983683e42ffb69cdd1d4b800f12ffbac41f24acae2f15cc43fdac38fbf63d'
PRIOR=W/'configured-native-hardcap-20261227/VERIFICATION.json';PRIOR_SHA='131e41dae60a7e85c856190957e825865866f7524d9d84b66f42247af43683fc'
prior_bytes=PRIOR.read_bytes();assert sha(prior_bytes)==PRIOR_SHA;prior=json.loads(prior_bytes)
assert sha(FIX.read_bytes())==FIX_SHA
assert prior['stage_files']==475 and prior['stage_bytes']==total and prior['stage_manifest_sha256']==expected_manifest
VERIFIER=BP/'tn10-configured-loopback-node/verify.py'
try:
 sourcecheck=run_lane('reference-schema-sourcecheck',[sys.executable,'-B',FIX,'--check-source',VERIFIER,RUST],R,timeout=10)
 assert sourcecheck, 'exact pinned schema/source check failed before any build'
 results['source_fix_sha256']=FIX_SHA;results['prior_release_receipt_sha256']=PRIOR_SHA;results['prior_same_stage_executable_sha256']=prior['native_binary_sha256']
 results['build_attempts']=1
 binary=R/'new-configured-native';ok=run_lane('single-new-release',[BLOOD,'--db',R/'fresh-db','build','kaspa.tn10_native_node.main','--release','-o',binary],ws)
 if ok:
  assert binary.is_file() and binary.stat().st_size>0 and os.access(binary,os.X_OK)
  binary_sha=sha(binary.read_bytes());results['native_binary_sha256']=binary_sha;results['native_binary_bytes']=binary.stat().st_size
  results['binary_sha_matches_prior_exact_stage']=binary_sha==prior['native_binary_sha256']
  print('BUILD_PASS',binary_sha,binary.stat().st_size,'exact_binary_match',results['binary_sha_matches_prior_exact_stage'],flush=True)
  # Build output stays inside the 700MiB cap. Copy only exact known private
  # verified fixture generation15 files and the original fixture roster.
  old=W/'daemon-configured-runtime-04b';runtime=R/'configured-fixture';runtime.mkdir()
  fs=[p for p in old.iterdir() if p.name.startswith('private-node-') and p.is_file()]
  assert fs and all(not p.is_symlink() for p in fs)
  saved={p.name:sha(p.read_bytes())for p in fs};assert saved==prior['configured_listener_fixture_sha256']
  for p in fs:shutil.copyfile(p,runtime/p.name)
  assert {p.name:sha(p.read_bytes()) for p in runtime.iterdir()}==saved
  dat=runtime/'fixtures';dat.mkdir();fixture_sha={}
  for p in sorted((old/'fixtures').iterdir()):
   assert p.is_file() and not p.is_symlink();shutil.copyfile(p,dat/p.name);fixture_sha[p.name]=sha(p.read_bytes())
  manifest=json.loads((BP/'tn10-native-catalog-extension/fixture-manifest.json').read_bytes());assert fixture_sha['expanded.roster']==manifest['files']['expanded.roster']['sha256']
  results['configured_fixture_source_file_count']=len(saved);results['configured_fixture_source_digests_match_previous']=True
  results['configured_fixture_source_digests_sha256']=sha(json.dumps(saved,sort_keys=True).encode())
  results['configured_listener_verifier_sha256']=sha(VERIFIER.read_bytes());receipt=R/'configured-listener.json'
  cfgok=run_lane('actual-configured-listener-fixed-schema',['unshare','--pid','--fork','--kill-child=KILL',sys.executable,'-B',FIX,VERIFIER,RUST,binary,runtime,'/usr/bin/vtkprotoc-pv5.13',OUTER,receipt],R,timeout=1500)
  results['configured_full_regression_passed']=cfgok
  if cfgok:
   raw=receipt.read_bytes();parsed=json.loads(raw);results['configured_listener_raw_ephemeral_receipt_sha256']=sha(raw)
   # Only sanitized metrics/hashes/booleans, never wire captures, peer IDs,
   # actual ports, fixture bytes, or private root paths in workspace logs.
   runs=[]
   for row in parsed['fixed_and_ephemeral_runs']:
    peer=row['peer_decoded']
    runs.append(dict(server_protocol=row['server_protocol'],client_protocol=row['client_protocol'],negotiated_protocol=row['negotiated_protocol'],requested_ephemeral=all(x==0 for x in row['requested']),matched_explicit_ports=row['matched_explicit_ports'],pong=row['pong'],exact_rpc_replies=row['exact_rpc_replies'],rpc_sha256=row['rpc_sha256'],post_empty_sha256=row['post_empty_sha256'],clean_shutdown=row['clean_shutdown'],peer_independent_protobuf_decoded=peer['decoded_with_independent_protoc'],peer_advertised_protocol=peer['advertised_protocol'],peer_address_omitted=peer['address_omitted']))
   sanitized={k:v for k,v in parsed.items() if k!='fixed_and_ephemeral_runs'};sanitized['actual_sanitized_run_metrics']=runs
   assert len(runs)==5 and len(sanitized['preflight_refusals'])==12 and sanitized['exact_total_rpc_replies']==65
   assert all(x['peer_independent_protobuf_decoded'] and x['pong'] and x['clean_shutdown'] and x['matched_explicit_ports'] for x in runs)
   assert sanitized['real_sigkill_and_explicit_recovery'] and sanitized['occupied_rpc_clean_refusal'] and sanitized['normal_dirty_refusal'] and sanitized['non_lifecycle_files_unchanged'] and not sanitized['current_admission'] and not sanitized['active_current_utxo']
   results['configured_listener_sanitized_receipt']=sanitized
   # If binary is bit-identical, prior 90-process archive receipt already
   # covers this exact compiled code, so no redundant native archive run.
   results['prior_90_call_archive_evidence_applies_by_exact_binary_sha']=results['binary_sha_matches_prior_exact_stage']
   if results['binary_sha_matches_prior_exact_stage']:results['prior_archive_receipt_sha256']=prior['archive_action_receipt_sha256']
   else:results['archive_smoke_not_repeated']='source pins exact but binary differs; prior native archive result not attributed to this new binary; no archive retest authorized in this listener lane'
 else:results['native_binary_completed']=False
except Exception as exc:
 results['error']=sanitize(repr(exc));print('ERROR',sanitize(traceback.format_exc()[-6000:]),flush=True)
finally:
 results['final']=metrics();results['native_binary_completed']=bool(results.get('native_binary_sha256'))
 print('FINAL_RECEIPT '+json.dumps(results,sort_keys=True),flush=True)
