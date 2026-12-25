from pathlib import Path
import argparse,hashlib,json,os,shutil,subprocess,importlib.util,ast,types
from verify_independent_reorg_math import source26,physical26,H,sha,q,hx

def load(name,path,pin):
 assert sha(path.read_bytes())==pin;s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m

def tree(d):return {p.name:sha(p.read_bytes())for p in d.glob('node-*')if p.is_file()}

def run(a):
 P=a.source/'blood-port';iso=load('independent_reorg_isolation',P/'peer-rust-reference-loopback/isolation.py','7e42261c62ceb410fa3be62a36c287272d7e2800713c859f29ba43b52b98a66c');assert os.getpid()==1;isolation,check=iso.activate(a.outer)
 def packets():
  row=Path('/proc/net/dev').read_text().splitlines()[2].split(':')[1].split();return tuple(map(int,(row[0],row[1],row[8],row[9])))
 raw=a.archive.read_bytes();ap=sha(raw);r26=source26(a.source,a.oracle,raw);reorg=r26['reorg'];phys,files=physical26(r26);ar=r26['archive'];oldrows,newrows=r26['paths'];qrep=r26['qualification'];old_ad=r26['oldAdmission'];new_ad=r26['newAdmission'];plan=dict(scopePin=reorg['digest'],source=reorg['source'],qualification=reorg['qualification'],oldMarker=phys[0]['combined'],newMarker=phys[1]['combined'],oldStateManifest=phys[0]['manifest'],newStateManifest=phys[1]['manifest'],stateShardsReused=64,stateShardsChanged=0,oldForward=phys[0]['forward']['object'],newForward=phys[1]['forward']['object'],oldReverse=phys[0]['reverse']['object'],newReverse=phys[1]['reverse']['object'],forwardRemove=1,forwardAdd=1,reverseRemove=1,reverseAdd=1,oldHighest=233,newHighest=233,archiveOnly=True,currentAuthorized=False,stateImportAllowed=False)
 idx=lambda xs:[dict(index=i,hash=h.hex())for i,h in enumerate(xs)];utxoPin=sha(b''.join(map(ar['record'],sorted(r26['rows'],key=lambda r:hx(r['id'])+q(r['index'],4)))));assert utxoPin=='05343e1d3a90f0804bc7726c6042c16137df8aad8dc0304fbc6af1d27d733969'
 old_h=Path(__file__).resolve().parent.parent/'next-tn10-native-archive-admission/verify_independent_archive_admission.py';assert sha(old_h.read_bytes())=='c0116f43ff4f43790b50d38af42b9e607463e89241a4f38d70773d8290cefd80';n=ast.parse(old_h.read_text());r=next(x for x in n.body if isinstance(x,ast.FunctionDef) and x.name=='run');fs=[x for x in r.body if isinstance(x,ast.FunctionDef)and x.name in ('bits','wait')];g=dict(P=P,a=a,json=json,hx=hx,H=H,sha=sha,load=load);exec(compile(ast.Module(body=fs,type_ignores=[]),'pinned 25 read-only guard oracle','exec'),g);bits=g['bits'];wait=g['wait'];assert wait(a.latest)['unresolvedInputs']==102 and wait(a.older)['unresolvedInputs']==0
 a.work.mkdir();home=a.work/'home';home.mkdir();benv=iso.isolated_env(home);latest=tree(a.latest);older=tree(a.older);orig=json.loads((P/'tn10-unified-capture24-runtime/VERIFICATION.json').read_text())['files'];assert latest==orig and len(latest)==70 and len(older)==29
 markers={'node-sync-active':'2205bd07618caf830be10cc543ed11d53f7dd845b0e5bf108b6f83b479caee7a','node-catalog-active.manifest':'b9f9b5d1b6c87b9960d9999b0cd70faf648434aa97beaba98d949c5185a128f4','node-lifecycle':'a57f347556583743092537cdf40411551c622341025e61a34dab920b44800966','node-sync-intent':'6cf55263e0ca1f16804d41cbac610110984b2b7eefd3db2f0f0af7a0cfbd1618'};assert all(older[k]==v for k,v in markers.items())and all(latest[k]==v for k,v in older.items()if k not in markers)
 roster=a.latest/'split/consumer/expanded24.roster';rp=sha(roster.read_bytes());assert rp=='77c9dea3264201dfcaab2ca7532365b5a3dea0c1144906b496657d9ef4bad534';look='19c65ac72d3315d322f8900d7b04e527a4eabe5e582981f5b0e73e1c575a37e2';initial=packets();cases=[];mixed=a.work/'mixed-state';mixed.mkdir()
 for p in a.latest.glob('node-*'):
  if p.is_file():shutil.copy2(p,mixed/p.name)
 assert tree(mixed)==latest;(mixed/'node-sync-active').write_bytes((a.older/'node-sync-active').read_bytes());expected={a.latest:latest,a.older:older,mixed:tree(mixed)}
 def unchanged():
  assert all(tree(v)==w for v,w in expected.items()) and sha(roster.read_bytes())==rp and a.archive.read_bytes()==raw and packets()==initial;check();assert not [p for p in home.rglob('*')if p.is_file()]
 def call(name,state=a.latest,*,alt=None,pin=None,rp_override=None,look_override=None,tail=(),ok=True,expected_error=None,file_override=None):
  path=a.archive;content=raw if alt is None else alt
  if alt is not None:path=a.work/(name+'.bin');path.write_bytes(alt)
  if file_override is not None:path=file_override
  arpin=pin if pin is not None else sha(content);argv=[a.node,'--offline-acquire',state/'node',roster,rp_override or rp,'offline-archive-reorg',look_override or look,path,arpin,*tail];pkt=packets();p=subprocess.run(list(map(str,argv)),cwd=state,env=benv,stdin=subprocess.DEVNULL,capture_output=True,text=True,timeout=240);assert packets()==pkt;unchanged()
  if not ok:
   assert p.returncode==2 and not p.stdout.strip() and p.stderr,(name,p.returncode,p.stdout,p.stderr)
   if expected_error:assert expected_error in p.stderr,(name,p.stderr)
   cases.append(dict(name=name,exit=2,stderr=p.stderr.strip(),fixturePin=arpin,contentSha256=sha(content)));print('PASS',name,'refused',flush=True);return None
  assert p.returncode==0,(name,p.returncode,p.stdout,p.stderr);r=json.loads(p.stdout);assert r['event']=='offline-archive-reorg' and r['network']=='kaspa-testnet-10' and r['archiveProfile']=='Custom450-Go-reference-skip-PoW' and r['archiveFixturePin']==ap
  for k,v in bits(state).items():assert r[k]==v,(name,k,r[k],v)
  assert r['oldArchiveAdmission']==old_ad and r['newArchiveAdmission']==new_ad and r['qualification']==qrep,(name,'old/new admission or qualification');assert r['reorg']==reorg,(name,'exact reorg including selected state and notification');assert r['oldSelectedIndex']==idx(oldrows) and r['newSelectedIndex']==idx(newrows) and r['sharedSortedUtxoPin']==utxoPin and r['netUtxoRemoved']==r['netUtxoAdded']==0;assert r['archiveDiskPlan']==plan,(name,'private physical plan')
  assert all(r[k] is True for k in ('sameRootDifferentTipRefused','wrongIndexRefused','wrongLaneVersionRefused','wrongOldAdmissionRefused','currentReorgRefused','postTransferAuthorityRechecked'));assert r['currentWait']==wait(state) and r['candidateRow']==(18 if state==a.older else 23) and r['currentBlocker']=='NeedCompletePeerProof'
  assert all(r[k] is False for k in ('currentHistoryAuthenticated','currentArchiveAdoptionAllowed','currentAdmissionAllowedByArchive','currentSignedInputsAuthenticated','notificationDispatched','archivePhysicalWriteRequested','archivedStateDurable','physicalSelectedIndexDurable','physicalLaneTreeWritten','stateWritten','currentAdmissionAllowed','currentCompleteAllowed','stateImportAllowed','publicNetworkStarted','synced'));assert r['archiveDiskMode']=='review' and r['archiveDiskReadback'] is None and r['immutableOldSiblingReadback'] is None and r['archiveOutpointReadbackChecks']==r['immutableOldSiblingOutpointChecks']==0
  cases.append(dict(name=name,exit=0,independentSource=True,independentReorg=True,independentPhysicalPlan=True,independentCurrentWait=True,receipt=r));print('PASS',name,'archive-only',flush=True);return r
 first=call('exact-original-old692-new691');assert first==call('fresh-byte-identical-replay')
 old=call('coherent-older-current-observation-still-historic-reorg',a.older);assert old['reorg']==first['reorg'] and old['archiveDiskPlan']==first['archiveDiskPlan'] and old['generation']!=first['generation'] and old['currentWait']['unresolvedInputs']==0
 def flip(i):v=bytearray(raw);v[i]^=1;return bytes(v)
 p=len(ar['wire'])+4+8+2;hoff=[]
 for _ in range(693):n=int.from_bytes(raw[p:p+4],'little');hoff.append((p,p+n+4));p+=4+n
 assert int.from_bytes(raw[p:p+2],'little')==2;p+=2;toff=[]
 for _ in range(2):n=int.from_bytes(raw[p:p+4],'little');toff.append((p,p+n+4));p+=4+n
 assert p==len(ar['wire'])+4+371256
 hs,he=hoff[692];ns,ne=hoff[691];ts,te=toff[1];oldslot=raw[ts+4:te];oldnew_ar=new_ad['own'][1]['canonicalPin'];newtx=ar['full'](ar['rawBlocks'][691]['transactions'][1]);assert sha(newtx)==oldnew_ar and oldslot!=newtx
 alts=[('old-sibling-header-native-bytes-substituted-new',raw[:hs]+raw[ns:ne]+raw[he:]),('selected-tip-roster-order-swapped',raw[:ns]+raw[hs:he]+raw[ns:ne]+raw[he:]),('old-own-body-substituted-new',raw[:ts]+q(len(newtx),4)+newtx+raw[te:]),('old-own-signature-byte-changed',flip(ts+4+60)),('old-sibling-declared-root-or-header-byte-changed',flip(hs+10)),('qualification-lane-proof-changed',flip(len(raw)-20)),('qualification-body-partial',raw[:te-1]),('extra-tail',raw+b'\0'),('base-parent-utxo-value-mutated',flip(10+sum(map(len,ar['blockwire'].values()))+4+36))]
 for name,x in alts:
  assert x!=raw;call(name+'-rehashed',alt=x,ok=False,expected_error='Exact historical archive fixture pin refused');call(name+'-original-pin',alt=x,pin=ap,ok=False,expected_error='Exact historical archive bytes refused')
 call('wrong-independent-fixture-pin',pin='01'*32,ok=False,expected_error='Exact historical archive fixture pin refused');call('malformed-fixture-pin',pin='z'*64,ok=False,expected_error='Invalid historical fixture pin');call('missing-archive',file_override=a.work/'absent',ok=False,expected_error='Exact historical archive bytes refused');call('wrong-roster',rp_override='02'*32,ok=False);call('wrong-lookahead',look_override='03'*32,ok=False);call('mixed-generation-active-pointer-rolled-back',mixed,ok=False)
 call('unknown-mode',tail=('unknown','/tmp/blood-archive-reorg-independent','--archive-reorg-diagnostic-only'),ok=False,expected_error='Explicit separate private archive reorg directory required');call('missing-explicit-storage-consent',tail=('initialize','/tmp/blood-archive-reorg-independent','--not-approved'),ok=False,expected_error='Explicit separate private archive reorg directory required');call('attempt-current-store-path',tail=('initialize',a.latest,'--archive-reorg-diagnostic-only'),ok=False,expected_error='Explicit separate private archive reorg directory required');call('attempt-25-archive-directory-prefix',tail=('initialize','/tmp/blood-archive-admission-independent','--archive-reorg-diagnostic-only'),ok=False,expected_error='Explicit separate private archive reorg directory required')
 unchanged();assert sum(x['exit']==0 for x in cases)==3;rec=dict(scope='Native26 archive-only sibling692→691 equal committed state and distinct chain transition, exact public source and independent physical/logical receipts; no current consensus, network or write',nativeSha256=sha(a.node.read_bytes()),isolation=isolation,noPublicConnections=True,archiveFixturePin=ap,oldOwnProof=r26['oldOwnProof'],independentReorg=reorg,independentOldAdmission=old_ad,independentNewAdmission=new_ad,independentQualification=qrep,independentSelectedRows=r26['selectedRows'],independentBranchNodes=r26['branchNodes'],independentPhysical=phys,independentImmutablePhysicalFiles={k:dict(sha256=sha(v),bytes=len(v))for k,v in files.items()},originalLatestFilesUnchanged=latest,originalOlderFilesUnchanged=older,mixedCopyUnchanged=tree(mixed),caseCount=len(cases),allPassed=True,cases=cases);a.receipt.write_text(json.dumps(rec,indent=2,sort_keys=True)+'\n');print('PASS all',len(cases),sha(a.receipt.read_bytes()),flush=True)

if __name__=='__main__':
 p=argparse.ArgumentParser()
 for n in ('node','source','latest','older','work','receipt','archive'):p.add_argument(n,type=Path)
 p.add_argument('--outer',required=True);p.add_argument('--oracle',required=True,type=Path);run(p.parse_args())
