#!/usr/bin/env python3
"""Archive-only native COW physical persistence, cold restart and failure
regression. Requires independently derived complete shard/manifest/sidecar
oracle, never derives expected bytes from native output. Does not run live
Kaspa state, contact peers, or create current chain/UTXO authority."""
import argparse,hashlib,importlib.util,json,os,shutil,subprocess,tempfile,sys
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
H=lambda b:hashlib.sha256(b).hexdigest()
ARCHIVE='911f116d08930f71e592a7e255aadf544f5c5e930f1d4122a4ec3406e561f382'
SRC='19c65ac72d3315d322f8900d7b04e527a4eabe5e582981f5b0e73e1c575a37e2'
ROSTER='77c9dea3264201dfcaab2ca7532365b5a3dea0c1144906b496657d9ef4bad534'
QUAL='0d0f1c9162ea64f62fc45c9d9370fea026ca4450a0b40b1244ea2badd9a08007'
PAR='1ccb03aaf3c4d5308be1fdafc623065a3e6f8890b8a34a947d97d1bea9789a49'
CHILD='c8215226e55aadafc9a462384696cfa235575b0cfccdfa64b6e43138294cba81'
DELTA=[0,7,18,24,28,30,39,58]
def pin(p,h):
 b=p.read_bytes();assert H(b)==h,p.name;return b
def tree(p):
 return {x.name:H(x.read_bytes())for x in p.glob('node-*')if x.is_file()}
def physical(p):
 o={}
 if p.is_symlink():return {'rootLink':p.readlink().name}
 if not p.exists():return o
 for x in p.iterdir():
  if x.is_symlink():o[x.name]={'link':x.readlink().name}
  elif x.is_file():o[x.name]={'sha256':H(x.read_bytes()),'bytes':x.stat().st_size}
  else:o[x.name]={'kind':'directory'}
 return o
def file_hash(h,n):return {'sha256':h,'bytes':n}
def model(o):
 # Independent oracle JSON (exact raw archive-derived), never native report.
 p=o['parent'];c=o['child'];assert p['manifest']==PAR and c['manifest']==CHILD
 assert p['row']==688 and c['row']==691 and p['count']==1158 and c['count']==1164
 assert c['changed']==DELTA and p['changed']==list(range(64))
 assert len(p['objects'])==len(c['objects'])==64
 assert len(p['image_digests'])==len(c['image_digests'])==64
 assert p['object_bytes']==122276 and c['object_bytes']==53504
 assert p['sidecar_bytes']==c['sidecar_bytes']==1739 and o['qualification_pin']==QUAL
 q={}
 for endpoint in (p,c):
  for z in endpoint['objects']:
   name='index-shard-'+z['digest'];item=file_hash(z['digest'],z['length'])
   if name in q:assert q[name]==item
   q[name]=item
 assert len(q)==72
 def m(x):
  f=file_hash(x['manifest'],3136);out={'index-active.manifest':f,'index-manifest-'+x['manifest']:f,'index-proof-'+x['manifest']:file_hash(x['sidecar_pin'],x['sidecar_bytes'])}
  for z in x['objects']:out['index-shard-'+z['digest']]=file_hash(z['digest'],z['length'])
  return out
 old=m(p);new=old|m(c);assert len(old)==67 and len(new)==77
 first=c['objects'][DELTA[0]]['digest'];stage=old|{'index-shard-'+first:q['index-shard-'+first]}
 assert len(stage)==68
 return p,c,old,new,stage
def oracle_model(a):
 # Profile's independent exact public archive math, not native results.
 pin(a.oracle,a.oracle_sha);pin(a.body_oracle,'79bbfee32c0a1f3eb5c58a87dc0b96bb734b5d513cb1359e6ca7254cbe43cc71')
 sys.dont_write_bytecode=True
 spec=importlib.util.spec_from_file_location('independent_archive_math',a.oracle);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
 f=m.fixture(a.source,a.body_oracle);reports,files=m.physical(f)
 assert len(reports)==2 and len(files)==76
 def convert(r):
  z=sorted(r['descriptors'],key=lambda x:x['index']);assert [x['index']for x in z]==list(range(64))
  return dict(manifest=r['manifest'],row=r['row'],count=r['rows'],id=r['id'],root=r['root'],sequence=r['sequence'],changed=r['changed'],
    object_bytes=r['changedObjectsBytes'],image_digests=r['imageDigests'],objects=[dict(digest=x['objectPin'],length=x['objectBytes'])for x in z],
    sidecar_pin=r['sidecarPin'],sidecar_bytes=r['sidecarLen'])
 p,c=map(convert,reports);assert reports[0]['proofPin']==reports[1]['proofPin']=='d7018bfcf341105bb91033883156f775b2d0c5525348ba4b98abcf3b702ad468'
 o=dict(qualification_pin=QUAL,proof_pin=reports[0]['proofPin'],parent=p,child=c)
 p,c,old,new,stage=model(o)
 assert {k:file_hash(H(v),len(v))for k,v in files.items()}=={k:v for k,v in new.items()if k!='index-active.manifest'}
 return o,p,c,old,new,stage
def run(a):
 pin(a.binary,a.binary_sha);pin(a.archive,ARCHIVE)
 iso_src=a.source/'blood-port/peer-rust-reference-loopback/isolation.py';pin(iso_src,'7e42261c62ceb410fa3be62a36c287272d7e2800713c859f29ba43b52b98a66c');spec=importlib.util.spec_from_file_location('isolated_archive',iso_src);iso=importlib.util.module_from_spec(spec);spec.loader.exec_module(iso)
 assert os.getpid()==1
 isolate,check=iso.activate(a.outer)
 def packets():
  row=next(l.split(':')[1].split()for l in Path('/proc/net/dev').read_text().splitlines()[2:]if l.split(':')[0].strip()=='lo');return tuple(map(int,(row[0],row[1],row[8],row[9])))
 initial_packets=packets()
 o,p,c,old,new,stage=oracle_model(a)
 assert packets()==initial_packets;check()
 latest=tree(a.latest);older=tree(a.older);assert len(latest)==70 and len(older)==29
 assert latest==json.loads((a.source/'blood-port/tn10-unified-capture24-runtime/VERIFICATION.json').read_text())['files']
 roster=a.latest/'split/consumer/expanded24.roster';pin(roster,ROSTER)
 with tempfile.TemporaryDirectory(prefix='archive-storage-qa-')as td:
  w=Path(td);home=w/'home';env=iso.isolated_env(home)
  dirs=[];checks=[];canonical={}
  def immutable():
   assert tree(a.latest)==latest and tree(a.older)==older and H(a.archive.read_bytes())==ARCHIVE and H(roster.read_bytes())==ROSTER and packets()==initial_packets;check()
  def fresh():
   d=Path(tempfile.mkdtemp(prefix='blood-archive-admission-',dir='/tmp'));dirs.append(d);return d
  def clone(d):
   n=fresh()
   for f in d.iterdir():shutil.copyfile(f,n/f.name)
   return n
  def report(r,end,after):
   assert r['row']==end['row']and r['id']==end['id']and r['root']==end['root']and r['sequence']==end['sequence']
   assert r['rows']==end['count']and r['revision']==(1 if after else 0)and r['previous']==(PAR if after else '0'*64)
   assert r['manifest']==end['manifest']and r['imageDigests']==end['image_digests']and r['evidencePin']==end['sidecar_pin']and r['scopePin']==o['proof_pin']
   assert r['archivedStateDurable']and not any(r[k]for k in ('currentAuthorized','stateImportAllowed','synced'))
  def execute(name,mode,d,expected=None,deny=False,preflight=False,deny_expected=None):
   before=physical(d);cmd=[str(a.binary),'--offline-acquire',str(a.latest/'node'),str(roster),ROSTER,'offline-archive-admission',SRC,str(a.archive),ARCHIVE,mode,str(d),'--archive-diagnostic-only']
   q=subprocess.run(cmd,capture_output=True,text=True,env=env,timeout=420);immutable()
   # Record and verify the genuine state mutation/refusal boundary before
   # running any later test on a different disposable copy.
   entry=dict(case=name,mode=mode,exit=q.returncode)
   if deny:
    assert q.returncode==2 and not q.stdout,(name,q.returncode,q.stdout,q.stderr)
    after=physical(d);assert after==(before if deny_expected is None else deny_expected)
    if deny_expected is not None:assert after["index-active.manifest"]==before["index-active.manifest"]
    if not preflight:assert 'Exact separate archive operation refused' in q.stderr,(name,q.stderr)
    else:assert 'Private archive directory required' in q.stderr or 'Explicit separate private archive directory required' in q.stderr
    entry.update(refusal=q.stderr.strip(),unchanged=after==before,activePointerUnchanged=True);checks.append(entry);print('PASS refusal',name,flush=True);return
   assert q.returncode==0,(name,q.stdout,q.stderr);r=json.loads(q.stdout)
   assert physical(d)==expected,(name,set(physical(d))^set(expected))
   assert r['event']=='offline-archive-admission'and r['archiveDiskMode']==mode and r['archiveFixturePin']==ARCHIVE and r['sourcePin']==SRC
   assert r['generation']=='df5c3b9a607e034b99043092e793b56826d1d3fbacf7a3902f9cbfbabf06f33e'
   assert r['catalog']=='a63a0ebd085bc2a7b6f89b9bddc0aa7c6e2680e5362ace43f870e072498ad22c'and r['lifecycleDigest']=='35bb344ff11d80b882f48b6c284f1c566663ab843c9e2acafd6e36882759c495'
   assert r['archiveProfile']=='Custom450-Go-reference-skip-PoW'and r['qualification']['digest']==QUAL and r['qualification']['archiveQualified'] and not r['qualification']['currentAuthorized']
   assert not any(r[k]for k in ('currentHistoryAuthenticated','currentArchiveAdoptionAllowed','currentAdmissionAllowedByArchive','currentSignedInputsAuthenticated','stateWritten','stateImportAllowed','synced','publicNetworkStarted'))
   assert r['archiveScope']['evidencePin']==o['proof_pin']and r['archiveScope']['qualificationPin']==QUAL and not r['archiveScope']['liveStoreAllowed']
   plan=r['archivePlan'];assert plan['parentManifest']==PAR and plan['nextManifest']==CHILD and plan['changedIndexes']==DELTA and plan['changed']==8 and plan['stagingBytes']==56640 and plan['imageDigests']==c['image_digests'] and plan['proofPin']==c['sidecar_pin']
   after=mode in ('commit','reopen');report(r['archiveDiskReadback'],c if after else p,after)
   assert r['archiveOutpointReadbackChecks']==14 and len(r['derivedUtxoDiff']['removed'])==4 and len(r['derivedUtxoDiff']['added'])==10
   if after:
    report(r['immutableParentReadback'],p,False);assert r['immutableParentOutpointChecks']==14
   else:assert r['immutableParentReadback'] is None
   if mode.startswith('reopen'):assert physical(d)==before
   entry.update(manifest=r['archiveDiskReadback']['manifest'],root=r['archiveDiskReadback']['root'],rows=r['archiveDiskReadback']['rows'],objectFiles=len(expected),readbackChecks=14,unchanged=before==expected)
   canonical[name]=r;checks.append(entry);print('PASS',name,flush=True)
  try:
   target=fresh();execute('commit-without-parent-refused','commit',target,deny=True)
   execute('initialize-exact-parent','initialize',target,old)
   execute('idempotent-parent-reopen-via-initialize','initialize',target,old)
   execute('stage-one-changed-shard-no-active-switch','stage',target,stage)
   execute('cold-current-parent-after-partial-stage','reopen-parent',target,stage)
   execute('child-does-not-recover-from-partial-stage','reopen',target,deny=True)
   # An interrupted physical stage with one bad unpublished new shard:
   # commit can durably stage its exact immutable proof but must refuse
   # the conflicting object, leaving the old active manifest untouched.
   failed=clone(target);first_name='index-shard-'+c['objects'][DELTA[0]]['digest']
   bad=bytearray((failed/first_name).read_bytes());bad[len(bad)//2]^=1;(failed/first_name).write_bytes(bad)
   failed_before=physical(failed);assert failed_before['index-active.manifest']==old['index-active.manifest']
   inert=failed_before|{'index-proof-'+CHILD:new['index-proof-'+CHILD]}
   execute('commit-refuses-corrupt-unpublished-shard-old-pointer-preserved','commit',failed,deny=True,deny_expected=inert)
   execute('exact-old-cold-recovery-with-inert-child-proof-and-bad-shard','reopen-parent',failed,inert)
   execute('child-proof-alone-never-activates-unpublished-generation','reopen',failed,deny=True)
   assert physical(target)==stage
   execute('commit-exact-archived-transition','commit',target,new)
   execute('cold-child-and-immutable-parent','reopen',target,new)
   execute('repeat-cold-child','reopen',target,new)
   execute('idempotent-commit-no-object-or-pointer-bytes-change','commit',target,new)
   execute('cannot-reactivate-parent-initializer-after-commit','initialize',target,deny=True)
   execute('cannot-stage-from-stale-parent-after-commit','stage',target,deny=True)
   execute('cannot-claim-current-parent-after-commit','reopen-parent',target,deny=True)
   protected=physical(target);assert protected==new
   def corrupt_copy(name,f,kind,other=None):
    d=clone(target);file=d/f
    if kind=='missing':file.unlink()
    elif kind=='symlink':file.unlink();file.symlink_to(target/f)
    elif kind=='torn':file.write_bytes(file.read_bytes()[:-1])
    elif kind=='byte':
     b=bytearray(file.read_bytes());b[len(b)//2]^=1;file.write_bytes(b)
    elif kind=='foreign':file.write_bytes((target/other).read_bytes())
    else:raise AssertionError(kind)
    execute(name,'reopen',d,deny=True);assert physical(target)==protected
   child_proof='index-proof-'+CHILD;parent_proof='index-proof-'+PAR
   child_manifest='index-manifest-'+CHILD;parent_manifest='index-manifest-'+PAR
   changed='index-shard-'+c['objects'][DELTA[0]]['digest'];old_changed='index-shard-'+p['objects'][DELTA[0]]['digest']
   shared='index-shard-'+c['objects'][next(i for i in range(64)if i not in DELTA)]['digest']
   cases=[
    ('missing-child-proof',child_proof,'missing',None),
    ('corrupt-child-proof',child_proof,'byte',None),
    ('nofollow-child-proof-symlink',child_proof,'symlink',None),
    ('valid-foreign-parent-proof-at-child-name',child_proof,'foreign',parent_proof),
    ('missing-historical-parent-proof',parent_proof,'missing',None),
    ('torn-child-immutable-manifest',child_manifest,'torn',None),
    ('valid-foreign-parent-manifest-at-child-name',child_manifest,'foreign',parent_manifest),
    ('torn-changed-shard',changed,'torn',None),
    ('valid-old-shard-at-new-shard-name',changed,'foreign',old_changed),
    ('missing-unchanged-shared-shard',shared,'missing',None),
    ('missing-historical-previous-changed-shard',old_changed,'missing',None),
    ('nofollow-shard-symlink',changed,'symlink',None),
    ('corrupt-active-pointer','index-active.manifest','byte',None),
    ('previous-valid-active-pointer-refuses-child','index-active.manifest','foreign',parent_manifest),
    ('nofollow-active-pointer-symlink','index-active.manifest','symlink',None),
   ]
   offset=len(checks)
   # Independent private corrupt copies do not access or write one another.
   with ThreadPoolExecutor(max_workers=a.workers)as pool:list(pool.map(lambda k:corrupt_copy(*k),cases))
   order={x[0]:i for i,x in enumerate(cases)};checks[offset:]=sorted(checks[offset:],key=lambda x:order[x['case']])
   d=fresh();d.rmdir();d.symlink_to(target,target_is_directory=True);execute('nofollow-private-directory-root','reopen',d,deny=True,preflight=True);assert physical(target)==protected
   d=fresh();(d/parent_proof).write_bytes(b'incorrect-proof');execute('parent-initializer-refuses-conflicting-proof-without-staging','initialize',d,deny=True)
   execute('final-exact-cold-child-and-parent-after-all-refusals','reopen',target,new)
   immutable();assert physical(target)==protected and not [x for x in home.rglob('*')if x.is_file()]
   receipt=dict(scope='Independent native archive-only 64-shard physical COW and exact immutable qualification-sidecar restart/corruption regression; no current/live node state',binarySha256=a.binary_sha,archiveSha256=ARCHIVE,oracleSha256=a.oracle_sha,qualificationPin=QUAL,proofPin=o['proof_pin'],parentManifest=PAR,childManifest=CHILD,currentSourcePin=SRC,changedShardIndexes=DELTA,parentPhysicalFiles=old,childPhysicalFiles=new,partialPhysicalFiles=stage,originalCurrentFilesUnchanged=len(latest),originalOlderFilesUnchanged=len(older),networkPacketCountersUnchanged=True,currentAuthority=False,caseCount=len(checks),cases=checks,successfulNativeReports=canonical)
   a.receipt.write_text(json.dumps(receipt,sort_keys=True,indent=2)+'\n')
   print('PASS',len(checks),'actual native archive disk cases; all original states/fixture untouched; private archival pairs verified')
  finally:
   for d in reversed(dirs):
    if d.is_symlink():d.unlink()
    elif d.exists():shutil.rmtree(d)
if __name__=='__main__':
 a=argparse.ArgumentParser()
 for n in ('binary','source','latest','older','archive','oracle','body_oracle','receipt'):a.add_argument(n,type=Path)
 a.add_argument('--binary-sha',required=True);a.add_argument('--oracle-sha',required=True);a.add_argument('--outer',required=True);a.add_argument('--workers',type=int,default=1,choices=(1,2))
 run(a.parse_args())
