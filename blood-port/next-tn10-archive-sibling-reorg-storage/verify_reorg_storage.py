#!/usr/bin/env python3
"""Actual private archive sibling reorg physical and cold-restart regression.
Expected complete state/index/combined marker bytes are independently built
from original public archival source, never from the native receipt."""
import argparse,hashlib,importlib.util,json,os,shutil,struct,subprocess,sys,tempfile
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
H=lambda b:hashlib.sha256(b).hexdigest()
SRC='19c65ac72d3315d322f8900d7b04e527a4eabe5e582981f5b0e73e1c575a37e2'
ARCHIVE='911f116d08930f71e592a7e255aadf544f5c5e930f1d4122a4ec3406e561f382'
ROSTER='77c9dea3264201dfcaab2ca7532365b5a3dea0c1144906b496657d9ef4bad534'
QUAL='0d0f1c9162ea64f62fc45c9d9370fea026ca4450a0b40b1244ea2badd9a08007'
REORG='ee991dc924e5096a04270360561ff0588a69fd17687bd0329983672fd0f7c531'
OLD_PROOF='9e25be7cda23482be62cc46d340a73cf94d84efa3786a63c5ffb0df3b35c0299'
OLD='7005a6b5b097789f6ed1d6f68ca52e3cc9cf8b95c2e8af4925eabbdc4408ae48'
NEW='480095a2a705331e1734ded0984acb14e77f8d84fe3cc75503804681bc204e87'
OLD_STATE='d532b50dd3cb3e0af907c37df960559f5febeba9bd0b007349854cb127580982'
NEW_STATE='2ebb13b40052977b8d0c39ce9a2c8734442bfd696a5c9326a5fd835ec7f6b8b1'
ROOT='e43a9b9d0da32c5c445b8b22ff56647b021c179ce2f1b6dff974a3b4fa45a022'
OLD_ID='af2784b2fa5f17b3ec80a5e8950c180b637146727f9057d65adf7993737bbb15'
NEW_ID='b221a50c0b328911a37f0b776dcae610db3bf3340922164b74c0e3e390d617a5'
def pin(p,h):
 b=p.read_bytes();assert H(b)==h,p.name;return b
def load_module(p,h,name):
 pin(p,h);sys.dont_write_bytecode=True
 s=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def tree(p):return {x.name:H(x.read_bytes())for x in p.glob('node-*')if x.is_file()}
def physical(p):
 if p.is_symlink():return {'rootLink':p.readlink().name}
 if not p.exists():return {}
 out={}
 for f in p.iterdir():
  if f.is_symlink():out[f.name]={'link':f.readlink().name}
  elif f.is_file():out[f.name]={'sha256':H(f.read_bytes()),'bytes':f.stat().st_size}
  else:out[f.name]={'kind':'directory'}
 return out
def fhash(b):return {'sha256':H(b),'bytes':len(b)}
def marker(raw):
 assert len(raw)==800 and raw[:8]==b'KBRGC261'and bytes.fromhex(H(raw[:768]))==raw[768:]
 rev,row=struct.unpack_from('<QQ',raw,8)
 names='source qualification scopePin stateDigest tip common utxoRoot sequenceRoot laneRoot branchFlush indexPin laneVersionBlock stateManifest forwardObject forwardBase forwardWal forwardImage reverseObject reverseBase reverseWal reverseImage previous'.split()
 a={k:raw[24+i*32:56+i*32].hex()for i,k in enumerate(names)}
 a.update(dict(zip('highest score utxoRows laneVersions branchNodes'.split(),struct.unpack_from('<QQQQQ',raw,728))))
 a.update(revision=rev,row=row,combinedPin=H(raw))
 return a
def base_bytes(raw):
 assert raw[:8]==b'KBBREDO1';n,w=struct.unpack_from('<II',raw,8);assert len(raw)==16+n+w
 return raw[16:16+n],raw[16+n:]
def snapshot_rows(raw):
 assert raw[:8]==b'KBP10DB!'and raw[8]==1
 pos=21;count=struct.unpack_from('<I',raw,17)[0];out={}
 for _ in range(count):
  k,n=struct.unpack_from('<HI',raw,pos);pos+=6
  key=raw[pos:pos+k];pos+=k;v=raw[pos:pos+n];pos+=n
  assert key not in out;out[key]=v
 assert pos==len(raw)-4
 return out
def physical_model(files):
 assert len(files)==72 and all(isinstance(v,bytes)for v in files.values())
 old=marker(files['reorg-generation-'+OLD]);new=marker(files['reorg-generation-'+NEW])
 assert old['combinedPin']==OLD and new['combinedPin']==NEW and old['stateManifest']==OLD_STATE and new['stateManifest']==NEW_STATE
 assert old['tip']==OLD_ID and new['tip']==NEW_ID and old['utxoRoot']==new['utxoRoot']==ROOT and old['sequenceRoot']==new['sequenceRoot']
 assert old['scopePin']==new['scopePin']==REORG and old['qualification']==new['qualification']==QUAL and old['previous']=='0'*64 and new['previous']==OLD
 assert old['highest']==new['highest']==233 and old['utxoRows']==new['utxoRows']==1164 and old['indexPin']!=new['indexPin'] and old['laneVersionBlock']!=new['laneVersionBlock']
 oldstate=files['state-manifest-'+OLD_STATE];newstate=files['state-manifest-'+NEW_STATE]
 assert len(oldstate)==len(newstate)==3136 and H(oldstate)==OLD_STATE and H(newstate)==NEW_STATE
 assert oldstate[160:3104]==newstate[160:3104] and newstate[128:160].hex()==OLD_STATE
 shards={};images=[]
 for i in range(64):
  off=160+i*46;obj=oldstate[off+10:off+42].hex();name='state-shard-'+obj;b=files[name];assert H(b)==obj
  im,w=base_bytes(b);assert len(w)==24
  shards[name]=fhash(b);images.append(H(im))
 assert len(shards)==64
 def gen(m):
  a={k:fhash(files[k])for k in ('state-manifest-'+m['stateManifest'],'reorg-forward-'+m['forwardObject'],'reorg-reverse-'+m['reverseObject'],'reorg-generation-'+m['combinedPin'])}
  for key in ('forward','reverse'):
   b,w=base_bytes(files['reorg-'+key+'-'+m[key+'Object']]);assert H(b)==m[key+'Base']and H(w)==m[key+'Wal']
   if m['revision']==0:assert H(b)==m[key+'Image']and len(w)==24
  return a
 old_map=shards|gen(old)|{'reorg-active.marker':fhash(files['reorg-generation-'+OLD])}
 new_map={k:fhash(v)for k,v in files.items()}|{'reorg-active.marker':fhash(files['reorg-generation-'+NEW])}
 stage=old_map|{k:new_map[k]for k in ('state-manifest-'+NEW_STATE,'reorg-forward-'+new['forwardObject'])}
 assert len(old_map)==69 and len(stage)==71 and len(new_map)==73
 b,_=base_bytes(files['reorg-forward-'+old['forwardObject']]);rows=snapshot_rows(b);assert len(rows)==235 and rows[b'\x16']==struct.pack('<Q',233)
 ids=[dict(index=i,hash=rows[b'\x14'+struct.pack('<Q',i)].hex())for i in range(234)]
 assert ids[-1]['hash']==OLD_ID
 b,_=base_bytes(files['reorg-reverse-'+old['reverseObject']]);r=snapshot_rows(b);assert len(r)==234
 for x in ids:assert r[b'\x15'+bytes.fromhex(x['hash'])]==struct.pack('<Q',x['index'])
 newids=ids[:-1]+[dict(index=233,hash=NEW_ID)]
 return old,new,old_map,new_map,stage,images,ids,newids
def oracle_model(a):
 # Final independent original-source helper (no native output oracle).
 pin(a.admission_oracle,'61b72f8abef5d72cb20cf7024505700c6ec26f7ab3acf4542fa8e85ff295a42b')
 O=load_module(a.oracle,a.oracle_sha,'independent_reorg_math')
 pin(a.body_oracle,'79bbfee32c0a1f3eb5c58a87dc0b96bb734b5d513cb1359e6ca7254cbe43cc71')
 f=O.source26(a.source,a.body_oracle,a.archive.read_bytes())
 reports,files=O.physical26(f)
 return physical_model(files)
def run(a):
 pin(a.binary,a.binary_sha);pin(a.archive,ARCHIVE)
 iso=load_module(a.source/'blood-port/peer-rust-reference-loopback/isolation.py','7e42261c62ceb410fa3be62a36c287272d7e2800713c859f29ba43b52b98a66c','isolated_reorg')
 assert os.getpid()==1
 isolate,check=iso.activate(a.outer)
 def packets():
  row=next(l.split(':')[1].split()for l in Path('/proc/net/dev').read_text().splitlines()[2:]if l.split(':')[0].strip()=='lo');return tuple(map(int,(row[0],row[1],row[8],row[9])))
 initial_packets=packets()
 old,new,old_map,new_map,stage,images,old_ids,new_ids=oracle_model(a)
 assert packets()==initial_packets;check()
 latest=tree(a.latest);older=tree(a.older);assert len(latest)==70 and len(older)==29
 assert latest==json.loads((a.source/'blood-port/tn10-unified-capture24-runtime/VERIFICATION.json').read_text())['files']
 roster=a.latest/'split/consumer/expanded24.roster';pin(roster,ROSTER)
 with tempfile.TemporaryDirectory(prefix='reorg-storage-qa-')as td:
  w=Path(td);home=w/'home';env=iso.isolated_env(home);dirs=[];checks=[];canonical={}
  def immutable():
   assert tree(a.latest)==latest and tree(a.older)==older and H(a.archive.read_bytes())==ARCHIVE and H(roster.read_bytes())==ROSTER and packets()==initial_packets;check()
  def fresh():
   d=Path(tempfile.mkdtemp(prefix='blood-archive-reorg-',dir='/tmp'));dirs.append(d);return d
  def clone(d):
   z=fresh()
   for f in d.iterdir():shutil.copyfile(f,z/f.name)
   return z
  def report(r,m,after):
   for k in ('row','revision','tip','common','utxoRoot','sequenceRoot','laneRoot','branchFlush','laneVersionBlock','indexPin','highest','score','utxoRows','combinedPin','previous','stateManifest','forwardObject','forwardBase','forwardWal','forwardImage','reverseObject','reverseBase','reverseWal','reverseImage'):assert r[k]==m[k],(k,r[k],m[k])
   assert r['highestId']==m['tip']and r['oldTipIndex']==(None if after else 233)and r['newTipIndex']==(233 if after else None)
   assert r['indexRows']==234 and r['forwardRows']==235 and r['reverseRows']==234 and r['stateImages']==images
   assert r['archivedStateDurable']and r['physicalSelectedIndexDurable']and not any(r[k]for k in ('physicalLaneTreeWritten','currentAuthorized','stateImportAllowed','synced'))
  def execute(name,mode,d,expected=None,deny=False,preflight=False):
   before=physical(d)
   cmd=[str(a.binary),'--offline-acquire',str(a.latest/'node'),str(roster),ROSTER,'offline-archive-reorg',SRC,str(a.archive),ARCHIVE,mode,str(d),'--archive-reorg-diagnostic-only']
   q=subprocess.run(cmd,capture_output=True,text=True,env=env,timeout=420);immutable()
   e=dict(case=name,mode=mode,exit=q.returncode)
   if deny:
    assert q.returncode==2 and not q.stdout,(name,q.returncode,q.stdout,q.stderr)
    assert physical(d)==before
    if not preflight:assert 'Exact separate archive reorg operation refused' in q.stderr,(name,q.stderr)
    else:assert 'Private archive reorg directory required' in q.stderr or 'Explicit separate private archive reorg directory required' in q.stderr
    e.update(refusal=q.stderr.strip(),unchanged=True);checks.append(e);print('PASS refusal',name,flush=True);return
   assert q.returncode==0,(name,q.stdout,q.stderr);r=json.loads(q.stdout)
   assert physical(d)==expected,(name,set(physical(d))^set(expected))
   assert r['event']=='offline-archive-reorg'and r['archiveDiskMode']==mode and r['sourcePin']==SRC and r['archiveFixturePin']==ARCHIVE
   assert r['generation']=='df5c3b9a607e034b99043092e793b56826d1d3fbacf7a3902f9cbfbabf06f33e'
   assert r['catalog']=='a63a0ebd085bc2a7b6f89b9bddc0aa7c6e2680e5362ace43f870e072498ad22c' and r['lifecycleDigest']=='35bb344ff11d80b882f48b6c284f1c566663ab843c9e2acafd6e36882759c495'
   assert r['archiveProfile']=='Custom450-Go-reference-skip-PoW'and r['qualification']['digest']==QUAL and r['reorg']['digest']==REORG and r['reorg']['oldAdmissionPin']==OLD_PROOF
   assert r['reorg']['oldOwnAdmissionChecked']and r['reorg']['newArchiveQualified']and not r['reorg']['physicalWriteAllowed']
   assert r['oldSelectedIndex']==old_ids and r['newSelectedIndex']==new_ids and r['netUtxoRemoved']==r['netUtxoAdded']==0
   assert not any(r[k]for k in ('currentHistoryAuthenticated','currentArchiveAdoptionAllowed','currentAdmissionAllowedByArchive','currentSignedInputsAuthenticated','stateWritten','stateImportAllowed','synced','publicNetworkStarted','physicalLaneTreeWritten','notificationDispatched'))
   plan=r['archiveDiskPlan'];assert plan['oldMarker']==OLD and plan['newMarker']==NEW and plan['oldStateManifest']==OLD_STATE and plan['newStateManifest']==NEW_STATE
   assert plan['stateShardsReused']==64 and plan['stateShardsChanged']==0 and plan['oldHighest']==plan['newHighest']==233 and plan['forwardRemove']==plan['forwardAdd']==plan['reverseRemove']==plan['reverseAdd']==1
   assert plan['oldForward']==old['forwardObject']and plan['newForward']==new['forwardObject']and plan['oldReverse']==old['reverseObject']and plan['newReverse']==new['reverseObject']
   after=mode in ('commit','reopen');report(r['archiveDiskReadback'],new if after else old,after)
   assert r['archiveOutpointReadbackChecks']==14
   if after:report(r['immutableOldSiblingReadback'],old,False);assert r['immutableOldSiblingOutpointChecks']==14
   else:assert r['immutableOldSiblingReadback'] is None
   if mode.startswith('reopen'):assert physical(d)==before
   e.update(combinedPin=r['archiveDiskReadback']['combinedPin'],stateManifest=r['archiveDiskReadback']['stateManifest'],tip=r['archiveDiskReadback']['tip'],root=r['archiveDiskReadback']['utxoRoot'],objects=len(expected),unchanged=before==expected)
   canonical[name]=r;checks.append(e);print('PASS',name,flush=True)
  try:
   target=fresh();execute('commit-with-no-combined-old-marker-refused','commit',target,deny=True)
   execute('initialize-exact-old-sibling-with-both-indexes','initialize',target,old_map)
   execute('idempotent-old-sibling-initialize','initialize',target,old_map)
   execute('stage-unchanged-state-manifest-and-forward-index-only','stage',target,stage)
   execute('cold-old-after-incomplete-index-staging','reopen-old',target,stage)
   execute('new-combined-state-does-not-recover-partial-stage','reopen',target,deny=True)
   # Corrupt exact staged new forward map; failure cannot switch the
   # combined pointer even though the UTXO root is unchanged.
   f=clone(target);forward='reorg-forward-'+new['forwardObject'];reverse='reorg-reverse-'+new['reverseObject']
   z=bytearray((f/forward).read_bytes());z[-1]^=1;(f/forward).write_bytes(z);fmap=physical(f)
   execute('commit-refuses-corrupt-unpublished-forward-map','commit',f,deny=True)
   execute('old-cold-after-corrupt-unpublished-map','reopen-old',f,fmap)
   execute('new-cold-refuses-unpublished-corrupt-map','reopen',f,deny=True)
   assert physical(target)==stage
   # Valid old reverse map at new object name is not the new selection.
   g=clone(target);(g/reverse).write_bytes((target/('reorg-reverse-'+old['reverseObject'])).read_bytes());gmap=physical(g)
   execute('commit-refuses-valid-foreign-unpublished-reverse-map','commit',g,deny=True)
   execute('old-cold-after-foreign-unpublished-reverse-map','reopen-old',g,gmap)
   assert physical(target)==stage
   execute('commit-exact-same-root-different-tip-and-maps','commit',target,new_map)
   execute('cold-new-and-immutable-old-exact-different-maps','reopen',target,new_map)
   execute('repeat-cold-new','reopen',target,new_map)
   execute('idempotent-commit-no-combined-pointer-or-object-change','commit',target,new_map)
   execute('old-current-query-after-new-commit-refuses','reopen-old',target,deny=True)
   execute('old-initializer-cannot-reactivate-old-sibling','initialize',target,deny=True)
   execute('stale-old-stage-cannot-repeat-after-new-commit','stage',target,deny=True)
   protected=physical(target);assert protected==new_map
   def badcopy(name,f,action,other=None):
    d=clone(target);p=d/f
    if action=='missing':p.unlink()
    elif action=='torn':p.write_bytes(p.read_bytes()[:-1])
    elif action=='byte':
     z=bytearray(p.read_bytes());z[len(z)//2]^=1;p.write_bytes(z)
    elif action=='foreign':p.write_bytes((target/other).read_bytes())
    elif action=='symlink':p.unlink();p.symlink_to(target/f)
    else:raise AssertionError(action)
    execute(name,'reopen',d,deny=True);assert physical(target)==protected
   oldgen='reorg-generation-'+OLD;newgen='reorg-generation-'+NEW
   olds='state-manifest-'+OLD_STATE;news='state-manifest-'+NEW_STATE
   oldfw='reorg-forward-'+old['forwardObject'];oldrv='reorg-reverse-'+old['reverseObject']
   shared=next(k for k in old_map if k.startswith('state-shard-'))
   failures=[
    ('missing-new-immutable-combined-marker',newgen,'missing',None),
    ('missing-old-immutable-combined-marker',oldgen,'missing',None),
    ('valid-old-combined-marker-at-new-name',newgen,'foreign',oldgen),
    ('same-root-old-state-manifest-at-child-name',news,'foreign',olds),
    ('missing-immutable-old-state-manifest',olds,'missing',None),
    ('missing-unchanged-shared-state-shard',shared,'missing',None),
    ('valid-old-forward-map-at-new-name',forward,'foreign',oldfw),
    ('valid-old-reverse-map-at-new-name',reverse,'foreign',oldrv),
    ('missing-immutable-old-forward-map',oldfw,'missing',None),
    ('missing-immutable-old-reverse-map',oldrv,'missing',None),
    ('torn-new-forward-WAL-object',forward,'torn',None),
    ('corrupt-new-reverse-WAL-object',reverse,'byte',None),
    ('nofollow-new-forward-map-symlink',forward,'symlink',None),
    ('nofollow-old-generation-marker-symlink',oldgen,'symlink',None),
    ('corrupt-combined-active-pointer','reorg-active.marker','byte',None),
    ('valid-old-active-pointer-same-root-refuses-new','reorg-active.marker','foreign',oldgen),
    ('nofollow-combined-active-pointer-symlink','reorg-active.marker','symlink',None),
   ]
   start=len(checks)
   with ThreadPoolExecutor(max_workers=a.workers)as pool:list(pool.map(lambda x:badcopy(*x),failures))
   order={f[0]:i for i,f in enumerate(failures)};checks[start:]=sorted(checks[start:],key=lambda x:order[x['case']])
   d=fresh();d.rmdir();d.symlink_to(target,target_is_directory=True);execute('nofollow-root-symlink','reopen',d,deny=True,preflight=True)
   d=clone(target);(d/'state-active.manifest').write_bytes((target/news).read_bytes());execute('separate-state-active-pointer-forbidden','reopen',d,deny=True)
   execute('final-exact-cold-new-and-old-after-all-refusals','reopen',target,new_map)
   immutable();assert physical(target)==protected and not [x for x in home.rglob('*')if x.is_file()]
   r=dict(scope='Original Custom450 archived sibling reorg, exact native physical same-root state/selected-index and single combined pointer cold recovery; no live authority',binarySha256=a.binary_sha,archiveSha256=ARCHIVE,oracleSha256=a.oracle_sha,qualificationPin=QUAL,reorgPin=REORG,oldAdmissionPin=OLD_PROOF,oldMarker=OLD,newMarker=NEW,oldStateManifest=OLD_STATE,newStateManifest=NEW_STATE,utxoRoot=ROOT,physicalOldFiles=old_map,physicalPartialFiles=stage,physicalNewFiles=new_map,currentSourcePin=SRC,originalCurrentFilesUnchanged=len(latest),originalOlderFilesUnchanged=len(older),networkPacketCountersUnchanged=True,currentAuthority=False,caseCount=len(checks),cases=checks,nativeReports=canonical)
   a.receipt.write_text(json.dumps(r,sort_keys=True,indent=2)+'\n')
   print('PASS',len(checks),'actual native archive reorg storage cases, same-root different-tip verified actual sealed copies, no current state or peers')
  finally:
   for d in reversed(dirs):
    if d.is_symlink():d.unlink()
    elif d.exists():shutil.rmtree(d)
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for n in ('binary','source','latest','older','archive','oracle','admission_oracle','body_oracle','receipt'):p.add_argument(n,type=Path)
 p.add_argument('--binary-sha',required=True);p.add_argument('--oracle-sha',required=True);p.add_argument('--outer',required=True);p.add_argument('--workers',type=int,default=1,choices=(1,2))
 run(p.parse_args())
