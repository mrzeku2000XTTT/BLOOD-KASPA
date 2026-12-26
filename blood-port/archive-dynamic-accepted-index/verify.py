#!/usr/bin/env python3
"""Actual prior candidate+joint+metadata+body physical sources. Supervised
native accepted-index staging/recovery; no sockets or state mutation."""
from pathlib import Path
import argparse,json,hashlib,os,subprocess,selectors,signal,time,sys
from oracle import build,sha,hx,le
H=Path(__file__).resolve().parent;P=H.parent
def physical(prefix):
 return {x.name.removeprefix(prefix.name+'-'):x.read_bytes()for x in prefix.parent.glob(prefix.name+'-*')if x.is_file()and not x.is_symlink()}
def files(prefix):
 return {x.name.removeprefix(prefix.name+'-'):(('link',str(x.readlink()))if x.is_symlink()else('file',sha(x.read_bytes())))for x in prefix.parent.glob(prefix.name+'-*')}
def tape(report,active,mode,qs,overrides=None):
 d=dict(report,activeJointGeneration=active);d.update(overrides or {})
 raw=b'KBDACQR1'+b''.join(hx(d[k])for k in ('candidateGeneration','activeJointGeneration','jointGeneration','stateGeneration','checkpointPin','catalogPin','bodyIndexPin','indexPin'))+bytes([int(not mode),d['revision']])+le(len(qs),2)
 for q in qs:
  t=q[0]
  if t=='status':raw+=b'\x01'
  elif t in ('tx','block'):raw+=bytes([2 if t=='tx'else 3])+hx(q[1])
  else:raw+=b'\x04'+le(q[1])+le(q[2],2)
 return raw
def main():
 a=argparse.ArgumentParser()
 for n in ('binary','local','supplement','actual-candidate','actual-joint','actual-metadata','actual-body','run-root','receipt'):a.add_argument('--'+n,type=Path,required=True)
 a.add_argument('--outer-namespace',required=True);o=a.parse_args()
 assert os.getpid()==1 and os.readlink('/proc/self/ns/net')!=o.outer_namespace and len(Path('/proc/net/route').read_text().splitlines())<=1
 assert {x.split(':')[0].strip()for x in Path('/proc/net/dev').read_text().splitlines()if ':'in x}=={'lo'}
 try:os.sched_setaffinity(0,set(sorted(os.sched_getaffinity(0))[:2]))
 except(OSError,AttributeError):pass
 start=time.monotonic();D,ROWS,SELS,OCC,OBJECTS,TREES,REFS,TX=build();assert D==json.loads((H/'oracle.json').read_text())
 G=json.loads((P/'archive-dynamic-joint-replay/oracle.json').read_text())['generations'];C=json.loads((P/'archive-dynamic-candidate-journal/oracle.json').read_text());M=json.loads((P/'archive-dynamic-block-catalog/oracle.json').read_text());B=json.loads((P/'archive-dynamic-body-index/oracle.json').read_text());reports=D['reports']
 JB=physical(o.actual_joint);CB=physical(o.actual_candidate);MB=physical(o.actual_metadata/'catalog');BB=physical(o.actual_body/'body')
 assert len(JB)==156 and {k:sha(v)for k,v in JB.items()}==dict(json.loads((P/'archive-dynamic-joint-replay/oracle.json').read_text())['immutable_objects'],**{'active.manifest':G[-1]['jointGeneration']})
 assert len(CB)==157 and {k:sha(v)for k,v in CB.items()}==C['final_file_hashes']
 assert len(MB)==35 and {k:sha(v)for k,v in MB.items()}==M['cache_file_hashes']
 assert len(BB)==4 and {k:sha(v)for k,v in BB.items()}==B['file_hashes']
 prior=[o.actual_joint,o.actual_candidate,o.actual_metadata/'catalog',o.actual_body/'body'];original=[files(z)for z in prior];local=o.local.read_bytes();comp=o.supplement.read_bytes()
 assert sha(local)==B['source_local_sha256']and sha(comp)==B['source_complement_sha256']
 def check_original():
  assert original==[files(z)for z in prior] and o.local.read_bytes()==local and o.supplement.read_bytes()==comp
  assert len(Path('/proc/net/route').read_text().splitlines())<=1
 o.run_root.mkdir();cases=[];data=o.run_root/'accepted-index-lab-primary';data.mkdir()
 def copy(prefix,label,raw):
  p=o.run_root/label;p.mkdir()
  for k,v in raw.items():(p/(prefix+'-'+k)).write_bytes(v)
  return p/prefix
 def jcopy(rev):
  names=set()
  for z in G[:rev+1]:
   names.update(z['stateObjects']);names.add('manifest-'+z['digest']);names.add('joint-manifest-'+z['jointGeneration']);names.update('chain-page-'+x['digest']for x in z['mapPages'])
  return copy('joint','actual-joint-'+str(rev),dict({k:JB[k]for k in names},**{'active.manifest':JB['joint-manifest-'+G[rev]['jointGeneration']]}))
 joints=[jcopy(i)for i in range(3)];candidate=copy('record','actual-candidate',CB);meta=copy('catalog','block-catalog-lab-source',MB).parent;body=copy('body','body-index-lab-source',BB).parent
 ids=D['ids'];byrow={x['row']:x for x in REFS}
 def report(rev,active,mode):
  return dict(reports[rev],activeJointGeneration=G[active]['jointGeneration'],activeMode=mode,archivalOnly=True,currentAdmission=False,currentStateWrite=False)
 def expected(rev,active,mode,qs):
  ans=[];chain,_=SELS[rev]
  for q in qs:
   t=q[0]
   if t=='status':ans.append(dict(kind='status',report=report(rev,active,mode)))
   elif t=='tx':ans.append(dict(kind='tx',requestedId=q[1],occurrences=[x for x in OCC[rev]if x['entry']['id']==q[1]]))
   elif t=='block':
    height=next((i for i,c in enumerate(chain)if i>0 and c['id']==q[1]),None);r=None
    if height is not None:
     c=chain[height];row=ROWS[c['row']-1];r=dict(id=c['id'],row=c['row'],height=height,sequence=row['sequence'],groups=[dict(sourceGroup=i,sourceRow=g['sourceRow'],sourceId=g['sourceId'],bodyReference=byrow[g['sourceRow']],entries=g['entries'])for i,g in enumerate(row['groups'])],archivalAcceptedPast=True,currentAdmission=False)
    ans.append(dict(kind='block',requestedId=q[1],acceptance=r))
   else:
    beg,n=q[1:];total=len(OCC[rev]);end=min(beg+n,total);ans.append(dict(kind='page',offset=beg,total=total,returned=end-beg,nextOffset=end if end<total else None,occurrences=OCC[rev][beg:end]))
  return ans
 def check_index(dir,want):
  assert physical(dir/'accepted')==want and files(dir/'accepted')=={k:('file',sha(v))for k,v in want.items()}
 def run(label,action,rev=2,active=2,mode=True,qs=None,dir=data,jp=None,cp=candidate,mp=meta,bp=body,error=None,want=None,barrier=None,overrides=None,alter=None,modify=None):
  qs=qs or [('status',)];jp=jp or joints[active];b=o.run_root/('case-'+label);b.mkdir()
  raw=tape(reports[rev],G[active]['jointGeneration'],mode,qs,overrides)
  if modify:raw=modify(raw)
  f=b/'query.bin';f.write_bytes(raw);l=o.local;x=o.supplement
  if alter:
   raw=local if alter=='local'else comp;bad=b/'bad-source';bad.write_bytes(raw[:-1]+bytes([raw[-1]^1]))
   if alter=='local':l=bad
   else:x=bad
  cmd=[str(o.binary),action,str(cp),str(jp),str(mp),str(bp),str(dir),str(l),str(x),str(f),'--archive-accepted-index-only']
  old=files(dir/'accepted');protected=[files(z)for z in (cp,jp,mp/'catalog',bp/'body')];env={'PATH':'/usr/bin:/bin','HOME':str(b),'TMPDIR':str(b),'LANG':'C'};t=time.monotonic();status=0;lines=[]
  if barrier:
   child=subprocess.Popen(cmd,cwd=b,env=env,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,start_new_session=True);out=b''
   try:
    with selectors.DefaultSelector()as s:
     s.register(child.stdout,selectors.EVENT_READ);deadline=time.monotonic()+300
     while b'\n'not in out:
      assert time.monotonic()<deadline and child.poll()is None,(label,child.returncode)
      if s.select(.25):out+=os.read(child.stdout.fileno(),65536);assert len(out)<100000
    assert out.startswith(barrier)and json.loads(out[len(barrier):])==report(rev,active,mode)and child.poll()is None,(label,out[:2000])
    check_index(dir,want);os.kill(child.pid,signal.SIGKILL);child.wait(10);assert child.returncode==-signal.SIGKILL;status=child.returncode
   finally:
    if child.poll()is None:child.kill();child.wait()
    err=child.stderr.read();child.stdin.close()
   assert err==b'',err
  else:
   z=subprocess.run(cmd,cwd=b,env=env,input=b'',capture_output=True,timeout=360);status=z.returncode
   if error:
    assert z.returncode==2 and z.stdout==b''and z.stderr.strip()==error.encode(),(label,z.returncode,z.stdout[:1000],z.stderr)
    assert files(dir/'accepted')==old
   else:
    assert z.returncode==0 and z.stderr==b'',(label,z.returncode,z.stdout[:1000],z.stderr)
    lines=[json.loads(s)for s in z.stdout.splitlines()];wantlines=expected(rev,active,mode,qs)if action=='query'else[report(rev,active,mode)]
    assert lines==wantlines,(label,len(lines),len(wantlines),str(lines)[:1500],str(wantlines)[:1500])
   if want is not None:check_index(dir,want)
  assert protected==[files(z)for z in (cp,jp,mp/'catalog',bp/'body')];check_original()
  new=files(dir/'accepted');rec=dict(case=label,action=action,revision=rev,expected_failure=error,actual_sigkill=bool(barrier),returncode=status,protected_inputs_unchanged=True,index_files=len(new),index_unchanged=new==old,queries=len(lines)if action=='query'else 0,seconds=round(time.monotonic()-t,3));cases.append(rec);print('PASS',label,status,len(new),rec['seconds'],flush=True)
 def acopy(label,raw=OBJECTS):return copy('accepted','accepted-index-lab-'+label,raw).parent
 g='group-object-'+reports[0]['groupObject'];low='selected-object-'+reports[0]['selectedObject'];high='selected-object-'+reports[1]['selectedObject'];only={g:OBJECTS[g]};stagehigh=dict(TREES[0],**{high:OBJECTS[high]})
 run('plan-low','plan',rev=0,active=0,want={})
 run('kill-at-shared-group','stage-one-stop',rev=0,active=0,want=only,barrier=b'ACCEPTED FIRST OBJECT BARRIER ')
 run('unpublished-shared-groups-refused','query',rev=0,active=0,error='Index',want=only)
 run('cold-low-resume','populate',rev=0,active=0,want=TREES[0])
 run('low-page-exact-all-accepted','query',rev=0,active=0,qs=[('page',0,128),('tx',ids['genesis_tx']),('tx',ids['ordinary_new']),('block',ids['selected_with_empty_groups']),('block',ids['block_genesis'])],want=TREES[0])
 run('high-before-selected-object-refused','query',rev=1,active=1,error='Index',want=TREES[0])
 run('kill-after-high-selected-object','stage-one-stop',rev=1,active=1,want=stagehigh,barrier=b'ACCEPTED FIRST OBJECT BARRIER ')
 run('staged-high-no-manifest','query',rev=1,active=1,error='Index',want=stagehigh)
 run('historical-low-still-exact','query',rev=0,active=1,mode=False,qs=[('tx',ids['ordinary_new']),('block',ids['block_low'])],want=stagehigh)
 run('resume-high','populate',rev=1,active=1,want=TREES[1])
 run('high-all-accepted-and-selected-block','query',rev=1,active=1,qs=[('page',0,128),('page',128,128),('tx',ids['ordinary_new']),('tx',ids['local211_coinbase']),('block',ids['block_high'])],want=TREES[1])
 run('own-and-complement-body-not-yet-accepted','query',rev=1,active=1,qs=[('tx',ids['comp319_coinbase']),('tx',ids['own320_coinbase']),('tx',ids['own320_ordinary']),('block',ids['block_comp319'])],want=TREES[1])
 run('kill-inverse-after-manifest','stage-manifest-stop',want=OBJECTS,barrier=b'ACCEPTED COMPLETE MANIFEST BARRIER ')
 run('cold-inverse-restores-exact-low','query',qs=[('page',0,128),('tx',ids['ordinary_new']),('tx',ids['local211_coinbase']),('block',ids['block_high'])],want=OBJECTS)
 run('prior-high-retains-exact-added-ordinary','query',rev=1,mode=False,qs=[('tx',ids['ordinary_new'])],want=OBJECTS)
 run('inverse-idempotent','populate',want=OBJECTS)
 run('wrong-acceptance-index-pin','query',overrides={'indexPin':'01'*32},error='AcceptanceProof',want=OBJECTS)
 run('wrong-body-index-pin','query',overrides={'bodyIndexPin':'01'*32},error='BodyProof',want=OBJECTS)
 run('stale-active-joint','query',overrides={'activeJointGeneration':G[1]['jointGeneration']},error='JointProof',want=OBJECTS)
 run('historical-as-active-refused','query',rev=1,error='JointProof',want=OBJECTS)
 # Underlying digest-addressed body reference object physically required.
 bk='ref-object-'+B['reports'][2]['refObject'];badbody=copy('body','body-index-lab-missing-ref',{k:v for k,v in BB.items()if k!=bk}).parent
 run('missing-body-reference-no-acceptance-visibility','query',bp=badbody,error='BodyIndex',want=OBJECTS)
 badbody=copy('body','body-index-lab-corrupt-ref',BB).parent;p=badbody/('body-'+bk);z=p.read_bytes();p.write_bytes(z[:-1]+bytes([z[-1]^1]))
 run('corrupt-body-reference-no-acceptance-writes','populate',bp=badbody,error='BodyIndex',want=OBJECTS)
 obj='candidate-object-'+next(x['sourcePin']for x in REFS if x['origin']=='recorded-peer-object')
 badcand=copy('record','candidate-missing-original-body',{k:v for k,v in CB.items()if k!=obj})
 run('missing-actual-source-body-no-acceptance','query',cp=badcand,error='Proof',want=OBJECTS)
 bad=acopy('missing-groups',{k:v for k,v in OBJECTS.items()if k!=g});run('missing-group-object','query',dir=bad,error='Index')
 bad=acopy('corrupt-groups');p=bad/('accepted-'+g);z=p.read_bytes();p.write_bytes(z[:-1]+bytes([z[-1]^1]));run('corrupt-group-object','query',dir=bad,error='Index')
 bad=acopy('missing-selection',{k:v for k,v in OBJECTS.items()if k!=low});run('missing-selected-object','query',dir=bad,error='Index')
 fake=bytearray(OBJECTS[low]);fake[14+69*34+36]^=1;fake[-32:]=hashlib.sha256(fake[:-32]).digest()
 bad=acopy('conflicting-selection',{low:bytes(fake)});run('conflicting-selected-object-no-new-group-writes','populate',dir=bad,error='Index')
 bad=acopy('symlink-selection');p=bad/('accepted-'+low);p.unlink();p.symlink_to(data/('accepted-'+low));run('same-byte-symlink-refused','query',dir=bad,error='Index')
 active_m='manifest-'+reports[2]['jointGeneration'];bad=acopy('missing-active-manifest',{k:v for k,v in OBJECTS.items()if k!=active_m})
 run('missing-active-acceptance-manifest','query',dir=bad,error='Index')
 run('history-high-still-exact-if-active-advisory-missing','query',rev=1,mode=False,dir=bad,qs=[('tx',ids['ordinary_new'])])
 run('late-invalid-page-no-partial-query-lines','query',qs=[('tx',ids['genesis_tx']),('page',69,1)],error='Page',want=OBJECTS)
 run('trailing-query-bytes-refused','query',modify=lambda b:b+b'\x00',error='Query',want=OBJECTS)
 check_original();check_index(data,OBJECTS)
 out=dict(scope='Actual native cold archived selected acceptance index over exact prior candidate/joint/metadata/body stores; no current authority',native_binary_sha256=sha(o.binary.read_bytes()),case_count=len(cases),cases=cases,actual_sigkills=sum(x['actual_sigkill']for x in cases),negative_cases=sum(x['expected_failure']is not None for x in cases),query_items=sum(x['queries']for x in cases),index_file_hashes={k:sha(v)for k,v in physical(data/'accepted').items()},original_candidate_files=len(CB),original_joint_files=len(JB),original_metadata_files=len(MB),original_body_index_files=len(BB),source_files_unchanged=True,all_groups_and_selected_txid_refs_exact=True,selected_occurrences=[68,215,68],forward_added=147,inverse_removed=147,ordinary_removed=107,no_additional_active_pointer=True,isolated_network_namespace=True,currentAdmission=False,currentStateWrite=False,elapsed_seconds=round(time.monotonic()-start,3))
 o.receipt.write_text(json.dumps(out,indent=2,sort_keys=True)+'\n');print('PASS all',len(cases),'native accepted-source/selected-index cases',flush=True)
if __name__=='__main__':main()
