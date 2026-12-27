"""One exact source-stage native test; no host cache writes or production endpoint."""
import os,sys,pathlib as P,hashlib,json,time,subprocess as S,signal,traceback,shutil,importlib.util
W=P.Path(sys.argv[1]).resolve();R=P.Path(sys.argv[2]).resolve();OUT=sys.argv[3:]
GIB=1024**3;MIB=1024**2;CAP=256*MIB
SOURCE=W/'capture-native-short-write-proposal/package';M=SOURCE/'PACKAGE-SHA256.txt'
MAN='5ff9c20303155012ff22dd50f23bb9b25e9ed9b0fda5c782d6052fe0cc22e821'
BLOOD=W/'blood-toolchain-resume/release/blood'
LLVM=W/'blood-toolchain-resume/debian/stage/usr/lib/llvm-19/bin'
SYSBIN=W/'blood-toolchain-resume/debian/stage/usr/bin'
LIBS=W/'blood-toolchain-resume/debian/stage/usr/lib/x86_64-linux-gnu'
sha=lambda b:hashlib.sha256(b).hexdigest()
def mem():return int(next(x.split()[1] for x in open('/proc/meminfo') if x.startswith('MemAvailable:')))*1024
def stats(p):
 s=os.statvfs(p);return s.f_blocks*s.f_frsize,(s.f_blocks-s.f_bfree)*s.f_frsize,s.f_bavail*s.f_frsize
def metrics():
 t,u,f=stats(R);return dict(cap_total=t,cap_used=u,cap_free=f,parent_tmp_free=stats('/tmp')[2],host_mem_available=mem())
def ro(p):return bool(os.statvfs(p).f_flag&os.ST_RDONLY)
def clean(s):return s.replace(str(R),'<capped-tmpfs>').replace(str(W),'<workspace>')
results={'scope':'actual isolated loopback native Net positive short kernel write test; not capture adapter/authority','stage_manifest_sha256':MAN,'stage_files':0,'stage_bytes':0,'compiler_sha256':sha(BLOOD.read_bytes()),'tmpfs_limit_bytes':CAP,'lanes':[],'check_ok':False,'lint_ok':False,'native_pass':False,'public_network':False,'current_adoption':False,'original_stage_cache_writes':False}
try:
 assert [os.readlink('/proc/self/ns/'+n) for n in ('net','user','mnt','pid')]!=OUT
 assert all(os.readlink('/proc/self/ns/'+n)!=o for n,o in zip(('net','user','mnt','pid'),OUT))
 assert stats(R)[0]==CAP and not ro(R)
 assert all(ro(p) for p in ('/tmp',W,'/workspace/shared')),'readonly guard failed'
 assert stats('/tmp')[2]>=3*GIB and mem()>=5*GIB,'resource floor preflight'
 assert not list(R.iterdir()),'private new tmpfs is nonempty'
 ISO=W/'node-wave8-6a08c87/blood-port/peer-rust-reference-loopback/isolation.py'
 assert sha(ISO.read_bytes())=='7e42261c62ceb410fa3be62a36c287272d7e2800713c859f29ba43b52b98a66c'
 spec=importlib.util.spec_from_file_location('pinned_isolation',ISO);iso=importlib.util.module_from_spec(spec);spec.loader.exec_module(iso)
 isolation,check_routes=iso.activate(OUT[0]);check_routes()
 assert isolation['interfaces']==['lo'] and isolation['bind_verified']
 results['isolation_source_sha256']=sha(ISO.read_bytes())
 try:os.sched_setaffinity(0,set(sorted(os.sched_getaffinity(0))[:2]))
 except (OSError,AttributeError):pass
 results['namespace_distinct']=True;results['loopback_only']=True;results['read_only_parent_tmp_workspace_shared']=True
 results['initial']=metrics()
 print('PRECHECK',json.dumps(results['initial']),flush=True)
 assert sha(M.read_bytes())==MAN
 records={n:h for h,n in (l.split('  ',1) for l in M.read_text().splitlines())}
 assert len(records)==6
 stage=R/'package';stage.mkdir()
 for n,h in records.items():
  p=SOURCE/n;assert p.is_file() and not p.is_symlink();b=p.read_bytes();assert sha(b)==h,n
  q=stage/n;q.parent.mkdir(parents=True,exist_ok=True)
  with q.open('xb') as f:f.write(b)
  results['stage_files']+=1;results['stage_bytes']+=len(b)
 assert {str(p.relative_to(stage)):sha(p.read_bytes()) for p in stage.rglob('*') if p.is_file()}==records
 source_pins=json.loads((stage/'SOURCE-PINS.json').read_bytes())
 for rec in source_pins['sources']:
  p=W/rec['path'];assert p.is_file() and sha(p.read_bytes())==rec['sha256'],rec['path']
 results['source_pins_verified']=len(source_pins['sources'])
 for n in ('tmp','home','cache','config','data','logs'):(R/n).mkdir()
 env=dict(LANG='C',LC_ALL='C',BLOOD_OFFLINE='1',BLOOD_TOOLCHAIN_AUTO='0',BLOOD_NO_VERDICT_CACHE='1',PYTHONDONTWRITEBYTECODE='1',HOME=str(R/'home'),TMPDIR=str(R/'tmp'),TMP=str(R/'tmp'),TEMP=str(R/'tmp'),XDG_CACHE_HOME=str(R/'cache'),XDG_CONFIG_HOME=str(R/'config'),XDG_DATA_HOME=str(R/'data'),XDG_RUNTIME_DIR=str(R/'tmp'),BLOOD_CC=str(LLVM/'clang'))
 env['PATH']=str(LLVM)+os.pathsep+str(SYSBIN)+os.pathsep+'/usr/bin:/bin';env['LD_LIBRARY_PATH']=str(LIBS)
 ws=stage/'test-stage'
 def run(name,args,timeout=180):
  before=metrics();assert before['cap_used']<236*MIB and before['parent_tmp_free']>=3*GIB and before['host_mem_available']>=5*GIB,('resource floor',before)
  log=R/'logs'/f'{name}.log';start=time.monotonic();peak=before['cap_used'];minp=before['parent_tmp_free'];minm=before['host_mem_available'];reason=None;last=start
  with log.open('xb') as f:
   p=S.Popen([str(BLOOD),'--db',str(R/'fresh-db'),*args],cwd=ws,env=env,start_new_session=True,stdout=f,stderr=S.STDOUT)
   while p.poll() is None:
    m=metrics();peak=max(peak,m['cap_used']);minp=min(minp,m['parent_tmp_free']);minm=min(minm,m['host_mem_available']);now=time.monotonic()
    if now-last>5:print('PROGRESS',name,round(now-start,1),'cap_MiB',round(peak/MIB,1),'parent_GiB',round(minp/GIB,2),'mem_GiB',round(minm/GIB,2),flush=True);last=now
    if m['cap_used']>=246*MIB or m['parent_tmp_free']<3*GIB or m['host_mem_available']<5*GIB or now-start>timeout:
     reason='cap budget guard' if m['cap_used']>=246*MIB else ('parent /tmp floor' if m['parent_tmp_free']<3*GIB else ('memory floor' if m['host_mem_available']<5*GIB else 'timeout'))
     try:os.killpg(p.pid,signal.SIGKILL)
     except ProcessLookupError:pass
     p.wait();break
    time.sleep(.10)
  m=metrics();peak=max(peak,m['cap_used']);minp=min(minp,m['parent_tmp_free']);minm=min(minm,m['host_mem_available'])
  r=dict(lane=name,returncode=p.returncode,stop_reason=reason,elapsed=round(time.monotonic()-start,3),peak_capped_used_bytes=peak,min_parent_tmpfs_free_bytes=minp,min_host_memavailable_bytes=minm,log_sha256=sha(log.read_bytes()),log_text=clean(log.read_text(errors='replace')[-12000:]),after=m)
  results['lanes'].append(r);print('LANE',json.dumps(r),flush=True)
  return p.returncode==0 and reason is None
 results['check_ok']=run('check',['check','probe'])
 if results['check_ok']:
  results['lint_ok']=run('lint',['lint','probe'])
 if results['lint_ok']:
  results['native_pass']=run('native',['test','probe','--engine','native','--timeout','15','--show-output'],timeout=180)
 # Verify staged source bytes still unchanged after lane (generated files allowed only in cap).
 check_routes()
 results['stage_original_bytes_unchanged']=all(sha((stage/n).read_bytes())==h for n,h in records.items())
except Exception as e:
 results['error']=clean(repr(e));print('ERROR',clean(traceback.format_exc()[-8000:]),flush=True)
finally:
 results['final']=metrics();print('FINAL_RECEIPT '+json.dumps(results,sort_keys=True),flush=True)
