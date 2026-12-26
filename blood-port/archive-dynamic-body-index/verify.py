#!/usr/bin/env python3
"""Actual prior saved candidate/joint/metadata bytes, native fresh processes.
No network or state writes. Stable index-only SIGKILL and resume."""
from pathlib import Path
import argparse,json,hashlib,os,subprocess,selectors,signal,time,shutil,sys
from oracle import build,sha,hx,le
H=Path(__file__).resolve().parent;P=H.parent
def physical(prefix):
 return {x.name.removeprefix(prefix.name+'-'):x.read_bytes()for x in prefix.parent.glob(prefix.name+'-*') if x.is_file()and not x.is_symlink()}
def files(prefix):
 return {x.name.removeprefix(prefix.name+'-'):(('link',str(x.readlink()))if x.is_symlink()else('file',sha(x.read_bytes())))for x in prefix.parent.glob(prefix.name+'-*')}
def tape(report,active,mode,qs,overrides={}):
 d=dict(report,activeJointGeneration=active);d.update(overrides)
 raw=b'KBDAVQR1'+b''.join(hx(d[k])for k in ('candidateGeneration','activeJointGeneration','jointGeneration','stateGeneration','checkpointPin','catalogPin','indexPin'))+bytes([int(not mode),d['revision']])+le(len(qs),2)
 for q in qs:
  t=q[0]
  if t=='status':raw+=b'\x01'
  elif t in ('id','full'):raw+=bytes([2 if t=='id'else 3])+hx(q[1])
  else:raw+=b'\x04'+le(q[1])+le(q[2],2)
 return raw
def main():
 a=argparse.ArgumentParser()
 for n in ('binary','local','supplement','actual-candidate','actual-joint','actual-restart','actual-metadata','run-root','receipt'):a.add_argument('--'+n,type=Path,required=True)
 a.add_argument('--outer-namespace',required=True);o=a.parse_args()
 assert os.getpid()==1 and os.readlink('/proc/self/ns/net')!=o.outer_namespace and len(Path('/proc/net/route').read_text().splitlines())<=1
 assert {x.split(':')[0].strip()for x in Path('/proc/net/dev').read_text().splitlines()if ':'in x}=={'lo'}
 try:os.sched_setaffinity(0,set(sorted(os.sched_getaffinity(0))[:2]))
 except(OSError,AttributeError):pass
 start=time.monotonic();D,REFS,BODIES,OBJECTS,TREES,MROWS,LOCAL,COMP,WIRE=build();assert D==json.loads((H/'oracle.json').read_text())
 G=json.loads((P/'archive-dynamic-joint-replay/oracle.json').read_text())['generations'];C=json.loads((P/'archive-dynamic-candidate-journal/oracle.json').read_text());M=json.loads((P/'archive-dynamic-block-catalog/oracle.json').read_text());R=json.loads((P/'archive-dynamic-restart-resume/ORACLE.json').read_text());reports=D['reports']
 JB=physical(o.actual_joint);CB=physical(o.actual_candidate);RB=physical(o.actual_restart);MB=physical(o.actual_metadata/'catalog')
 assert len(JB)==156 and {k:sha(v)for k,v in JB.items()}==dict(json.loads((P/'archive-dynamic-joint-replay/oracle.json').read_text())['immutable_objects'],**{'active.manifest':G[-1]['jointGeneration']})
 assert len(CB)==157 and {k:sha(v)for k,v in CB.items()}==C['final_file_hashes']
 assert len(RB)==38 and {k:sha(v)for k,v in RB.items()if k!='resume-anchor'}==R['prefix_file_hashes']and sha(RB['resume-anchor'])==R['anchor_hashes']['594']
 assert len(MB)==35 and {k:sha(v)for k,v in MB.items()}==M['cache_file_hashes']
 assert o.local.read_bytes()==LOCAL and o.supplement.read_bytes()==COMP
 original=[files(z)for z in (o.actual_joint,o.actual_candidate,o.actual_restart,o.actual_metadata/'catalog')]
 def check_original():
  assert original==[files(z)for z in (o.actual_joint,o.actual_candidate,o.actual_restart,o.actual_metadata/'catalog')] and o.local.read_bytes()==LOCAL and o.supplement.read_bytes()==COMP
  assert len(Path('/proc/net/route').read_text().splitlines())<=1
 o.run_root.mkdir();cases=[];results=[];data=o.run_root/'body-index-lab-primary';data.mkdir()
 def copy(prefix,label,raw):
  p=o.run_root/label;p.mkdir()
  for k,v in raw.items():(p/(prefix+'-'+k)).write_bytes(v)
  return p/prefix
 def jcopy(rev):
  names=set()
  for z in G[:rev+1]:
   names.update(z['stateObjects']);names.add('manifest-'+z['digest']);names.add('joint-manifest-'+z['jointGeneration']);names.update('chain-page-'+x['digest']for x in z['mapPages'])
  return copy('joint','actual-joint-'+str(rev),dict({k:JB[k]for k in names},**{'active.manifest':JB['joint-manifest-'+G[rev]['jointGeneration']]}))
 joints=[jcopy(i)for i in range(3)];candidate=copy('record','actual-candidate',CB);restart=copy('record','actual-restart',RB);meta=copy('catalog','block-catalog-lab-source',MB).parent
 ids=D['ids'];ref_byid={x['id']:x for x in REFS}
 def report(rev,active,mode):
  return dict(reports[rev],activeJointGeneration=G[active]['jointGeneration'],activeMode=mode,archivalOnly=True,currentAdmission=False,currentStateWrite=False)
 def availability(rev,id,include=False):
  if id not in ref_byid:return None
  x=ref_byid[id];m=next(y for y in MROWS[rev]if y['id']==id)
  return dict(x,relativeStatus=m['relativeStatus'],selectedHeight=m['selectedHeight'],bodyAvailable=True,archiveContextVerified=True,bodyWire=BODIES[x['row']].hex() if include else None,currentAdmission=False)
 def expected(rev,active,mode,qs):
  ans=[]
  for q in qs:
   t=q[0]
   if t=='status':ans.append(dict(kind='status',report=report(rev,active,mode)))
   elif t in ('id','full'):ans.append(dict(kind='lookup',requestedId=q[1],availability=availability(rev,q[1],t=='full')))
   else:
    beg,n=q[1:];end=min(beg+n,321);ans.append(dict(kind='page',offset=beg,total=321,returned=end-beg,nextOffset=end if end<321 else None,availability=[availability(rev,x['id'])for x in REFS[beg:end]]))
  return ans
 def check_index(dir,want):
  assert physical(dir/'body')==want and files(dir/'body')=={k:('file',sha(v))for k,v in want.items()}
 def run(label,action,rev=2,active=2,mode=True,qs=None,dir=data,jp=None,cp=candidate,mp=meta,error=None,want=None,barrier=None,overrides=None,alter=None,modify=None):
  rev=int(rev);qs=qs or [('status',)];jp=jp or joints[active];b=o.run_root/('case-'+label);b.mkdir()
  raw=tape(reports[rev],G[active]['jointGeneration'],mode,qs,overrides or {})
  if modify:raw=modify(raw)
  f=b/'query.bin';f.write_bytes(raw)
  l=o.local;x=o.supplement
  if alter:
   raw=LOCAL if alter=='local'else COMP;bad=b/'bad-source';bad.write_bytes(raw[:-1]+bytes([raw[-1]^1]))
   if alter=='local':l=bad
   else:x=bad
  cmd=[str(o.binary),action,str(cp),str(jp),str(mp),str(dir),str(l),str(x),str(f),'--archive-body-index-only']
  old=files(dir/'body');protected=[files(z)for z in (cp,jp,mp/'catalog')];env={'PATH':'/usr/bin:/bin','HOME':str(b),'TMPDIR':str(b),'LANG':'C'};t=time.monotonic()
  status=0;lines=[]
  if barrier:
   p=subprocess.Popen(cmd,cwd=b,env=env,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,start_new_session=True);out=b''
   try:
    with selectors.DefaultSelector()as s:
     s.register(p.stdout,selectors.EVENT_READ);deadline=time.monotonic()+240
     while b'\n'not in out:
      assert time.monotonic()<deadline and p.poll()is None,(label,p.returncode,p.stderr.read())
      if s.select(.25):out+=os.read(p.stdout.fileno(),65536);assert len(out)<100000
    assert out.startswith(barrier) and json.loads(out[len(barrier):])==report(rev,active,mode) and p.poll()is None,(out[:1000],barrier)
    check_index(dir,want);os.kill(p.pid,signal.SIGKILL);p.wait(10);assert p.returncode==-signal.SIGKILL;status=p.returncode
   finally:
    if p.poll()is None:p.kill();p.wait()
    err=p.stderr.read();p.stdin.close()
   assert err==b'',err
  else:
   z=subprocess.run(cmd,cwd=b,env=env,input=b'',capture_output=True,timeout=300);status=z.returncode
   if error:
    assert z.returncode==2 and z.stdout==b''and z.stderr.strip()==error.encode(),(label,z.returncode,z.stdout[:1000],z.stderr)
    assert files(dir/'body')==old
   else:
    assert z.returncode==0 and z.stderr==b'',(label,z.returncode,z.stdout[:1000],z.stderr)
    lines=[json.loads(s)for s in z.stdout.splitlines()]
    ans=expected(rev,active,mode,qs)if action=='query'else[report(rev,active,mode)]
    assert lines==ans,(label,len(lines),len(ans),str(lines)[:1000],str(ans)[:1000])
   if want is not None:check_index(dir,want)
  assert protected==[files(z)for z in (cp,jp,mp/'catalog')];check_original()
  new=files(dir/'body');rec=dict(case=label,action=action,revision=rev,expected_failure=error,actual_sigkill=bool(barrier),returncode=status,protected_inputs_unchanged=True,index_files=len(new),index_unchanged=new==old,queries=len(lines)if action=='query'else 0,seconds=round(time.monotonic()-t,3))
  cases.append(rec);print('PASS',label,status,len(new),rec['seconds'],flush=True)
  if lines:results.extend(lines)
 def bcopy(label,raw=OBJECTS):return copy('body','body-index-lab-'+label,raw).parent
 k='ref-object-'+reports[0]['refObject'];only={k:OBJECTS[k]}
 run('plan-low','plan',rev=0,active=0,want={})
 run('kill-ref-before-manifest','stage-object-stop',rev=0,active=0,want=only,barrier=b'BODY REF OBJECT BARRIER ')
 run('unpublished-object-no-visibility','query',rev=0,active=0,error='Index',want=only)
 run('resume-low','populate',rev=0,active=0,want=TREES[0])
 pages=[('page',0,128),('page',128,128),('page',256,128)]
 full=[('full',ids[x])for x in ('genesis','local211','remote_first','comp319')]
 run('low-all-ref-and-original-bodies','query',rev=0,active=0,qs=pages+full,want=TREES[0])
 run('high-unpublished-shared-object-refused','query',rev=1,active=1,error='Index',want=TREES[0])
 run('history-low-still-valid','query',rev=0,active=1,mode=False,qs=[('id',ids['remote_last'])],want=TREES[0])
 run('kill-high-after-manifest','stage-manifest-stop',rev=1,active=1,want=TREES[1],barrier=b'BODY REF MANIFEST BARRIER ')
 run('cold-high-all-refs-and-bodies','query',rev=1,active=1,qs=pages+[('full',ids['remote_last']),('full',ids['comp319'])],want=TREES[1])
 run('inverse-publish-reused-ref-object','populate',want=OBJECTS)
 run('inverse-all-ref-and-prior-body','query',qs=pages+[('full',ids['remote_first']),('id','ff'*32),('page',321,10)],want=OBJECTS)
 run('historical-high-after-inverse','query',rev=1,mode=False,qs=[('id',ids['remote_last'])],want=OBJECTS)
 run('idempotent-inverse','populate',want=OBJECTS)
 run('wrong-index-pin','query',overrides={'indexPin':'01'*32},error='BodyProof',want=OBJECTS)
 run('stale-active-joint','query',overrides={'activeJointGeneration':G[1]['jointGeneration']},error='JointProof',want=OBJECTS)
 run('incorrect-active-mode-history','query',rev=1,error='JointProof',want=OBJECTS)
 run('candidate-prefix-only-no-proof','populate',cp=restart,overrides={'candidateGeneration':R['generation']['digest']},error='Proof',want=OBJECTS)
 run('wrong-local-body-source','query',alter='local',error='Proof',want=OBJECTS)
 run('wrong-local-complement','query',alter='comp',error='Proof',want=OBJECTS)
 # Proof can never outlive an actually referenced immutable source object.
 remote=next(z for z in REFS if z['id']==ids['remote_first']);obj='candidate-object-'+remote['sourcePin']
 badc=copy('record','missing-recorded-body',{x:y for x,y in CB.items()if x!=obj})
 run('missing-recorded-body-no-cache-trust','query',cp=badc,error='Proof',want=OBJECTS)
 badc=copy('record','corrupt-recorded-body',CB);p=badc.parent/('record-'+obj);a=p.read_bytes();p.write_bytes(a[:-1]+bytes([a[-1]^1]))
 run('corrupt-recorded-body-no-cache-trust','query',cp=badc,error='Proof',want=OBJECTS)
 p0=M['reports'][2]['pages'][0]['digest'];badm=copy('catalog','block-catalog-lab-missing-page',{x:y for x,y in MB.items()if x!='metadata-page-'+p0}).parent
 run('missing-metadata-page-no-source-promotion','query',mp=badm,error='Metadata',want=OBJECTS)
 badm=copy('catalog','block-catalog-lab-corrupt-page',MB).parent;p=badm/('catalog-metadata-page-'+p0);r=p.read_bytes();p.write_bytes(r[:-1]+bytes([r[-1]^1]))
 run('corrupt-metadata-no-publication','populate',mp=badm,error='Metadata',want=OBJECTS)
 bp=bcopy('missing-ref',{x:y for x,y in OBJECTS.items()if x!=k});run('missing-reference-object','query',dir=bp,error='Index')
 bp=bcopy('corrupt-ref');p=bp/('body-'+k);r=p.read_bytes();p.write_bytes(r[:-1]+bytes([r[-1]^1]));run('corrupt-reference-object','query',dir=bp,error='Index')
 # Self-consistently wrong source reference bytes under expected filename.
 fake=bytearray(OBJECTS[k]);fake[10+67]^=1;fake[-32:]=hashlib.sha256(fake[:-32]).digest();bp=bcopy('wrong-ref',{k:bytes(fake)})
 run('conflicting-orphan-object-refused-before-manifest','populate',dir=bp,error='Index')
 bp=bcopy('symlink-ref');p=bp/('body-'+k);p.unlink();p.symlink_to(data/('body-'+k));run('same-byte-symlink-refused','query',dir=bp,error='Index')
 bad='manifest-'+reports[2]['jointGeneration'];bp=bcopy('missing-active-manifest',{x:y for x,y in OBJECTS.items()if x!=bad})
 run('missing-active-manifest','query',dir=bp,error='Index');run('valid-historical-manifest-still-usable','query',rev=1,mode=False,dir=bp,qs=[('id',ids['remote_last'])])
 run('late-invalid-query-no-partial-output','query',qs=[('id',ids['remote_first']),('page',322,1)],error='Page',want=OBJECTS)
 run('overlong-query-refused','query',qs=[('status',)],modify=lambda raw:raw+b'\x00',error='Query',want=OBJECTS)
 check_original();check_index(data,OBJECTS)
 out=dict(scope='Actual prior native original archive stores, independent native reference index persistence and recovery, no live/current authority',native_binary_sha256=sha(o.binary.read_bytes()),cases=cases,source_files_unchanged=True,actual_sigkills=sum(x['actual_sigkill']for x in cases),negative_cases=sum(x['expected_failure']is not None for x in cases),query_items=sum(x['queries']for x in cases),case_count=len(cases),index_file_hashes={k:sha(v)for k,v in physical(data/'body').items()},actual_original_candidate_files=len(CB),actual_original_joint_files=len(JB),actual_original_metadata_files=len(MB),actual_restart_files=len(RB),all_963_records_match=True,body_bytes_read_from_actual_sources=True,no_body_payload_copied_to_index=True,all_generations_share_one_reference_object=True,no_additional_active_pointer=True,isolated_network_namespace=True,currentAdmission=False,currentStateWrite=False,elapsed_seconds=round(time.monotonic()-start,3))
 o.receipt.write_text(json.dumps(out,indent=2,sort_keys=True)+'\n');print('PASS all',len(cases),'native source/index cases',flush=True)
if __name__=='__main__':main()
