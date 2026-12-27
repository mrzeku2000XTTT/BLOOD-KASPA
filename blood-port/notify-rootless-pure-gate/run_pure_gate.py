#!/usr/bin/env python3
"""Future serial slot only. Exact pure two-package controls: no runtime entry,
filesystem/network capabilities in target code, listener, DB state or event.
One fresh compiler DB in authorized 256MiB hard-capped tmpfs. No retry.
"""
import os,sys,pathlib as P,json,hashlib,subprocess as S,time,signal,traceback,re
assert len(sys.argv)==6 and sys.argv[5]=='--serial-test-slot-approved'
W, R, BP, RUST, _approved=map(P.Path,sys.argv[1:])
W=W.resolve();R=R.resolve();BP=BP.resolve();RUST=RUST.resolve()
OUTER=os.environ['PURE_GATE_OUTER_NETNS'];assert os.readlink('/proc/self/ns/net')!=OUTER
ROOT=W/'notify-rootless-pure-gate-20261227';PRIOR=W/'archive-rpc-notify-controls-20261227'
PLAN=ROOT/'PURE-PROJECTION.json';sha=lambda b:hashlib.sha256(b).hexdigest()
# Exact pinned projection plan; check actual package hash below at launch.
assert sha(PLAN.read_bytes())=='47248dcad545eab45cc33ba32ab01f4036a8610fa4c868a8d18a3f0ef4e6fa5e'
plan=json.loads(PLAN.read_bytes());assert plan['packages']==2 and plan['test_blocks']==6 and plan['source_bytes']==16540 and plan['capabilities']==[]
MIB=1024**2;GIB=1024**3;CAP=256*MIB;GUARD=232*MIB
BLOOD=W/'blood-toolchain-resume/release/blood';assert sha(BLOOD.read_bytes())=='00ef5d447d5caaf6ee633e00cf645aeb4904c7fd9f0e381145721d99067bfc88'
llvm=W/'blood-toolchain-resume/debian/stage/usr/lib/llvm-19/bin';sysbin=W/'blood-toolchain-resume/debian/stage/usr/bin';libs=W/'blood-toolchain-resume/debian/stage/usr/lib/x86_64-linux-gnu'
def usage(p):
 s=os.statvfs(p);return s.f_blocks*s.f_frsize,(s.f_blocks-s.f_bfree)*s.f_frsize,s.f_bavail*s.f_frsize
def mem():return int(next(x.split()[1] for x in open('/proc/meminfo') if x.startswith('MemAvailable:')))*1024
def metric():
 t,u,f=usage(R);return dict(cap_total=t,cap_used=u,cap_free=f,outer_tmp_free=usage('/tmp')[2],host_mem_available=mem())
def ro(p):return bool(os.statvfs(p).f_flag&os.ST_RDONLY)
assert usage(R)[0]==CAP and not ro(R) and ro('/tmp') and ro(W) and ro('/workspace/shared')
assert not list(R.iterdir()) and usage('/tmp')[2]>int(2.6*GIB) and mem()>int(4.2*GIB)
for n in ('tmp','home','cache','config','data','logs'):(R/n).mkdir()
env=dict(os.environ,BLOOD_OFFLINE='1',BLOOD_TOOLCHAIN_AUTO='0',BLOOD_NO_VERDICT_CACHE='1',PYTHONDONTWRITEBYTECODE='1',HOME=str(R/'home'),TMPDIR=str(R/'tmp'),TMP=str(R/'tmp'),TEMP=str(R/'tmp'),XDG_CACHE_HOME=str(R/'cache'),XDG_CONFIG_HOME=str(R/'config'),XDG_DATA_HOME=str(R/'data'),XDG_RUNTIME_DIR=str(R/'tmp'),BLOOD_CC=str(llvm/'clang'))
env['PATH']=str(llvm)+os.pathsep+str(sysbin)+os.pathsep+env['PATH'];env['LD_LIBRARY_PATH']=str(libs)+os.pathsep+env.get('LD_LIBRARY_PATH','')
ws=R/'source';db=R/'fresh-db';rec={'status':'RUNNING_SERIAL_PURE_ONLY','target_runtime_entry':False,'target_caps':[],'source_plan_sha256':sha(PLAN.read_bytes()),'source_plan':plan,'compiler_sha256':sha(BLOOD.read_bytes()),'hard_cap_bytes':CAP,'initial':metric(),'lanes':[],'public_network':False,'current_notification_registration':False,'current_adoption':False,'actual_event_emitted':False,'compiler_retry':False}
def scrub(s):return s.replace(str(R),'<pure-tmpfs>').replace(str(W),'<workspace>')
def lane(name,args,cwd,timeout=240):
 m=metric();assert m['cap_used']<GUARD and m['outer_tmp_free']>int(2.6*GIB) and m['host_mem_available']>int(4.2*GIB),m
 peak=m['cap_used'];fmin=m['outer_tmp_free'];mmin=m['host_mem_available'];start=time.monotonic();why=None;log=R/'logs'/f'{name}.log'
 with log.open('xb') as out:
  p=S.Popen(list(map(str,args)),cwd=cwd,env=env,stdout=out,stderr=S.STDOUT,start_new_session=True)
  while p.poll() is None:
   m=metric();peak=max(peak,m['cap_used']);fmin=min(fmin,m['outer_tmp_free']);mmin=min(mmin,m['host_mem_available'])
   if m['cap_used']>=GUARD or m['outer_tmp_free']<=int(2.6*GIB) or m['host_mem_available']<=int(4.2*GIB) or time.monotonic()-start>timeout:
    why='capped scratch guard' if m['cap_used']>=GUARD else 'outer tmpfs floor' if m['outer_tmp_free']<=int(2.6*GIB) else 'host memory floor' if m['host_mem_available']<=int(4.2*GIB) else 'timeout'
    try:os.killpg(p.pid,signal.SIGKILL)
    except ProcessLookupError:pass
    p.wait();break
   time.sleep(.10)
 m=metric();peak=max(peak,m['cap_used']);fmin=min(fmin,m['outer_tmp_free']);mmin=min(mmin,m['host_mem_available']);raw=log.read_bytes()
 row=dict(lane=name,returncode=p.returncode,stop_reason=why,elapsed=round(time.monotonic()-start,3),peak_cap_used=peak,min_outer_tmp_free=fmin,min_host_memavailable=mmin,log_sha256=sha(raw),log_tail=scrub(raw.decode(errors='replace')[-8000:]),after=m)
 rec['lanes'].append(row);print('LANE '+json.dumps(row),flush=True)
 return p.returncode==0 and why is None
try:
 assert lane('existing-official-shape-recheck',[sys.executable,'-B',PRIOR/'generate_vectors.py','--rust',RUST,'--archive-receipt',BP/'archive-context-windows/source-receipt.json'],R,15)
 assert lane('source-exact-projection',[sys.executable,'-B',ROOT/'derive_workspace.py','--blood-port',BP,'--proposal',PRIOR,'--out',ws],R,15)
 assert {str(f.relative_to(ws)):sha(f.read_bytes()) for f in ws.rglob('*') if f.is_file()}==plan['source_sha256']
 assert lane('pure-check',[BLOOD,'--db',db,'check','notify-pure'],ws,120)
 assert lane('pure-lint',[BLOOD,'--db',db,'lint','notify-pure'],ws,120)
 assert 'ok: 0 lint findings' in rec['lanes'][-1]['log_tail']
 assert lane('pure-vm',[BLOOD,'--db',db,'test','notify-pure','--engine','vm','--timeout','120'],ws,240)
 assert re.search(r'ok listed=\d+ picked=6 executed=6 passed=6 failed=0 skipped=0 refused=0',rec['lanes'][-1]['log_tail']), 'VM did not execute and pass all six expected tests'
 rec['vm_six_pure_tests_passed']=True
 assert lane('pure-native',[BLOOD,'--db',db,'test','notify-pure','--engine','native','--release','--timeout','180'],ws,360)
 assert re.search(r'ok listed=\d+ picked=6 executed=6 passed=6 failed=0 skipped=0 refused=0',rec['lanes'][-1]['log_tail']), 'native did not execute and pass all six expected tests'
 rec['native_six_pure_tests_passed']=True
 # Source content remains exact, even if compiler adds non-source metadata.
 assert {n:sha((ws/n).read_bytes()) for n in plan['source_sha256']}==plan['source_sha256']
 rec['status']='PURE_SIX_VM_AND_SIX_NATIVE_PASSED'
except Exception as exc:
 rec['status']='STOPPED_AT_FIRST_FAILED_GATE_NO_RETRY';rec['error']=scrub(repr(exc));print('ERROR '+scrub(traceback.format_exc()[-8000:]),flush=True)
finally:
 rec['final']=metric();print('FINAL_RECEIPT '+json.dumps(rec,sort_keys=True),flush=True)

sys.exit(0 if rec['status']=='PURE_SIX_VM_AND_SIX_NATIVE_PASSED' else 1)
