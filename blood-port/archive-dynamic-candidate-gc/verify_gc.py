#!/usr/bin/env python3
"""Actual native staging, private lab GC, process death + exact preservation."""
from pathlib import Path
import argparse,hashlib,json,os,subprocess,selectors,signal,time,runpy,sys
H=Path(__file__).resolve().parent;P=H.parent
h=lambda b:hashlib.sha256(b).digest();sha=lambda b:h(b).hex();hx=bytes.fromhex
def tree(d):
 out={}
 for p in d.iterdir():
  if p.is_symlink():out[p.name]=('link',str(p.readlink()))
  elif p.is_file():out[p.name]=('file',p.read_bytes())
  else:out[p.name]=('dir',None)
 return out
def record_tree(d):return {k.removeprefix('record-'):v[1]for k,v in tree(d).items()if k.startswith('record-')and v[0]=='file'}
def raw_prefix(p):
 return {f.name[len(p.name)+1:]:f.read_bytes()for f in p.parent.glob(p.name+'-*') if f.is_file()and not f.is_symlink()}
def tape(ev):return b'KBDOBS01'+len(ev).to_bytes(2,'little')+b''.join(bytes([e['direction']=='recv'])+e['wire_bytes'].to_bytes(4,'little')+hx(e['wire_hex'])for e in ev)
def verify_fixture(full,restart):
 old=runpy.run_path(str(P/'archive-dynamic-candidate-journal/oracle.py'),run_name='prior_actual_oracle')
 d,trees,objects,manifests,ev=old['build']();assert d==json.loads((P/'archive-dynamic-candidate-journal/oracle.json').read_text())
 # The retained full original and actual separate-process restart candidate
 # inputs are immutable; all private lab copies sourced from their actual bytes.
 FB=raw_prefix(full);assert FB==trees[-1]
 net=json.loads((P/'archive-dynamic-restart-resume/ORACLE.json').read_text());RB=raw_prefix(restart)
 assert len(RB)==38 and set(RB)==set(net['prefix_file_hashes'])|{'resume-anchor'}
 assert {k:sha(v)for k,v in RB.items()if k!='resume-anchor'}==net['prefix_file_hashes']and sha(RB['resume-anchor'])==net['anchor_hashes']['594']
 # Independent original oracle computes a real prefix37 continuation
 # plan with the same still-recorded old stream (not a reconnection claim).
 old['build'].__globals__['STOPS']=[0,24,37,42];dr,tr,ob,mr,er=old['build']()
 assert dr['generations'][2]==net['generation'] and tr[2]=={k:v for k,v in RB.items()if k!='resume-anchor'}and er==ev
 return (d,trees,objects,manifests,ev,FB),(dr,tr,ob,mr,er,RB)
def main():
 a=argparse.ArgumentParser()
 for n in ('gc','writer','local','actual-full','actual-restart','run-root','receipt'):a.add_argument('--'+n,type=Path,required=True)
 a.add_argument('--outer-namespace',required=True);o=a.parse_args();assert os.getpid()==1 and os.readlink('/proc/self/ns/net')!=o.outer_namespace
 assert len(Path('/proc/net/route').read_text().splitlines())<=1 and {l.split(':',1)[0].strip()for l in Path('/proc/net/dev').read_text().splitlines()if ':' in l}=={'lo'}
 try:os.sched_setaffinity(0,set(sorted(os.sched_getaffinity(0))[:2]))
 except(OSError,AttributeError):pass
 start=time.monotonic();full,restart=verify_fixture(o.actual_full,o.actual_restart);origF=raw_prefix(o.actual_full);origR=raw_prefix(o.actual_restart);original_local=sha(o.local.read_bytes())
 assert original_local==full[0]['source']
 o.run_root.mkdir();cases=[];lab_records=[]
 def create(label,data,rev):
  d,ts,ob,ms,ev,raw=data;g=d['generations'][rev];nextg=d['generations'][rev+1];base=ts[rev]
  path=o.run_root/('candidate-gc-lab-'+label);path.mkdir()
  for k,v in base.items():
   if k!='candidate-active':assert raw[k]==v
   # Pointer is copied from actual immutable generation (same raw pointer
   # serialization for prior active state), not an invented positive journal.
   (path/('record-'+k)).write_bytes(v)
  if 'resume-anchor' in raw:(path/'record-resume-anchor').write_bytes(raw['resume-anchor'])
  (path/'keep-unrelated.txt').write_bytes(b'not candidate data')
  marker=b'KBDGCL01'+hx(d['source'])+hx(g['digest'])+hx(nextg['digest']);marker+=h(marker)
  (path/'GC-LAB-AUTHORIZATION').write_bytes(marker)
  delta=ev[d['stops'][rev]:d['stops'][rev+1]];f=o.run_root/(label+'-delta.bin');f.write_bytes(tape(delta))
  obj=[]
  for e in d['edges'][d['stops'][rev]:d['stops'][rev+1]]:
   k='candidate-object-'+e['object']
   if k not in obj:obj.append(k)
  protected=[k for k in obj if k in base];manifest='candidate-manifest-'+nextg['digest']
  orphan=[manifest]+[k for k in obj if k not in base]
  planned={manifest:ms[manifest],**{k:ob[k]for k in obj if k not in base}}
  return dict(path=path,base=base,base_tree=tree(path),delta=f,active=g,staged=nextg,protected=protected,orphan=orphan,planned=planned,fixture=data,revision=rev)
 def exact(lab,extra=()):
  want=dict(lab['base_tree'])
  for k in extra:want['record-'+k]=('file',lab['planned'][k])
  assert tree(lab['path'])==want,(lab['path'],set(tree(lab['path']))-set(want),set(want)-set(tree(lab['path'])))
 def report(lab,present):
  g=lab['active'];n=lab['staged'];eligible=[k for k in lab['orphan']if k in present]
  s=g['source'];a=g['digest'];d=n['digest']
  return dict(source=s,active=a,staged=d,planPin=sha(b'KBDGCPL1'+hx(s)+hx(a)+hx(d)),activeRevision=g['revision'],activeEvents=g['events'],committedManifests=g['revision']+1,committedObjects=sum(k.startswith('candidate-object-')for k in lab['base']),protectedSharedObjects=len(lab['protected']),eligibleObjects=sum(k.startswith('candidate-object-')for k in eligible),eligibleManifest=eligible[0].startswith('candidate-manifest-')if eligible else False,eligibleBytes=sum(len(lab['planned'][k])for k in eligible),eligibleNames=['record-'+k for k in eligible],archivalOnly=True,currentAdmission=False,realCurrentStateWrite=False)
 def good_sources():
  assert raw_prefix(o.actual_full)==origF and raw_prefix(o.actual_restart)==origR and sha(o.local.read_bytes())==original_local
  assert len(Path('/proc/net/route').read_text().splitlines())<=1
 def invoke(label,cmd,expect=None,err=None,barrier=None,check=None):
  b=o.run_root/('case-'+label);b.mkdir();env={'PATH':'/usr/bin:/bin','HOME':str(b),'TMPDIR':str(b),'LANG':'C'};t=time.monotonic();out=b'';stderr=b''
  if barrier:
   c=subprocess.Popen(cmd,cwd=b,env=env,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,start_new_session=True)
   try:
    with selectors.DefaultSelector()as s:
     s.register(c.stdout,selectors.EVENT_READ);end=time.monotonic()+120
     while b'\n'not in out:
      assert time.monotonic()<end and c.poll()is None
      if s.select(.25):out+=os.read(c.stdout.fileno(),65536);assert len(out)<100000
    assert out.startswith(barrier)and c.poll()is None,(out[:1000],barrier)
    assert json.loads(out[len(barrier):])==expect
    if check:check()
    c.kill();tail,stderr=c.communicate(timeout=30);out+=tail;assert c.returncode==-signal.SIGKILL and not stderr;rc=c.returncode
   finally:
    if c.poll()is None:c.kill();c.communicate(timeout=30)
  else:
   z=subprocess.run(cmd,cwd=b,env=env,stdin=subprocess.DEVNULL,capture_output=True,timeout=180);out,stderr,rc=z.stdout,z.stderr,z.returncode
   if err:
    assert (rc,stderr)==err and not out,(label,rc,stderr,out[:1000])
   else:
    assert rc==0 and not stderr and json.loads(out)==expect,(label,rc,stderr,out[:1000],str(expect)[:1000])
   if check:check()
  (b/'stdout').write_bytes(out);(b/'stderr').write_bytes(stderr);good_sources()
  cases.append(dict(case=label,return_code=rc,actual_sigkill=bool(barrier),diagnostic=stderr.decode().strip(),stdout_sha256=sha(out),elapsed_seconds=round(time.monotonic()-t,3)))
  print('PASS',label,flush=True)
 def writer_status(lab):
  d=lab['fixture'][0];rev=lab['revision'];return dict(generation=d['generations'][rev],history=d['generations'][:rev+1],edges=d['edges'][:d['stops'][rev]])
 def wcmd(lab,action):
  cmd=[str(o.writer),action,str(lab['path']/'record'),str(o.local),lab['active']['digest']]
  if action!='status':cmd.append(str(lab['delta']))
  return cmd+['--archive-candidate-only']
 def stage(lab,all_data,label):
  rev=lab['revision'];d=lab['fixture'][0];delta=d['edges'][d['stops'][rev]:d['stops'][rev+1]]
  if all_data:present=list(lab['orphan']);action='stage-all'
  else:
   # First two actual observed raw objects may already be reachable.
   present=list(dict.fromkeys('candidate-object-'+e['object']for e in delta[:2]if 'candidate-object-'+e['object']not in lab['base']));action='stage-two'
  barrier=f'CANDIDATE BARRIER {action} {lab["staged"]["digest"]} '.encode()
  invoke(label,wcmd(lab,action),expect=lab['active'],barrier=barrier,check=lambda:exact(lab,present))
  return present
 def gc_cmd(lab,action,active=None,delt=None,flag=None,dir=None):
  return [str(o.gc),action,str(dir or lab['path']),str(o.local),active or lab['active']['digest'],str(delt or lab['delta']),flag or '--archive-candidate-gc-private-lab-only']
 def plan(lab,present,label):
  invoke(label,gc_cmd(lab,'plan'),expect=report(lab,present),check=lambda:exact(lab,present))
 def reclaim(lab,present,label,kill=False):
  n=1 if kill else len(present);ordered=[x for x in lab['orphan']if x in present];remove=ordered[:n]
  after=[k for k in present if k not in remove];expected=dict(before=report(lab,present),after=report(lab,after),removed=len(remove),removedBytes=sum(len(lab['planned'][k])for k in remove),activeUnchanged=True)
  invoke(label,gc_cmd(lab,'reclaim-one-stop'if kill else 'reclaim'),expect=expected,barrier=b'GC STABLE BARRIER 'if kill else None,check=lambda:exact(lab,after));return after
 def wstatus(lab,present,label):
  invoke(label,wcmd(lab,'status'),expect=writer_status(lab),check=lambda:exact(lab,present))
 def reapply(lab,label):
  d,ts,_,_,_,_=lab['fixture'];rev=lab['revision']+1;expected=dict(generation=d['generations'][rev],history=d['generations'][:rev+1],edges=d['edges'][:d['stops'][rev]])
  want=dict(lab['base_tree'])
  for n,v in ts[rev].items():want['record-'+n]=('file',v)
  invoke(label,wcmd(lab,'advance'),expect=expected,check=lambda:assert_equal(tree(lab['path']),want))
 def assert_equal(a,b):assert a==b,(set(a)-set(b),set(b)-set(a))
 def negative(lab,label,code,**kw):
  before=tree(lab['path']);invoke(label,gc_cmd(lab,'reclaim',**kw),err=code,check=lambda:assert_equal(tree(lab['path']),before))
 # Full staged successor, actual native writer crash, two independent GC kills.
 lab=create('full-crashes',full,10);present=stage(lab,True,'native-stage-all-kill')
 plan(lab,present,'full-dry-plan');present=reclaim(lab,present,'gc-kill-after-manifest-unlink',True);wstatus(lab,present,'cold-reopen-after-manifest-unlink')
 present=reclaim(lab,present,'gc-kill-after-first-object-unlink',True);wstatus(lab,present,'cold-reopen-after-object-unlink')
 present=reclaim(lab,present,'gc-resume-remaining');assert not present
 wstatus(lab,present,'cold-reopen-after-full-reclaim');reclaim(lab,present,'gc-idempotent-empty')
 reapply(lab,'native-re-stage-and-publish-exact');negative(lab,'post-publication-stale-gc',(2,b'Stale\n'))
 lab_records.append(dict(case='full-crashes',protected=lab['protected'],reclaimed_names=lab['orphan'],active_republished=lab['staged']['digest']))
 # Partial staged two actual full-block responses while old request in flight.
 lab=create('partial',full,7);present=stage(lab,False,'native-stage-two-kill')
 assert len(present)==2;plan(lab,present,'partial-dry-plan');present=reclaim(lab,present,'partial-reclaim');assert not present;wstatus(lab,present,'partial-cold-reopen');reapply(lab,'partial-reapply');lab_records.append(dict(case='partial',reclaimed_names=lab['orphan'][:0]+['two actual staged bodies'],active_republished=lab['staged']['digest']))
 # Shared ACK object must not be reclaimed although referenced by orphan plan.
 lab=create('dedup',full,5);present=stage(lab,True,'native-stage-shared-ack-kill');assert lab['protected']
 plan(lab,present,'shared-ack-dry-plan');present=reclaim(lab,present,'shared-ack-reclaim');assert not present;wstatus(lab,present,'shared-ack-cold-reopen');lab_records.append(dict(case='dedup',protected=lab['protected'],committed_bytes_preserved=True))
 # Actual distinct-process restart candidate store, copied with its 188-byte
 # native nonce/route/source/report anchor. GC does not touch this anchor.
 lab=create('actual-restart-copy',restart,2);anchor=lab['base_tree']['record-resume-anchor'];present=stage(lab,True,'actual-restart-copy-stage-kill')
 plan(lab,present,'actual-restart-copy-plan');present=reclaim(lab,present,'actual-restart-copy-reclaim');wstatus(lab,present,'actual-restart-copy-cold-reopen')
 assert tree(lab['path'])['record-resume-anchor']==anchor and len(record_tree(lab['path']))==38
 lab_records.append(dict(case='actual-restart-copy',protected_resume_anchor_sha256=sha(anchor[1]),recorded_files_after_reclaim=38,active=lab['active']['digest']))
 # Build a second actual private full stage and copy its exact files for
 # independent negative controls, no modifications to valid stores.
 seed=create('negative-seed',full,10);present=stage(seed,True,'native-negative-stage-kill')
 def negcopy(name):
  l=dict(seed);d=o.run_root/('candidate-gc-lab-'+name);d.mkdir()
  for k,v in tree(seed['path']).items():assert v[0]=='file';(d/k).write_bytes(v[1])
  l['path']=d;return l
 l=negcopy('unknown-object');k=next(k for k in full[2]if k not in l['base']and k not in l['planned']);(l['path']/('record-'+k)).write_bytes(full[2][k]);negative(l,'unplanned-valid-orphan-object',(2,b'Existing\n'))
 l=negcopy('unknown-manifest');k=next(k for k in full[3]if k not in l['base']and k not in l['planned']);(l['path']/('record-'+k)).write_bytes(full[3][k]);negative(l,'unplanned-valid-orphan-manifest',(2,b'Existing\n'))
 l=negcopy('corrupt-staged-object');k=next(k for k in present if k.startswith('candidate-object-'));f=l['path']/('record-'+k);raw=f.read_bytes();f.write_bytes(raw[:-1]+bytes([raw[-1]^1]));negative(l,'corrupt-staged-object',(2,b'Corrupt\n'))
 l=negcopy('symlink-staged-object');f=l['path']/('record-'+k);raw=f.read_bytes();f.unlink();target=l['path']/'same-bytes';target.write_bytes(raw);f.symlink_to(target.name);negative(l,'same-byte-symlink-target',(2,b'Corrupt\n'))
 l=negcopy('hardlink-object');f=l['path']/('record-'+k);os.link(f,l['path']/'hardlink-target');negative(l,'same-byte-hardlink-target',(2,b'Corrupt\n'))
 l=negcopy('missing-committed');q=next(k for k in l['base']if k.startswith('candidate-object-'));(l['path']/('record-'+q)).unlink();negative(l,'missing-committed-history',(2,b'Missing\n'))
 l=negcopy('corrupt-committed');f=l['path']/('record-'+q);raw=f.read_bytes();f.write_bytes(raw[:-1]+bytes([raw[-1]^1]));negative(l,'corrupt-committed-history',(2,b'Corrupt\n'))
 l=negcopy('bad-marker');f=l['path']/'GC-LAB-AUTHORIZATION';p=f.read_bytes();f.write_bytes(p[:-1]+bytes([p[-1]^1]));negative(l,'wrong-private-lab-marker',(2,b'Corrupt\n'))
 l=negcopy('wrong-delta');f=o.run_root/'other-delta.bin';st=full[0]['stops'][10];f.write_bytes(tape(full[4][st:st+1]));negative(l,'different-valid-delta-marker-binding',(2,b'Corrupt\n'),delt=f)
 l=negcopy('stale-pin');negative(l,'stale-active-pin',(2,b'Stale\n'),active=full[0]['generations'][9]['digest'])
 l=negcopy('over-inventory');for_extras=[l['path']/('extra-%04d'%i)for i in range(1025)]
 for f in for_extras:f.write_bytes(b'')
 negative(l,'bounded-inventory-refused',(2,b'Bounds\n'))
 l=negcopy('symlink-dir');alias=o.run_root/'candidate-gc-lab-alias';alias.symlink_to(l['path'],target_is_directory=True);negative(l,'noncanonical-symlink-dir-refused',(2,b'Path\n'),dir=alias)
 l=negcopy('current-flag');negative(l,'explicit-current-mode-refused',(3,b''),flag='--current')
 l=negcopy('truncated-tape');f=o.run_root/'bad-delta.bin';p=l['delta'].read_bytes();f.write_bytes(p[:-1]);negative(l,'truncated-observations-refused',(2,b'Input\n'),delt=f)
 good_sources()
 result=dict(scope='actual native private candidate staged-object reclaim only, no current/public or real store writes',gc_binary_sha256=sha(o.gc.read_bytes()),candidate_writer_sha256=sha(o.writer.read_bytes()),original_full_hashes={k:sha(v)for k,v in sorted(origF.items())},original_actual_restart_hashes={k:sha(v)for k,v in sorted(origR.items())},actual_full_files=len(origF),actual_restart_files=len(origR),actual_gc_sigkills=sum(x['actual_sigkill']and x['case'].startswith('gc-kill')for x in cases),actual_staging_sigkills=sum(x['actual_sigkill']and not x['case'].startswith('gc-kill')for x in cases),case_count=len(cases),elapsed_seconds=round(time.monotonic()-start,3),all_active_history_preserved=True,all_actual_input_sources_unchanged=True,actual_restart_anchor_preserved=True,no_external_route=True,public_network=False,current_admission=False,real_current_state_write=False,labs=lab_records,cases=cases)
 o.receipt.write_text(json.dumps(result,indent=2,sort_keys=True)+'\n');print('PASS',len(cases),'private candidate GC native process cases',result['elapsed_seconds'],'seconds',flush=True)
if __name__=='__main__':main()
