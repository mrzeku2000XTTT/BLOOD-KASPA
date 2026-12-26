#!/usr/bin/env python3
"""Latest actual unified native production compact CLI, same independently
pinned source-window oracle and actual old immutable source fixture. Real
production SIGKILL between immutable expansion and active pointer. No
fixture-only native stage hook, no live/current state operations.
"""
from pathlib import Path
import argparse,hashlib,json,shutil,signal,stat,subprocess,sys,time
H=Path(__file__).resolve().parent;P=H.parent;S=P/'tn10-compacted-evidence-store';sha=lambda b:hashlib.sha256(b).hexdigest()
a=argparse.ArgumentParser();a.add_argument('binary',type=Path);a.add_argument('old_prefix',type=Path);a.add_argument('capacity_prefix',type=Path);a.add_argument('roster',type=Path);a.add_argument('workspace',type=Path);z=a.parse_args();d=z.workspace.resolve();d.mkdir(parents=True,exist_ok=False);ex=z.binary.resolve()
b=json.loads((P/'tn10-public-capture32-adapter/fixture-manifest.json').read_text());c=json.loads((P/'tn10-durable-evidence-capacity/oracle.json').read_text());o=json.loads((S/'oracle.json').read_text());es=o['generations'];ref=b['reference_pin']
subprocess.run([sys.executable,str(S/'generate.py'),str(z.old_prefix),str(z.capacity_prefix)],check=True,timeout=180)
orig={p.name:sha(p.read_bytes())for p in z.old_prefix.parent.glob('node-*')if stat.S_ISREG(p.lstat().st_mode)};cap={p.name:sha(p.read_bytes())for p in z.capacity_prefix.parent.glob('node-*')if stat.S_ISREG(p.lstat().st_mode)};assert len(orig)==109 and len(cap)==151
old=d/'old-copy';old.mkdir();oc=old/'node'
for n in orig:shutil.copyfile(z.old_prefix.parent/n,old/n)
ready=d/'native-ready-copy';ready.mkdir();rp=ready/'node'
for n in cap:shutil.copyfile(z.capacity_prefix.parent/n,ready/n)
roster=d/'roster';shutil.copyfile(z.roster,roster);assert sha(roster.read_bytes())==o['roster_sha256']
wires=d/'wire';subprocess.run([sys.executable,str(P/'tn10-public-capture32-adapter/generate.py'),'--check','--emit',str(wires)],check=True,timeout=180)
bodies=d/'bodies';subprocess.run([sys.executable,str(P/'tn10-durable-evidence-capacity/generate.py'),'--emit',str(bodies)],check=True,timeout=180)
dst=d/'compact';dst.mkdir();prefix=dst/'window'
def tree(p=None):
 if p is None:p=dst
 return {x.name:sha(x.read_bytes())for x in p.iterdir()if x.is_file()}
def cmdargs(prefix,mode,*xs):return [str(ex),'--offline-acquire',str(prefix),str(roster),o['roster_sha256'],mode,ref,*map(str,xs)]
def run(mode,*xs,bad=False,p=None):
 if p is None:p=prefix
 before=tree(p.parent);r=subprocess.run(cmdargs(p,mode,*xs),capture_output=True,text=True,timeout=420)
 if bad:
  assert r.returncode==2 and tree(p.parent)==before,(mode,r.returncode,r.stdout,r.stderr);print('PASS unified no-write refusal',mode,r.stderr.strip(),flush=True);return r.stderr.strip()
 assert r.returncode==0,(mode,r.returncode,r.stdout,r.stderr);return json.loads(r.stdout),before

def pointer():return dst/'window-compact-active'
def compare(x,e):
 assert x['mode']=='offline-compact-evidence' and not any(x[k]for k in ('nativeLifecycleAttached','currentImportAllowed','activeStateWriteAllowed','networkStarted','synced'))and x['requireIndependentCurrentAuthority']
 s=x['compact'];q=x['multiroute']
 for k in ('compact_revision','compact_digest','original_revision','generation','catalogue','source','target','checkpoint','visible','events','evidence','source_windows','objects','headers','bodies','relay_wires','isolated','staged','input_refs','high_water','closure_pin','phase_pin','uncaptured','raw_equivalent_bytes','compact_bytes','object_bytes'):
  assert s[k]==e[k],(k,s[k],e[k])
 assert s['historical_replay_only'] and not s['current_admission_allowed']and not s['active_utxo']
 assert q['closurePin']==e['closure_pin']and q['phasePin']==e['phase_pin']and q['awaitingUncaptured']==e['uncaptured'] and not any(q[k]for k in ('actualHistoryAuthorized','currentAdmission','activeUtxo','transmissionAllowed'))
 f=dst/('window-compact-manifest-'+e['compact_digest']);assert sha(f.read_bytes())==e['compact_digest']and f.stat().st_size==e['manifest_bytes'];return s

def status(i):
 x,before=run('compact-status');assert tree()==before and pointer().read_bytes()[8:40].hex()==es[i]['compact_digest'];s=compare(x,es[i]);print('PASS latest unified compact',i,'original',s['original_revision'],'source',s['visible'],'evidence',s['evidence'],'blobs',s['objects'],'phase',s['phase_pin'][:12],flush=True);return s
# Same exact latest binary retains old real current-state readiness gate.
x,before=run('state-readiness',p=rp);assert tree(ready)==before==cap
assert x['event']=='state-readiness' and x['current']['reviewPin']=='a762e892067d7f086400a922bcb9e2680a057b5c72263c9db680218f565dbd16' and x['current']['evidenceCount']==78
assert x['current']['fullWindowRefusal']=='MissingCurrentPredecessorAuthority'and x['current']['pruningHistoryRefusal']=='MissingPoint'and x['current']['persistenceRefusal']=='UnadoptedPruning'and not x['currentImportAllowed']and not x['activeStateWriteAllowed']
readiness=x
r=subprocess.run([str(ex),'--help'],capture_output=True,text=True,timeout=60);assert r.returncode==0 and 'compact-seed|compact-status' in r.stdout
results=[];negative=[]
negative.append(run('compact-seed',oc,es[0]['generation'],p=oc,bad=True))
x,_=run('compact-seed',oc,es[0]['generation']);results.append(compare(x,es[0]));status(0);assert tree(old)==orig;old.rename(d/'disconnected-old');assert not old.exists()
# Compact evidence paths provide no native startup lifecycle; existing
# authority command must not adopt them or create files.
negative.append(run('state-readiness',bad=True))
last=b['pairs'][-1];wire=wires/f"reply{last['row']}.wire";negative.append(run('compact-receive',wire,'00'*32,bad=True));x,_=run('compact-receive',wire,last['response_sha256']);results.append(compare(x,es[1]));status(1)
negative.append(run('compact-expand',b['pools'][1]['pin'],b['next_expansion_route']-1,bad=True))
# Genuine *production* native compact-expand process. Poll after fsynced
# manifest exists before pointer activation, then kill. No test-only hook.
backup=d/'g18-backup';shutil.copytree(dst,backup);old_pointer=pointer().read_bytes();crash=None
for trial in range(1,5):
 if trial!=1:dst=d/f'compact-retry{trial}';shutil.copytree(backup,dst);prefix=dst/'window'
 child=subprocess.Popen(cmdargs(prefix,'compact-expand',b['pools'][1]['pin'],b['next_expansion_route']),stdout=subprocess.PIPE,stderr=subprocess.PIPE)
 deadline=time.monotonic()+420;seen=False;f=dst/('window-compact-manifest-'+es[2]['compact_digest'])
 try:
  while child.poll() is None and time.monotonic()<deadline:
   if f.is_file()and sha(f.read_bytes())==es[2]['compact_digest']and pointer().read_bytes()==old_pointer:
    child.kill();seen=True;break
   time.sleep(.001)
  out,err=child.communicate(timeout=30)
 finally:
  if child.poll() is None:child.kill();child.wait(timeout=30)
 if seen and child.returncode==-signal.SIGKILL and pointer().read_bytes()==old_pointer and f.is_file()and sha(f.read_bytes())==es[2]['compact_digest']:
  crash=dict(signal='SIGKILL',trial=trial,old_active=es[1]['compact_digest'],staged_new=es[2]['compact_digest'],staged_manifest_bytes=f.stat().st_size,production_cli_no_hook=True);break
 print('Missed exact publish boundary; retry fresh compact g18 copy',trial,child.returncode,err.decode(errors='replace'),flush=True)
assert crash is not None;print('PASS true latest production native compact expansion stage SIGKILL before active pointer',crash,flush=True)
status(1);x,before=run('compact-history',es[2]['compact_digest']);compare(x,es[2]);assert tree()==before and pointer().read_bytes()==old_pointer
x,before=run('compact-expand',b['pools'][1]['pin'],b['next_expansion_route']);results.append(compare(x,es[2]));status(2);assert all(tree()[k]==v for k,v in before.items()if k!='window-compact-active')
for i,r in enumerate(c['generations'],3):
 f=bodies/r['body_file']
 if i==3:
  wrong=d/'wrong-body';raw=bytearray(f.read_bytes());raw[-1]^=1;wrong.write_bytes(raw);negative.append(run('compact-body',r['id'],wrong,sha(raw),bad=True))
 x,before=run('compact-body',r['id'],f,r['body_sha256']);results.append(compare(x,es[i]));status(i);assert all(tree()[k]==v for k,v in before.items()if k!='window-compact-active')
 if i==3:negative.append(run('compact-body',r['id'],f,r['body_sha256'],bad=True))
for i in (0,1,2,3,len(es)-1):
 x,before=run('compact-history',es[i]['compact_digest']);compare(x,es[i]);assert tree()==before
obj=next(dst.glob('window-compact-object-*'));raw=obj.read_bytes();wrong=bytearray(raw);wrong[-1]^=1;obj.write_bytes(wrong);negative.append(run('compact-status',bad=True));obj.write_bytes(raw)
status(len(es)-1);negative.append(run('state-readiness',bad=True));assert not any(p.name.endswith('-lifecycle')or p.name.endswith('-genesis')for p in dst.iterdir())
assert tree(d/'disconnected-old')==orig and tree(ready)==cap
assert {p.name:sha(p.read_bytes())for p in z.old_prefix.parent.glob('node-*')if p.is_file()}==orig
assert {p.name:sha(p.read_bytes())for p in z.capacity_prefix.parent.glob('node-*')if p.is_file()}==cap
r=dict(scope='Actual latest unified production native compact evidence-only CLI, real production SIGKILL/recovery; old current readiness remains fail-closed; no current/live state.',binary_sha256=sha(ex.read_bytes()),source_oracle_sha256=sha((S/'oracle.json').read_bytes()),old_original_files_unchanged=len(orig),capacity_original_files_unchanged=len(cap),native_old_current_readiness=readiness,crash=crash,negative=negative,results=results,final=results[-1],files=tree(),total_compact_history_bytes=sum(p.stat().st_size for p in dst.iterdir()if p.is_file()))
(d/'verification.json').write_text(json.dumps(r,indent=2,sort_keys=True)+'\n');print('PASS latest unified production compact g17..33 exact, current readiness remains fail-closed, all original stores untouched.',flush=True)
