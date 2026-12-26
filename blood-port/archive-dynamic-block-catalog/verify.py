#!/usr/bin/env python3
"""Actual cold metadata index/cache lifecycle, native crashes and statuses."""
from pathlib import Path
import argparse,json,hashlib,os,subprocess,selectors,signal,time,sys
from oracle import build,sha,hx
from make_query import tape
H=Path(__file__).resolve().parent;P=H.parent
def rawtree(prefix):
 return {x.name[len(prefix.name)+1:]:x.read_bytes()for x in prefix.parent.glob(prefix.name+'-*')if x.is_file()and not x.is_symlink()}
def tree(prefix):
 return {x.name[len(prefix.name)+1:]:(('link',str(x.readlink()))if x.is_symlink()else('file',sha(x.read_bytes())))for x in prefix.parent.glob(prefix.name+'-*')}
def cache(dir):
 return {p.name.removeprefix('catalog-'):(('link',str(p.readlink()))if p.is_symlink()else('file',p.read_bytes()))for p in dir.glob('catalog-*')}
def main():
 a=argparse.ArgumentParser()
 for n in ('catalog','local','supplement','actual-candidate','actual-joint','actual-restart','run-root','receipt'):a.add_argument('--'+n,type=Path,required=True)
 a.add_argument('--outer-namespace',required=True);o=a.parse_args()
 assert os.getpid()==1 and os.readlink('/proc/self/ns/net')!=o.outer_namespace and len(Path('/proc/net/route').read_text().splitlines())<=1
 assert {l.split(':',1)[0].strip()for l in Path('/proc/net/dev').read_text().splitlines()if ':' in l}=={'lo'}
 try:os.sched_setaffinity(0,set(sorted(os.sched_getaffinity(0))[:2]))
 except(OSError,AttributeError):pass
 start=time.monotonic();D,ROWS,OBJECTS,TREES,ORDER,IDS,REC=build();assert D==json.loads((H/'oracle.json').read_text())
 reports=D['reports'];J=json.loads((P/'archive-dynamic-joint-replay/oracle.json').read_text());G=J['generations'];C=json.loads((P/'archive-dynamic-candidate-journal/oracle.json').read_text());c=C['generations'][-1]
 R=json.loads((P/'archive-dynamic-restart-resume/ORACLE.json').read_text());r=R['generation']
 JB=rawtree(o.actual_joint);CB=rawtree(o.actual_candidate);RB=rawtree(o.actual_restart)
 assert len(JB)==156 and {k:sha(v)for k,v in JB.items()}==dict(J['immutable_objects'],**{'active.manifest':G[-1]['jointGeneration']})
 assert len(CB)==157 and {k:sha(v)for k,v in CB.items()}==C['final_file_hashes']
 assert len(RB)==38 and {k:sha(v)for k,v in RB.items()if k!='resume-anchor'}==R['prefix_file_hashes']and sha(RB['resume-anchor'])==R['anchor_hashes']['594']
 src=[sha(o.local.read_bytes()),sha(o.supplement.read_bytes())];original=[tree(o.actual_joint),tree(o.actual_candidate),tree(o.actual_restart)]
 o.run_root.mkdir();cases=[];data=o.run_root/'block-catalog-lab-primary';data.mkdir()
 def check_sources():
  assert original==[tree(o.actual_joint),tree(o.actual_candidate),tree(o.actual_restart)]and src==[sha(o.local.read_bytes()),sha(o.supplement.read_bytes())]and len(Path('/proc/net/route').read_text().splitlines())<=1
 def jcopy(label,rev,partial=False):
  p=o.run_root/label;p.mkdir();names=set()
  for z in G[:rev+1]:
   names.update(z['stateObjects']);names.add('manifest-'+z['digest']);names.add('joint-manifest-'+z['jointGeneration']);names.update('chain-page-'+x['digest']for x in z['mapPages'])
  if partial:
   z=G[rev+1];names.update(z['stateObjects']);names.add('manifest-'+z['digest']);names.add(z['changedMapObjects'][0])
  for k in names:(p/('joint-'+k)).write_bytes(JB[k])
  (p/'joint-active.manifest').write_bytes(JB['joint-manifest-'+G[rev]['jointGeneration']]);return p/'joint'
 def ccopy(label,raw):
  p=o.run_root/label;p.mkdir()
  for k,v in raw.items():(p/('record-'+k)).write_bytes(v)
  return p/'record'
 joints=[jcopy('actual-low-unpublished-copy',0,True),jcopy('actual-high-copy',1),jcopy('actual-inverse-copy',2)];cp=ccopy('actual-candidate-copy',CB);rp=ccopy('actual-restart-copy',RB)
 joint_original=[tree(p)for p in joints];candidate_original=tree(cp);restart_original=tree(rp)
 def eqcache(dir,want):
  assert cache(dir)=={k:('file',v)for k,v in want.items()},(dir,list(set(cache(dir))-set(want)),list(set(want)-set(cache(dir))))
 def context(rev,active,mode):
  a=reports[rev];return dict(catalogPin=a['catalogPin'],jointGeneration=a['jointGeneration'],activeJointGeneration=G[active]['jointGeneration'],row=a['row'],revision=rev,activeMode=mode,archivalOnly=True,currentAdmission=False,currentStateWrite=False)
 def rep(rev,active,mode):return dict(reports[rev],activeJointGeneration=G[active]['jointGeneration'],activeMode=mode,archivalOnly=True,currentAdmission=False,currentStateWrite=False)
 def expect(rev,active,mode,q):
  a=ROWS[rev];path=G[rev]['selectedIDs'];t=q[0]
  if t=='status':return dict(kind='status',report=rep(rev,active,mode))
  z=context(rev,active,mode)
  if t=='id':z.update(kind='lookup',requestedId=q[1],metadata=next((x for x in a if x['id']==q[1]),None))
  elif t=='height':z.update(kind=t,requestedHeight=q[1],metadata=next((x for x in a if x['id']==path[q[1]]),None)if q[1]<len(path)else None)
  else:
   off,n=q[1:];end=min(321,off+n);z.update(kind='page',offset=off,total=321,returned=end-off,nextOffset=end if end<321 else None,metadata=a[off:end])
  return z
 def run(label,action,rev=2,active=2,mode=True,qs=None,dir=data,jp=None,cpfx=cp,error=None,want=None,barrier=None,active_pin=None,cat_pin=None,joint_pin=None,checkpoint=None,state_pin=None,alter=None,override=None):
  b=o.run_root/('case-'+label);b.mkdir();g=reports[rev];qs=qs or[['status']];jp=jp or joints[active]
  q=tape(c['digest'],active_pin or G[active]['jointGeneration'],joint_pin or g['jointGeneration'],state_pin or g['stateGeneration'],checkpoint or g['checkpointPin'],cat_pin or g['catalogPin'],rev,mode,qs)
  if override:q=override(q)
  f=b/'query.bin';f.write_bytes(q);l=o.local;sup=o.supplement
  if alter:
   v=l if alter=='local'else sup;z=v.read_bytes();f2=b/'bad';f2.write_bytes(z[:-1]+bytes([z[-1]^1]))
   if alter=='local':l=f2
   else:sup=f2
  cmd=[str(o.catalog),action,str(cpfx),str(jp),str(dir),str(l),str(sup),str(f),'--archive-metadata-cache-only']
  before=cache(dir);before_j=tree(jp);before_c=tree(cpfx);env={'PATH':'/usr/bin:/bin','HOME':str(b),'TMPDIR':str(b),'LANG':'C'};t=time.monotonic()
  if barrier:
   ch=subprocess.Popen(cmd,cwd=b,env=env,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,start_new_session=True);out=b''
   try:
    with selectors.DefaultSelector()as s:
     s.register(ch.stdout,selectors.EVENT_READ);end=time.monotonic()+240
     while b'\n'not in out:
      assert time.monotonic()<end and ch.poll()is None
      if s.select(.25):out+=os.read(ch.stdout.fileno(),65536);assert len(out)<100000
    assert out.startswith(barrier)and json.loads(out[len(barrier):])==rep(rev,active,mode)and ch.poll()is None,(out[:2000],barrier)
    eqcache(dir,want);ch.kill();tail,stderr=ch.communicate(timeout=30);out+=tail;rc=ch.returncode;assert rc==-signal.SIGKILL and not stderr
   finally:
    if ch.poll()is None:ch.kill();ch.communicate(timeout=30)
  else:
   z=subprocess.run(cmd,cwd=b,env=env,stdin=subprocess.DEVNULL,capture_output=True,timeout=300);out,stderr,rc=z.stdout,z.stderr,z.returncode
   if error:
    assert (rc,stderr)==error and not out,(label,rc,stderr,out[:1000]);assert cache(dir)==before
   else:
    assert rc==0 and not stderr,(label,rc,stderr,out[:1000]);actual=[json.loads(x)for x in out.splitlines()];ex=[expect(rev,active,mode,x)for x in qs]if action=='query'else[rep(rev,active,mode)]
    assert actual==ex,(label,[(k,actual[0].get(k),ex[0].get(k))for k in ex[0]if actual[0].get(k)!=ex[0].get(k)][:3])
  if want is not None:eqcache(dir,want)
  if action in ('query','plan'):assert before==cache(dir)
  assert before_j==tree(jp)and before_c==tree(cpfx)and joint_original==[tree(p)for p in joints]and candidate_original==tree(cp)and restart_original==tree(rp)
  check_sources();(b/'stdout').write_bytes(out);(b/'stderr').write_bytes(stderr)
  cases.append(dict(case=label,action=action,return_code=rc,actual_sigkill=bool(barrier),diagnostic=stderr.decode().strip(),stdout_sha256=sha(out),query_count=len(qs),cache_files=len(cache(dir)),cache_unchanged=before==cache(dir),actual_source_stores_unchanged=True,elapsed_seconds=round(time.monotonic()-t,3)))
  print('PASS',label,'cache',len(cache(dir)),'files',flush=True)
  return [json.loads(line)for line in out.splitlines()]if not barrier and not error else []
 def candidate_case(label,prefix,pin,id,expected,error=None):
  b=o.run_root/('case-'+label);b.mkdir();before=tree(prefix);t=time.monotonic()
  z=subprocess.run([str(o.catalog),'candidate',str(prefix),str(o.local),pin,id,'--archive-candidate-only'],cwd=b,env={'PATH':'/usr/bin:/bin','HOME':str(b),'TMPDIR':str(b),'LANG':'C'},stdin=subprocess.DEVNULL,capture_output=True,timeout=180)
  if error:assert (z.returncode,z.stderr)==error and not z.stdout
  else:assert z.returncode==0 and not z.stderr and json.loads(z.stdout)==dict(kind='recorded-only',requestedId=id,metadata=expected,currentAdmission=False),(z.returncode,z.stderr,z.stdout[:1000],expected)
  assert before==tree(prefix);check_sources();(b/'stdout').write_bytes(z.stdout);(b/'stderr').write_bytes(z.stderr)
  cases.append(dict(case=label,action='candidate',return_code=z.returncode,actual_sigkill=False,diagnostic=z.stderr.decode().strip(),stdout_sha256=sha(z.stdout),query_count=1,cache_files=len(cache(data)),cache_unchanged=True,actual_source_stores_unchanged=True,elapsed_seconds=round(time.monotonic()-t,3)))
  print('PASS',label,flush=True)
 def recorded(id,pin,body):
  x=next(z for z in ROWS[0]if z['id']==id)
  return dict(id=id,headerDigest=x['headerDigest'],recordedBlockDigest=REC[id]if body else None,recordedBody=body,graphBound=True,source=C['source'],candidateGeneration=pin,candidateOnly=True,archiveContextVerified=False,selectedHeightKnown=False,currentAdmission=False)
 sample=D['example_ids'];first=sample['first_body'];unreceived=sample['first_unreceived_at37'];high=sample['high320'];side=sample['local319']
 candidate_case('actual-restart-recorded-body-only',rp,r['digest'],first,recorded(first,r['digest'],True))
 candidate_case('actual-restart-header-only',rp,r['digest'],unreceived,recorded(unreceived,r['digest'],False))
 candidate_case('actual-restart-companion-not-received',rp,r['digest'],side,None)
 candidate_case('completed-candidate-still-not-admitted',cp,c['digest'],high,recorded(high,c['digest'],True))
 candidate_case('candidate-stale-pin-refused',rp,c['digest'],first,None,error=(2,b'Candidate\n'))
 run('archive-low-plan','plan',rev=0,active=0,want={})
 run('archive-low-populate','populate',rev=0,active=0,want=TREES[0])
 def batch(rev):
  sample_id=next(x['id']for x in ROWS[rev]if x['relativeStatus']=='anchor-past-nonselected-archive')
  return [['status'],['page',0,128],['page',128,128],['page',256,128],['page',321,1],['id',first],['id',unreceived],['id',high],['id',side],['id',sample_id],['id','00'*32],['height',0],['height',G[rev]['highest']],['height',G[rev]['highest']+1]]
 z=run('archive-low-all-metadata','query',rev=0,active=0,qs=batch(0),want=TREES[0]);assert [x for q in z if q['kind']=='page'for x in q['metadata']]==ROWS[0]
 # Actual process death before manifest: existing joint past remains visible
 # and old catalog unaffected. A staged page alone cannot issue high metadata.
 first_missing=next('metadata-page-'+x['digest']for x in reports[1]['pages']if 'metadata-page-'+x['digest']not in TREES[0]);partial=dict(TREES[0]);partial[first_missing]=OBJECTS[first_missing]
 run('kill-after-first-new-map-page','stage-one',rev=1,active=1,want=partial,barrier=b'METADATA FIRST PAGE BARRIER ')
 run('unpublished-high-cache-refused','query',rev=1,active=1,error=(2,b'Cache\n'))
 run('prior-low-cache-historical-still-valid','query',rev=0,active=1,mode=False,qs=[['status'],['id',high],['id',side]],want=partial)
 run('archive-high-populate-resume','populate',rev=1,active=1,want=TREES[1])
 z=run('archive-high-all-metadata','query',rev=1,active=1,qs=batch(1),want=TREES[1]);assert [x for q in z if q['kind']=='page'for x in q['metadata']]==ROWS[1]
 run('archive-high-idempotent-populate','populate',rev=1,active=1,want=TREES[1])
 # Inverse reuses all physical low metadata pages; only a new immutable
 # manifest. Actual process kill after stable manifest, no second pointer.
 run('kill-after-inverse-manifest','stage-manifest-stop',rev=2,active=2,want=TREES[2],barrier=b'METADATA COMPLETE MANIFEST BARRIER ')
 z=run('archive-inverse-all-metadata','query',qs=batch(2),want=TREES[2]);assert [x for q in z if q['kind']=='page'for x in q['metadata']]==ROWS[2]
 run('high-remains-historical','query',rev=1,mode=False,qs=[['status'],['id',high],['id',side],['height',108]],want=TREES[2])
 run('inverse-idempotent-populate','populate',want=TREES[2])
 run('historical-active-refusal','query',rev=1,error=(2,b'JointProof\n'))
 run('stale-active-digest','query',active_pin=G[1]['jointGeneration'],error=(2,b'JointProof\n'))
 run('wrong-catalog-digest','query',cat_pin='11'*32,error=(2,b'JointProof\n'))
 run('wrong-joint-digest','query',joint_pin='22'*32,error=(2,b'JointProof\n'))
 run('wrong-state-digest','query',state_pin='33'*32,error=(2,b'JointProof\n'))
 run('wrong-checkpoint-digest','query',checkpoint='44'*32,error=(2,b'JointProof\n'))
 run('incomplete-recorded-candidate-cannot-persist','populate',cpfx=rp,error=(2,b'Proof\n'))
 run('wrong-original-companion','query',alter='supplement',error=(2,b'Proof\n'))
 run('later-invalid-page-no-partial','query',qs=[['status'],['page',9999,1]],error=(2,b'Page\n'))
 run('bad-query-tape','query',override=lambda q:q+b'\x00',error=(2,b'Query\n'))
 def copy(label,upto=2):
  p=o.run_root/('block-catalog-lab-'+label);p.mkdir()
  for k,v in TREES[upto].items():assert cache(data)[k]==('file',v);(p/('catalog-'+k)).write_bytes(v)
  return p
 bad=copy('corrupt-active-page');k='metadata-page-'+reports[2]['pages'][0]['digest'];f=bad/('catalog-'+k);raw=f.read_bytes();f.write_bytes(raw[:-1]+bytes([raw[-1]^1]));run('corrupt-active-metadata-page','query',dir=bad,error=(2,b'Cache\n'))
 bad=copy('missing-active-manifest');(bad/('catalog-metadata-manifest-'+G[2]['jointGeneration'])).unlink();run('missing-active-catalog-manifest','query',dir=bad,error=(2,b'Cache\n'))
 bad=copy('symlink-page');f=bad/('catalog-'+k);v=f.read_bytes();f.unlink();(bad/'same-bytes').write_bytes(v);f.symlink_to('same-bytes');run('same-byte-symlink-cache-page','query',dir=bad,error=(2,b'Cache\n'))
 bad=copy('missing-high-page');k='metadata-page-'+reports[1]['pages'][0]['digest'];assert k not in TREES[0];(bad/('catalog-'+k)).unlink()
 run('missing-historical-high-refused','query',rev=1,mode=False,dir=bad,error=(2,b'Cache\n'));run('unrelated-historical-cache-missing-inverse-valid','query',qs=[['status'],['id',high]],dir=bad)
 bad=copy('preexisting-conflict',0);f=bad/('catalog-'+first_missing);x=OBJECTS[first_missing];f.write_bytes(x[:-1]+bytes([x[-1]^1]));run('conflicting-unpublished-page-no-new-writes','populate',rev=1,active=1,dir=bad,error=(2,b'Cache\n'))
 eqcache(data,TREES[2]);check_sources()
 result=dict(scope=D['scope'],native_binary_sha256=sha(o.catalog.read_bytes()),native_cases=len(cases),actual_sigkills=sum(x['actual_sigkill']for x in cases),positive_cases=sum(x['return_code']==0 for x in cases),negative_cases=sum(x['return_code']!=0 and not x['actual_sigkill']for x in cases),elapsed_seconds=round(time.monotonic()-start,3),actual_original_source_file_counts=[len(JB),len(CB),len(RB)],actual_source_stores_unchanged=True,catalog_manifest_count=3,page_objects=32,final_cache_files=len(TREES[2]),cache_file_hashes=D['cache_file_hashes'],generation_reports=reports,full_exact_metadata321_each=True,exact_inverse_reuses_low_pages=True,separate_candidate_only_status_verified=True,no_second_active_pointer=True,no_external_route=True,current_admission=False,current_state_write=False,cases=cases)
 o.receipt.write_text(json.dumps(result,indent=2,sort_keys=True)+'\n');print('PASS',len(cases),'native metadata catalog cases',result['elapsed_seconds'],'seconds',flush=True)
if __name__=='__main__':main()
