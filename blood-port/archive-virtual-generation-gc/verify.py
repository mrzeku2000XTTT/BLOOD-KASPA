#!/usr/bin/env python3
"""Actual prior native emitted combined file copies; bounded native GC
with real stable unlink SIGKILL, and real previous writer re-publication.
Original candidate and combined store never modified."""
from pathlib import Path
import argparse,json,os,subprocess,selectors,signal,time,hashlib,shutil
from oracle import build,sha,marker,rel,AUTH,ZERO,DIRS
H=Path(__file__).resolve().parent;P=H.parent
def raw_tree(root):
 return {str(x.relative_to(root)):x.read_bytes()for x in root.rglob('*')if x.is_file()and not x.is_symlink()}
def tree(root):
 return {str(x.relative_to(root)):(('link',str(x.readlink()))if x.is_symlink()else('file',sha(x.read_bytes()),x.stat().st_nlink))for x in root.rglob('*')if x.is_file()or x.is_symlink()}
def prefix_tree(prefix):
 return {x.name.removeprefix(prefix.name+'-'):sha(x.read_bytes())for x in prefix.parent.glob(prefix.name+'-*')if x.is_file()and not x.is_symlink()}
def main():
 p=argparse.ArgumentParser()
 for n in ('binary','virtual-writer','actual-virtual','actual-candidate','local','supplement','run-root','receipt'):p.add_argument('--'+n,type=Path,required=True)
 p.add_argument('--outer-namespace',required=True);o=p.parse_args()
 assert os.getpid()==1 and os.readlink('/proc/self/ns/net')!=o.outer_namespace and len(Path('/proc/net/route').read_text().splitlines())<=1
 assert {x.split(':')[0].strip()for x in Path('/proc/net/dev').read_text().splitlines()if ':'in x}=={'lo'}
 try:os.sched_setaffinity(0,set(sorted(os.sched_getaffinity(0))[:2]))
 except(OSError,AttributeError):pass
 start=time.monotonic();D,V,T=build();assert D==json.loads((H/'oracle.json').read_text());specs=D['specs'];plans=D['plans'];r=V['reports'];pins=[x['virtualGeneration']for x in r];full=raw_tree(o.actual_virtual)
 assert full==T[-1] and len(full)==204 and {k:sha(v)for k,v in full.items()}==V['final_file_hashes']
 orig=tree(o.actual_virtual);C=json.loads((P/'archive-dynamic-candidate-journal/oracle.json').read_text());c=prefix_tree(o.actual_candidate);assert c==C['final_file_hashes']and len(c)==157;cpin=C['generations'][-1]['digest'];local=o.local.read_bytes();comp=o.supplement.read_bytes()
 B=json.loads((P/'archive-dynamic-body-index/oracle.json').read_text());assert sha(local)==B['source_local_sha256']and sha(comp)==B['source_complement_sha256']
 def check_original():
  assert tree(o.actual_virtual)==orig and prefix_tree(o.actual_candidate)==c and o.local.read_bytes()==local and o.supplement.read_bytes()==comp
  assert len(Path('/proc/net/route').read_text().splitlines())<=1
 o.run_root.mkdir();cases=[]
 def authorization(rev):
  z=plans[rev];m,p=marker(z['proof'],z['candidate'],z['active'],z['staged'],z['ledgerPin']);assert sha(m)==z['authorizationSha256']and p==z['planPin'];return m
 def committed(rev):
  if rev==0:return {}
  # Real previously emitted physical files only: high/low immutable prior
  # manifests from actual final native tree and actual immutable old marker.
  a={k:full[k]for k in T[rev-1]if k!='joint-active.manifest'}
  a['joint-active.manifest']=full['joint-virtual-manifest-'+pins[rev-1]]
  assert a==T[rev-1];return a
 def staged(rev,kind='full'):
  old=committed(rev)
  if kind=='full':old.update({k:full[k]for k in T[rev]if k!='joint-active.manifest'})
  elif kind=='one':k=V['first_shards'][rev];old[k]=full[k]
  elif kind!='none':raise AssertionError(kind)
  old[AUTH]=authorization(rev);return old
 def mk(label,rev,kind='full',override=None,prefix='virtual-commit-lab-gc-'):
  dir=o.run_root/(prefix+label);dir.mkdir()
  for n in DIRS[1:]:(dir/n).mkdir()
  files=staged(rev,kind)if override is None else override
  for k,v in files.items():(dir/k).write_bytes(v)
  return dir
 def report(rev,files):
  z=plans[rev];eligible=[x for x in specs if rel(x)in files and rel(x)in z['eligibleNames']]
  d={k:z[k]for k in ('proof','candidate','active','staged','stagedRevision','ledgerPin','planPin','protectedFiles','sharedWithStaged')}
  return dict(d,eligibleFiles=len(eligible),eligibleManifestFiles=sum(x['kind']!=2 for x in eligible),eligiblePayloadFiles=sum(x['kind']==2 for x in eligible),eligibleBytes=sum(x['length']for x in eligible),eligibleNames=[rel(x)for x in eligible],completeStageVerified=len(eligible)==z['eligibleFiles'],archivalOnly=True,currentAdmission=False,currentStateWrite=False)
 def expected_remove(rev,files,limit):
  before=report(rev,files);after=dict(files);rm=before['eligibleNames'][:limit];size=sum(len(files[k])for k in rm)
  for k in rm:del after[k]
  return after,dict(before=before,after=report(rev,after),removed=len(rm),removedBytes=size,activeUnchanged=True)
 def eq(dir,want):
  got=raw_tree(dir);assert got==want and all(not x.is_symlink() for x in dir.rglob('*')),(dir,len(got),len(want),[k for k in got if k not in want][:3])
 def run(label,mode,rev,dir,limit=0,active=None,target=None,error=None,barrier=None):
  b=o.run_root/('case-'+label);b.mkdir();z=plans[rev];active=active if active is not None else z['active'];target=target if target is not None else z['staged']
  cmd=[str(o.binary),mode,str(dir),str(o.actual_candidate),str(o.local),str(o.supplement),cpin,active,target,str(limit),'--archive-virtual-gc-copy-only']
  oldtree=tree(dir);old=raw_tree(dir);env={'PATH':'/usr/bin:/bin','HOME':str(b),'TMPDIR':str(b),'LANG':'C'};t=time.monotonic();rc=0;n=0;size=0
  if not error:
   if mode.startswith('plan'):want=old;expected=report(rev,old)
   else:want,expected=expected_remove(rev,old,limit);n=expected['removed'];size=expected['removedBytes']
  if barrier:
   child=subprocess.Popen(cmd,cwd=b,env=env,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,start_new_session=True);out=b''
   try:
    with selectors.DefaultSelector()as s:
     s.register(child.stdout,selectors.EVENT_READ);end=time.monotonic()+600
     while b'\n'not in out:
      assert time.monotonic()<end and child.poll()is None,(label,child.returncode)
      if s.select(.25):out+=os.read(child.stdout.fileno(),65536);assert len(out)<100000
    assert out.startswith(barrier)and json.loads(out[len(barrier):])==expected and child.poll()is None,(label,out[:2000])
    eq(dir,want);os.kill(child.pid,signal.SIGKILL);child.wait(10);assert child.returncode==-signal.SIGKILL;rc=child.returncode
   finally:
    if child.poll()is None:child.kill();child.wait()
    err=child.stderr.read();child.stdin.close()
   assert err==b'',err
  else:
   z=subprocess.run(cmd,cwd=b,env=env,input=b'',capture_output=True,timeout=600);rc=z.returncode
   if error:
    assert z.returncode==2 and z.stdout==b'' and z.stderr.strip()==error.encode(),(label,z.returncode,z.stdout[:2000],z.stderr);assert tree(dir)==oldtree
   else:
    assert z.returncode==0 and z.stderr==b'' and json.loads(z.stdout)==expected,(label,z.returncode,z.stdout[:3000],z.stderr)
    eq(dir,want)
  check_original();now=tree(dir);assert old.get('joint-active.manifest')==raw_tree(dir).get('joint-active.manifest')
  cases.append(dict(case=label,mode=mode,revision=rev,expected_failure=error,actual_sigkill=bool(barrier),returncode=rc,removed=n,removed_bytes=size,files=len(now),files_unchanged=oldtree==now,active_pointer_unchanged=True,original_sources_unchanged=True,seconds=round(time.monotonic()-t,3)))
  print('PASS',label,rc,len(now),n,cases[-1]['seconds'],flush=True)
 def writer(label,dir,rev,mode='commit'):
  b=o.run_root/('case-'+label);b.mkdir();previous=ZERO if rev==0 else pins[rev-1];target=pins[rev]
  env={'PATH':'/usr/bin:/bin','HOME':str(b),'TMPDIR':str(b),'LANG':'C'};t=time.monotonic()
  cmd=[str(o.virtual_writer),mode,str(dir),str(o.actual_candidate),str(o.local),str(o.supplement),cpin,previous if mode=='commit'else target,str(rev),target,'--archive-virtual-atomic-only']
  z=subprocess.run(cmd,cwd=b,env=env,input=b'',capture_output=True,timeout=900)
  want=dict(active=target,history=r[:rev+1],exactInverse=rev==2,archivalOnly=True,currentAdmission=False,currentStateWrite=False)
  assert z.returncode==0 and z.stderr==b''and json.loads(z.stdout)==want,(label,z.returncode,z.stdout[:2000],z.stderr)
  eq(dir,dict(T[rev],**{AUTH:(dir/AUTH).read_bytes()}));check_original()
  cases.append(dict(case=label,mode='previous-native-writer-'+mode,revision=rev,expected_failure=None,actual_sigkill=False,returncode=0,removed=0,removed_bytes=0,files=len(raw_tree(dir)),files_unchanged=mode=='status',active_pointer_unchanged=mode=='status',original_sources_unchanged=True,seconds=round(time.monotonic()-t,3)));print('PASS',label,0,len(raw_tree(dir)),0,cases[-1]['seconds'],flush=True)
 # Initial partial actual native orphan and complete original initial stage.
 ini=mk('initial-orphan',0,'one')
 run('initial-one-object-kill-after-stable-unlink','reclaim-stop',0,ini,1,barrier=b'VIRTUAL GC AFTER STABLE UNLINK BARRIER ')
 run('initial-empty-idempotent','reclaim',0,ini,96)
 fullini=mk('initial-full',0)
 run('complete-initial-stage-reclaimed-no-pointer','reclaim',0,fullini,96)
 # Primary high staged after low: prove old before and after actual unlink
 # crashes, including manifest-first and first payload boundaries.
 hi=mk('high-primary',1)
 run('high-kill-before-any-unlink','plan-stop',1,hi,barrier=b'VIRTUAL GC BEFORE UNLINK BARRIER ')
 run('high-kill-after-virtual-manifest-unlink','reclaim-stop',1,hi,1,barrier=b'VIRTUAL GC AFTER STABLE UNLINK BARRIER ')
 run('high-kill-after-remaining-manifests-and-first-payload','reclaim-stop',1,hi,6,barrier=b'VIRTUAL GC AFTER STABLE UNLINK BARRIER ')
 run('high-resume-reclaims-exact-unshared-rest','reclaim',1,hi,96)
 run('high-idempotent-zero-reclaim','reclaim',1,hi,96)
 writer('fresh-old-low-reopens-after-gc',hi,0,'status')
 # Re-stage and commit using the actual previous Blood writer, not Python.
 writer('actual-native-writer-restages-high-after-gc',hi,1)
 run('prior-gc-plan-stale-after-high-commit','reclaim',1,hi,96,error='GcReclaim')
 # Inverse shares historical selected/body/meta content. GC keeps the
 # complete low + high committed union while removing only new stage refs.
 inv=mk('inverse-primary',2)
 run('inverse-kill-after-all-six-staged-manifest-unlinks','reclaim-stop',2,inv,6,barrier=b'VIRTUAL GC AFTER STABLE UNLINK BARRIER ')
 run('inverse-resume-reclaims-unshared-stage','reclaim',2,inv,96)
 writer('fresh-high-reopens-both-committed-history-after-gc',inv,1,'status')
 writer('actual-native-writer-restages-inverse-after-gc',inv,2)
 run('terminal-inverse-no-next-stage-refuses-prune','plan',2,inv,active=pins[2],target=pins[1],error='GcPlan')
 partial=mk('high-partial',1,'one');run('high-partial-single-shard-reclaim','reclaim',1,partial,96)
 # All negative controls are independent private copies. Original old
 # pointer and all protected objects verified unchanged.
 bad=mk('wrong-authorization',1);x=bad/AUTH;z=x.read_bytes();x.write_bytes(z[:-1]+bytes([z[-1]^1]))
 run('wrong-authorization-refused','plan',1,bad,error='GcPlan')
 bad=mk('stale-active',1);run('stale-active-refused','reclaim',1,bad,96,active=ZERO,error='GcReclaim')
 bad=mk('wrong-target',1);run('wrong-staged-pin-refused','reclaim',1,bad,96,target=pins[2],error='GcReclaim')
 bad=mk('publicish-name',1,prefix='virtual-commit-lab-');run('non-gc-lab-directory-refused','plan',1,bad,error='GcPlan')
 bad=mk('forged-active',1);x=bad/'joint-active.manifest';a=bytearray(x.read_bytes());a[24+6*32]^=1;a[-32:]=hashlib.sha256(a[:-32]).digest();x.write_bytes(a)
 run('self-hashed-corrupt-active-refused','reclaim',1,bad,96,error='GcReclaim')
 bad=mk('missing-committed-body',1);x=bad/('body-index-lab-index/body-ref-object-'+r[0]['bodyRefObject']);x.unlink()
 run('missing-committed-body-reference-refused','reclaim',1,bad,96,error='GcReclaim')
 bad=mk('unknown-orphan',1);(bad/'unowned-orphan').write_bytes(b'not a derived artifact')
 run('unknown-orphan-refused-without-unlink','reclaim',1,bad,96,error='GcReclaim')
 bad=mk('future-beyond-next',1);far=next(x for x in plans[2]['eligibleNames']if x.startswith('joint-shard-'));(bad/far).write_bytes(full[far])
 run('future-beyond-adjacent-stage-refused','reclaim',1,bad,96,error='GcReclaim')
 stagefile=plans[1]['eligibleNames'][-1];assert stagefile in full
 bad=mk('corrupt-staged',1);x=bad/stagefile;z=x.read_bytes();x.write_bytes(z[:-1]+bytes([z[-1]^1]))
 run('corrupt-staged-object-refused-before-unlinks','reclaim',1,bad,96,error='GcReclaim')
 bad=mk('symlink-staged',1);x=bad/stagefile;x.unlink();x.symlink_to(o.actual_virtual/stagefile)
 run('same-byte-symlink-refused','reclaim',1,bad,96,error='GcReclaim')
 bad=mk('hardlink-staged',1);x=bad/stagefile;alias=o.run_root/'unowned-hardlink-target';alias.write_bytes(x.read_bytes());x.unlink();os.link(alias,x);assert x.stat().st_nlink==2
 run('same-byte-hardlink-refused','reclaim',1,bad,96,error='GcReclaim');assert alias.read_bytes()==full[stagefile] and alias.stat().st_nlink==2
 bad=mk('inventory-bound',0,'one')
 for i in range(513):(bad/f'unknown-{i}').write_bytes(b'')
 run('overbound-inventory-refused','reclaim',0,bad,96,error='GcReclaim')
 check_original()
 out=dict(scope='Actual native exact original combined archive staged-generation GC on private copies only; original native writer restaged high/inverse; no current',native_gc_sha256=sha(o.binary.read_bytes()),native_virtual_writer_sha256=sha(o.virtual_writer.read_bytes()),case_count=len(cases),cases=cases,actual_sigkills=sum(x['actual_sigkill']for x in cases),negative_cases=sum(x['expected_failure']is not None for x in cases),reclaimed_files=sum(x['removed']for x in cases),reclaimed_bytes=sum(x['removed_bytes']for x in cases),original_candidate_files=len(c),original_virtual_files=len(full),original_source_bytes_unchanged=True,ledger_pin=D['ledgerPin'],committed_history_protected=True,all_shared_rollback_objects_preserved=True,actual_native_republish_high_inverse_exact=True,currentAdmission=False,currentStateWrite=False,isolated_network_namespace=True,elapsed_seconds=round(time.monotonic()-start,3))
 o.receipt.write_text(json.dumps(out,indent=2,sort_keys=True)+'\n');print('PASS all',len(cases),'native virtual GC + real writer restage cases',flush=True)
if __name__=='__main__':main()
