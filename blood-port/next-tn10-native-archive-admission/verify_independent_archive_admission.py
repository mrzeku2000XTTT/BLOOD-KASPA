from pathlib import Path
import argparse,hashlib,json,os,shutil,subprocess,importlib.util,time
from verify_independent_archive_math import fixture,admission,physical,qualification,sha,H,q,hx
def load(name,path,pin):
 assert sha(path.read_bytes())==pin;s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def tree(d):return {p.name:sha(p.read_bytes())for p in d.glob('node-*')if p.is_file()}
def run(a):
 P=a.source/'blood-port';iso=load('independent_archive_isolation',P/'peer-rust-reference-loopback/isolation.py','7e42261c62ceb410fa3be62a36c287272d7e2800713c859f29ba43b52b98a66c');assert os.getpid()==1;isolation,check=iso.activate(a.outer)
 def packets():
  row=Path('/proc/net/dev').read_text().splitlines()[2].split(':')[1].split();return tuple(map(int,(row[0],row[1],row[8],row[9])))
 archive=fixture(a.source,a.oracle);raw=a.archive.read_bytes();ap=sha(raw);qr=qualification(archive,a.source,raw);ar=admission(archive);phys,files=physical(archive)
 key=lambda r:hx(r['id'])+q(r['index'],4)
 def rows(rs):return [dict(id=r['id'],index=r['index'],value=r['value'],scriptVersion=r['version'],script=r['script'],daaScore=r['daa'],coinbase=bool(r['coinbase']),covenantId=None)for r in sorted(rs,key=key)]
 def sorted_pin(rs):return sha(b''.join(map(archive['record'],sorted(rs,key=key))))
 dr=dict(parentSortedPin=sorted_pin(archive['seed']),childSortedPin=sorted_pin(archive['childRows']),removed=rows(archive['removed']),added=rows(archive['added']));assert dr['parentSortedPin']=='2be9ad0129bfde4c7f686d97a0702d0552d54c5ae4fce472ffbc0a8bbe65dbb1' and dr['childSortedPin']=='05343e1d3a90f0804bc7726c6042c16137df8aad8dc0304fbc6af1d27d733969' and len(dr['removed'])==4 and len(dr['added'])==10
 scope=dict(parentId=qr['parentId'],childId=qr['childId'],parentRoot=qr['parentRoot'],childRoot=qr['childRoot'],parentSequence=qr['parentSequence'],childSequence=qr['childSequence'],parentRows=1158,childRows=1164,sourcePin=qr['sourcePin'],evidencePin=phys[0]['proofPin'],qualificationPin=qr['digest'],parentManifest=phys[0]['manifest'],archiveQualified=True,currentAuthorized=False,liveStoreAllowed=False)
 a.work.mkdir();home=a.work/'home';home.mkdir();benv=iso.isolated_env(home);latest=tree(a.latest);older=tree(a.older);orig=json.loads((P/'tn10-unified-capture24-runtime/VERIFICATION.json').read_text())['files'];assert latest==orig and len(latest)==70 and len(older)==29
 markers={'node-sync-active':'2205bd07618caf830be10cc543ed11d53f7dd845b0e5bf108b6f83b479caee7a','node-catalog-active.manifest':'b9f9b5d1b6c87b9960d9999b0cd70faf648434aa97beaba98d949c5185a128f4','node-lifecycle':'a57f347556583743092537cdf40411551c622341025e61a34dab920b44800966','node-sync-intent':'6cf55263e0ca1f16804d41cbac610110984b2b7eefd3db2f0f0af7a0cfbd1618'};assert all(older[k]==v for k,v in markers.items())and all(latest[k]==v for k,v in older.items()if k not in markers)
 roster=a.latest/'split/consumer/expanded24.roster';rp=sha(roster.read_bytes());assert rp=='77c9dea3264201dfcaab2ca7532365b5a3dea0c1144906b496657d9ef4bad534';look='19c65ac72d3315d322f8900d7b04e527a4eabe5e582981f5b0e73e1c575a37e2'
 def bits(state):
  raw=(state/'node-lifecycle').read_bytes();assert len(raw)==388 and raw[:8]==b'KBNODE01' and H(raw[:356])==raw[356:] and raw[187:219]==(state/'node-sync-active').read_bytes()[8:40] and H((state/'node-catalog-active.manifest').read_bytes())==raw[219:251];return dict(generation=raw[187:219].hex(),catalog=raw[219:251].hex(),sourcePin=raw[251:283].hex(),lifecycleDigest=sha(raw))
 def wait(state):
  p=P/'tn10-transaction-evidence/public-body-source.json';body=json.loads(p.read_text());b=load('independent_wait_body',a.oracle,'79bbfee32c0a1f3eb5c58a87dc0b96bb734b5d513cb1359e6ca7254cbe43cc71');bs={x['id']:x for x in body['exact_bodies']};data=(state/'node-catalog-active.manifest').read_bytes();source=bits(state)['sourcePin'];n=int.from_bytes(data[201:203],'little');assert data[:8]==b'KBCAT001' and len(data)==235+n*113 and H(data[:-32])==data[-32:];ans=None
  for j in range(n):
   x=data[203+j*113:203+(j+1)*113]
   if x[32]!=2 or x[33:65].hex()!=source:continue
   obj=(state/('node-catalog-candidate-'+x[77:109].hex())).read_bytes();assert H(obj)==x[77:109] and obj[0:8]==b'KBCAND01' and obj[53:85]==x[:32];header=obj[95:95+int.from_bytes(obj[85:89],'little')];off=10
   for i in range(int.from_bytes(header[2:10],'little')):off+=8+32*int.from_bytes(header[off:off+8],'little')
   id=x[:32].hex();p=95+len(header);n_tx=int.from_bytes(obj[89:91],'little');tx=[]
   for i in range(n_tx):n_bytes=int.from_bytes(obj[p:p+4],'little');p+=4;tx.append(obj[p:p+n_bytes]);p+=n_bytes
   assert tx==list(map(hx,bs[id]['preimages'])) and p+32==len(obj);count=sum(len(b.parse_tx(t)[1])for t in tx);ans=dict(blockId=id,declaredRoot=header[off+64:off+96].hex(),unresolvedInputs=count,archiveTransactionQualified=False,currentAuthorized=False)
   if count:break
  assert ans is not None;return ans
 assert wait(a.latest)['unresolvedInputs']==102 and wait(a.older)['unresolvedInputs']==0
 cases=[];initial=packets();mixed=a.work/'mixed-state';mixed.mkdir()
 for p in a.latest.glob('node-*'):
  if p.is_file():shutil.copy2(p,mixed/p.name)
 assert tree(mixed)==latest;(mixed/'node-sync-active').write_bytes((a.older/'node-sync-active').read_bytes());expected={a.latest:latest,a.older:older,mixed:tree(mixed)}
 def unchanged():
  assert all(tree(v)==w for v,w in expected.items()) and sha(roster.read_bytes())==rp and a.archive.read_bytes()==raw and packets()==initial;check();assert not [p for p in home.rglob('*')if p.is_file()]
 def call(name,state=a.latest,*,alt=None,pin=None,rp_override=None,look_override=None,tail=(),ok=True,expected_error=None,file_override=None):
  path=a.archive;content=raw if alt is None else alt
  if alt is not None:path=a.work/(name+'.bin');path.write_bytes(alt)
  if file_override is not None:path=file_override
  arpin=pin if pin is not None else sha(content)
  argv=[a.node,'--offline-acquire',state/'node',roster,rp_override or rp,'offline-archive-admission',look_override or look,path,arpin,*tail]
  pkt=packets();p=subprocess.run(list(map(str,argv)),cwd=state,env=benv,stdin=subprocess.DEVNULL,capture_output=True,text=True,timeout=200);assert packets()==pkt;unchanged()
  if not ok:
   assert p.returncode==2 and not p.stdout.strip() and p.stderr,(name,p.returncode,p.stdout,p.stderr)
   if expected_error:assert expected_error in p.stderr,(name,p.stderr)
   cases.append(dict(name=name,exit=2,stderr=p.stderr.strip(),fixturePin=arpin,contentSha256=sha(content)));print('PASS',name,'refused',flush=True);return None
  assert p.returncode==0,(name,p.returncode,p.stdout,p.stderr);r=json.loads(p.stdout)
  assert r['event']=='offline-archive-admission' and r['network']=='kaspa-testnet-10' and r['archiveProfile']=='Custom450-Go-reference-skip-PoW' and r['archiveFixturePin']==ap and r['archiveQualificationSuffixPin']==qr['sourcePin']
  for k,v in bits(state).items():assert r[k]==v,(name,k,r[k],v)
  assert r['archiveAdmission']==ar,(name,'ordered acceptance/fees');assert r['qualification']==qr,(name,'qualification');assert r['derivedUtxoDiff']==dr,(name,'14 exact delta rows');assert r['archiveScope']==scope,(name,'archive scope');assert r['currentWait']==wait(state),(name,'currentWait')
  old=state==a.older;assert r['candidateRow']==(18 if old else 23) and r['candidateReviewPin']==('40825f9c8d0298f81d86f5364a0eebcc58dfb5452254a6fbdaf2bfdb39074e7e' if old else 'd1f07f478ad99b2df2b6ca3e9c7051714b7eaab53ba7056cee5e45079222d81a') and r['target']=='85a984379007c8469fdaf5eade18e4dfd81cccc3555066bd7a3eadce7e5e2521' and r['candidateBodyDigest']=='50bf0940b4ef9a90b88e6465994400ed512682257140d11dc8ba4fba1dc79473' and r['localGenesis']=='f896a3034873be1739fc4359236899fd3d65d2bc94f9780df0d0da3eb1cc4370' and r['currentBlocker']=='NeedCompletePeerProof' and r['directParents']==r['missingAuthenticatedOrphanParents']==['8921b1441f78465bfb500c5a9c189835b2474005f1257e188ca0170950368479']
  assert r['candidateIsolatedBodyPresent'] and r['orphanParentPreflightBlocked'] and r['currentMissingBodyQueryRefused'] and r['postTransferAuthorityRechecked'] and r['currentMissingBodyCount'] is None and r['orphanRevalidationResults'] is None
  deny=('currentMissingBodyIndexAuthenticated','orphanExecutorAvailable','orphanRevalidationAttempted','orphanQueueAuthority','currentCompleteAllowed','currentAdmissionAllowed','stateImportAllowed','stateWritten','publicNetworkStarted','synced','archivePhysicalWriteRequested','archivedStateDurable','currentHistoryAuthenticated','currentArchiveAdoptionAllowed','currentAdmissionAllowedByArchive','currentSignedInputsAuthenticated');assert all(r[k] is False for k in deny)
  assert r['archiveDiskMode']=='review' and all(r[k] is None for k in ('archiveDiskReadback','archivePlan','immutableParentReadback')) and r['archiveOutpointReadbackChecks']==r['immutableParentOutpointChecks']==0
  cases.append(dict(name=name,exit=0,independentAcceptance=True,independentDelta=True,independentArchiveQualificationReceipt=True,independentCurrentWait=True,receipt=r));print('PASS',name,'archive-only',flush=True);return r
 latest_review=call('exact-current-observation-vs-historical-qualified-archive');assert call('fresh-repeat-exact-report')==latest_review
 old_review=call('older-coherent-source-still-no-current-authority',a.older);assert old_review['generation']!=latest_review['generation'] and old_review['archiveScope']==latest_review['archiveScope'] and old_review['currentWait']['unresolvedInputs']==0
 def flip(i):v=bytearray(raw);v[i]^=1;return bytes(v)
 base=archive['wire'];p=10;first_len=len(archive['blockwire'][688]);second_len=len(archive['blockwire'][690]);p_seed=10+sum(map(len,archive['blockwire'].values()))+4
 hlen=int.from_bytes(raw[12:16],'little');txpos=16+hlen+2+4
 cases_before=len(cases)
 for name,x in [('wrong-base-magic',flip(0)),('wrong-base-count',flip(8)),('wrong-historical-header',flip(16)),('changed-historical-canonical-tx',flip(txpos)),('changed-parent-utxo-value',flip(p_seed+36)),('reordered-accepted-source-blocks',raw[:p]+raw[p+first_len:p+first_len+second_len]+raw[p:p+first_len]+raw[p+first_len+second_len:]),('reordered-seed-source-records',raw[:p_seed]+archive['record'](archive['seed'][1])+archive['record'](archive['seed'][0])+raw[p_seed+len(archive['record'](archive['seed'][0]))+len(archive['record'](archive['seed'][1])):]),('wrong-qualification-suffix-size',flip(len(base))),('wrong-qualification-magic',flip(len(base)+4)),('wrong-qualification-header-roster-count',flip(len(base)+12)),('changed-qualification-first-header',flip(len(base)+18)),('changed-qualification-branch-smt-proof',flip(len(raw)-1)),('partial-qualification',raw[:-1]),('extra-tail',raw+b'\0')]:
  assert x!=raw;call(name+'-rehashed',alt=x,ok=False,expected_error='Exact historical archive fixture pin refused')
  if name in ('changed-historical-canonical-tx','changed-parent-utxo-value','changed-qualification-branch-smt-proof','partial-qualification','extra-tail'):call(name+'-old-original-pin',alt=x,pin=ap,ok=False,expected_error='Exact historical archive bytes refused')
 call('wrong-independent-fixture-pin',pin='01'*32,ok=False,expected_error='Exact historical archive fixture pin refused');call('malformed-fixture-pin',pin='z'*64,ok=False,expected_error='Invalid historical fixture pin');call('missing-archive',file_override=a.work/'absent',ok=False,expected_error='Exact historical archive bytes refused');call('wrong-roster',rp_override='02'*32,ok=False);call('wrong-lookahead',look_override='03'*32,ok=False);call('mixed-generation-only-active-pointer-rolled-back',mixed,ok=False)
 call('unknown-mode',tail=('unknown','/tmp/blood-archive-admission-independent','--archive-diagnostic-only'),ok=False,expected_error='Explicit separate private archive directory required');call('missing-explicit-storage-consent',tail=('initialize','/tmp/blood-archive-admission-independent','--not-approved'),ok=False,expected_error='Explicit separate private archive directory required');call('attempt-current-store-path',tail=('initialize',a.latest,'--archive-diagnostic-only'),ok=False,expected_error='Explicit separate private archive directory required')
 unchanged();assert len(cases)>cases_before and sum(x['exit']==0 for x in cases)==3
 rec=dict(scope='Native read-only archive-only Custom450 skip-PoW admission versus independent source-verified actual current TN10 observations; no current consensus promotion, state write, network, keys or signing',nativeSha256=sha(a.node.read_bytes()),isolation=isolation,noPublicConnections=True,archiveFixturePin=ap,independentArchiveSource=archive['summary'],independentQualification=qr,independentDiff=dr,independentPhysical=[dict(r)for r in phys],independentImmutablePhysicalFiles={k:dict(sha256=sha(v),bytes=len(v))for k,v in files.items()},originalLatestFilesUnchanged=latest,originalOlderFilesUnchanged=older,mixedCopyUnchanged=tree(mixed),caseCount=len(cases),allPassed=True,cases=cases);a.receipt.write_text(json.dumps(rec,indent=2,sort_keys=True)+'\n');print('PASS all',len(cases),sha(a.receipt.read_bytes()),flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for n in ('node','source','latest','older','work','receipt','archive'):p.add_argument(n,type=Path)
 p.add_argument('--outer',required=True);p.add_argument('--oracle',required=True,type=Path);run(p.parse_args())
