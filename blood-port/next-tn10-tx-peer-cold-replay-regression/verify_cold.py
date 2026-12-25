#!/usr/bin/env python3
"""Adversarial actual native current-scope cold replay of the separate
atomic peer diagnostic pair. No public interfaces/routes or state writes.
Independent profile owns source-derived math; this audit checks actual
Store bytes and cold refusal, including coherent same-source generations."""
import argparse,ast,hashlib,importlib.util,json,os,shutil,struct,subprocess,tempfile,zlib
from pathlib import Path
H=lambda b:hashlib.sha256(b).digest()
sha=lambda b:H(b).hex()
hx=bytes.fromhex
le=lambda n,w=8:int(n).to_bytes(w,'little')
opt=lambda x:b'\0' if x is None else b'\1'+hx(x)
SRC='19c65ac72d3315d322f8900d7b04e527a4eabe5e582981f5b0e73e1c575a37e2'
ARCHIVE='3d846695437171c8d295d356b7a6ecc053344804fa7dd967dfd409e703f004d1'
ROSTER='77c9dea3264201dfcaab2ca7532365b5a3dea0c1144906b496657d9ef4bad534'
PREVIOUS='7827971c07b0fa5fef5a8d38645226dbfb9b9e352c9b3f43cb510a4d09e39db2'
def tree(p):return {x.name:sha(x.read_bytes())for x in p.glob('node-*')if x.is_file()}
def pairtree(p):
 out={}
 for x in p.iterdir():
  if x.is_symlink():out[x.name]={'link':x.readlink().name}
  elif x.is_file():out[x.name]=sha(x.read_bytes())
  elif x.is_dir():out[x.name]={'kind':'directory'}
 return out
def pin(path,d):
 b=path.read_bytes();assert sha(b)==d,path.name;return b
def alt_bundle(src,raw):
 # Preserve exact candidate/producer/outcome suffix. Second owner now
 # announces/requests exact known A-like x instead of synthetic m and
 # returns that original actual witness; no invented transaction bytes.
 assert raw[:8]==b'KBNMPR01';pos=8
 def take():
  nonlocal pos
  n=int.from_bytes(raw[pos:pos+4],'little');pos+=4;b=raw[pos:pos+n];pos+=n;return b
 f=take();s=take();suffix=raw[pos:]
 def frames(b):
  assert b[:8]==b'KBNTXR01';n=int.from_bytes(b[8:10],'little');p=10;r=[]
  for i in range(n):
   d,ln=struct.unpack_from('<BI',b,p);p+=5;r.append((d,b[p:p+ln]));p+=ln
  assert p==len(b);return r
 def pack(r):return b'KBNTXR01'+le(len(r),2)+b''.join(bytes([d])+le(len(x),4)+x for d,x in r)
 a=frames(f);b=frames(s);assert len(a)==len(b)==8
 sdata=pin(src/'blood-port/tn10-transaction-evidence/public-body-source.json','14ee3f2d5d64ebdab0d2a10c1ffc2b38e3eadcb6f1ed9f41e0c1b26e63cf3801')
 rows={j['row']:j for j in json.loads(sdata)['exact_bodies']};x=hx(rows[21]['transaction_ids'][2]);m=H(b'BLOOD-TN10-independent-revalidation-reported-id-m')
 assert a[0][1].count(x)==1 and a[1][1].count(x)==1 and b[0][1].count(m)==1 and b[1][1].count(m)==1 and b[6][1].count(m)==1
 for j in (0,1):b[j]=(b[j][0],b[j][1].replace(m,x))
 b[6]=(1,a[2][1]);new=pack(b)
 return b'KBNMPR01'+le(len(f),4)+f+le(len(new),4)+new+suffix,m.hex(),x.hex()
def codec(src):
 p=src/'blood-port/next-tn10-ibd-batch-staging/verify_archive.py';b=pin(p,'669cccc0ae0082ccb9e06bd77cf3fd42e3143c1f8a1435d31d757bd354fa5c7f')
 ns=[x for x in ast.parse(b).body if isinstance(x,ast.FunctionDef)and x.name in ('h','le','crc','row','snapshot','wal_header','frame')]
 o={'hashlib':hashlib,'zlib':zlib};exec(compile(ast.Module(body=ns,type_ignores=[]),'independent physical store codec','exec'),o);return o
def outer_bytes(r,C):
 d=b'KBTXPPR1'+b''.join(hx(r[k])for k in ('scope','lifeScope','lifeBase','lifeWal','lifeImage'))+hx(r['first']['pin'])+hx(r['second']['pin'])+le(len(r['missing']))
 for m in r['missing']:
  d+=hx(m['id'])+bytes([dict(NotAnnouncedBySecond=1,AnnouncedNotRequested=2,ReturnedBySecond=3,NotFoundBySecond=4)[m['state']]])+opt(m['secondFullHash'])+opt(m['secondCanonicalPin'])
 assert sha(d)==r['pairPin']
 def row(phase):return [(b'\x1c\x01',b'KBTXPST1'+bytes([phase])+hx(r['pairPin'])+d)]
 b=C['snapshot'](row(0),0);w=C['wal_header'](b,0)+C['frame'](row(0),row(1),0);im=C['snapshot'](row(1),1)
 assert sha(b)==r['basePin'] and sha(w)==r['walPin'] and sha(im)==r['imagePin']
 return b,w,im
def run(a):
 assert sha(a.binary.read_bytes())==a.binary_sha
 iso_src=a.source/'blood-port/peer-rust-reference-loopback/isolation.py';pin(iso_src,'7e42261c62ceb410fa3be62a36c287272d7e2800713c859f29ba43b52b98a66c')
 spec=importlib.util.spec_from_file_location('isolated_diagnostic',iso_src);iso=importlib.util.module_from_spec(spec);spec.loader.exec_module(iso)
 assert os.getpid()==1
 isolation,check=iso.activate(a.outer)
 def packets():
  row=next(l.split(':')[1].split()for l in Path('/proc/net/dev').read_text().splitlines()[2:]if l.split(':')[0].strip()=='lo');return tuple(map(int,(row[0],row[1],row[8],row[9])))
 initial_packets=packets()
 C=codec(a.source)
 latest=tree(a.latest);older=tree(a.older);A=tree(a.augmented_a);B=tree(a.augmented_b)
 assert len(latest)==70 and len(older)==29 and len(A)==len(B)==76
 baseline=json.loads((a.source/'blood-port/tn10-unified-capture24-runtime/VERIFICATION.json').read_text())['files'];assert latest==baseline
 prior=json.loads(pin(a.prior_receipt,PREVIOUS))
 assert prior['allPassed'] and not prior['currentAuthority'] and not prior['realOrphanPoolWritten']
 def scope(p,files):
  return dict(generation=(p/'node-sync-active').read_bytes()[8:40].hex(),catalog=files['node-catalog-active.manifest'],lifecycleDigest=files['node-lifecycle'])
 scopes={}
 for k,p,files in [('latest',a.latest,latest),('older',a.older,older),('augmentedA',a.augmented_a,A),('augmentedB',a.augmented_b,B)]:
  scopes[k]=scope(p,files)
 assert scopes['latest']==dict(generation='df5c3b9a607e034b99043092e793b56826d1d3fbacf7a3902f9cbfbabf06f33e',catalog='a63a0ebd085bc2a7b6f89b9bddc0aa7c6e2680e5362ace43f870e072498ad22c',lifecycleDigest='35bb344ff11d80b882f48b6c284f1c566663ab843c9e2acafd6e36882759c495')
 for k in ('augmentedA','augmentedB'):
  q=prior[k];assert q['source']==SRC and q['rev']==9 and scopes[k]==dict(generation=q['gen'],catalog=q['cat'],lifecycleDigest=q['life'])
 assert len({x['generation']for x in scopes.values()})==4
 roster=a.latest/'split/consumer/expanded24.roster';pin(roster,ROSTER);pin(a.archive,ARCHIVE)
 original=pin(a.bundle,a.bundle_sha);alternate,m,x=alt_bundle(a.source,original);assert sha(alternate)=='bb86f599b689f85e896106f2f01a0fa69aa99a1c860955b5056b5fcc1ba83900' and sha(alternate)!=a.bundle_sha
 with tempfile.TemporaryDirectory(prefix='tx-peer-cold-qa-')as td:
  w=Path(td);home=w/'home';env=iso.isolated_env(home)
  alt=w/'alternate-bundle.bin';alt.write_bytes(alternate)
  # Mixed scope marker only in private disposable state copy, not any
  # actual original or previously verified coherent augmented dossier.
  mix=w/'mixed';mix.mkdir()
  for f in a.latest.glob('node-*'):
   if f.is_file():shutil.copyfile(f,mix/f.name)
  (mix/'node-sync-active').write_bytes((a.augmented_a/'node-sync-active').read_bytes())
  M=tree(mix);assert M!=latest
  contexts={a.latest:latest,a.older:older,a.augmented_a:A,a.augmented_b:B,mix:M}
  pair_dirs=[];checks=[];proofs={};protected_pairs={}
  def immutable():
   assert all(tree(p)==f for p,f in contexts.items())
   assert all(pairtree(p)==f for p,f in protected_pairs.items())
   assert sha(roster.read_bytes())==ROSTER and sha(a.archive.read_bytes())==ARCHIVE and sha(a.bundle.read_bytes())==a.bundle_sha and sha(alt.read_bytes())==sha(alternate)
   assert packets()==initial_packets
   check()
  def fresh():
   p=Path(tempfile.mkdtemp(prefix='blood-tx-peer-',dir='/tmp'));pair_dirs.append(p);return p
  def copy_pair(orig):
   p=fresh()
   for f in orig.iterdir():shutil.copyfile(f,p/f.name)
   return p
  def run_case(name,ctx,owners,bundle,mode,pair,deny=False,earlier=None,allow_preflight=False,do_not_check_path=False):
   bsha=sha(bundle.read_bytes());before=pairtree(pair) if pair is not None and pair.is_dir() and not pair.is_symlink()else {}
   args=[str(a.binary),'--offline-acquire',str(ctx/'node'),str(roster),ROSTER,'offline-tx-mempool-review',SRC,str(owners[0]),str(owners[1]),str(a.archive),ARCHIVE,str(bundle),bsha]
   if mode:args.extend([mode,str(pair),'--diagnostic-pair-only'])
   q=subprocess.run(args,capture_output=True,text=True,timeout=300,env=env)
   immutable()
   entry=dict(case=name,exit=q.returncode,mode=mode,owners=list(owners),bundlePin=bsha)
   if deny:
    assert q.returncode==2 and not q.stdout,(name,q.returncode,q.stdout,q.stderr)
    after=pairtree(pair)if pair is not None and pair.is_dir()and not pair.is_symlink()else {}
    assert before==after
    # Cold adversarial mismatch must reach exact private recovery, not
    # accidentally fail an earlier unrelated validation (except explicit
    # invalid/stale preflight controls).
    if not allow_preflight:
     want='Private peer diagnostic pair create refused'if mode=='retain'else'Exact private peer pair recovery refused'
     assert want in q.stderr,(name,q.stderr)
    entry.update(refusal=q.stderr.strip(),unchanged=True);checks.append(entry);print('PASS refusal',name,flush=True);return None
   assert q.returncode==0,(name,q.stdout,q.stderr);r=json.loads(q.stdout);peer=r['peerReceipt']
   assert r['event']=='offline-tx-mempool-review'and r['network']=='kaspa-testnet-10'and r['protocol']==11
   assert r['ownerA']==owners[0]and r['ownerB']==owners[1]and r['wireBundlePin']==bsha and r['archiveBundlePin']==ARCHIVE
   if ctx==a.latest:key='latest'
   elif ctx==a.augmented_a:key='augmentedA'
   elif ctx==a.augmented_b:key='augmentedB'
   else:raise AssertionError('unexpected positive source')
   for k,l in scopes[key].items():assert r[k]==l,(name,k,r[k],l)
   assert r['sourcePin']==SRC and r['diagnosticPairWritten']==(mode=='retain')and r['diagnosticPairRecovered']==(mode in ('retain','recover'))
   assert peer['diagnosticOnly']and peer['sameDiagnosticLifecycleLinked']
   assert not any(peer[k]for k in ('sameLiveRegistryAuthenticated','actualPeerIdentityAuthenticated','mempoolAbsenceAuthenticated','nextRequestAllowed','currentAdmissionAllowed','synced'))
   assert not any(r[k]for k in ('currentPoolAuthenticated','actualFeeAuthenticated','actualConflictsAuthenticated','actualValidationAuthenticated','actualRemovalAllowed','actualMissingUtxoAuthenticated','producerAcceptanceAuthenticated','provisionalEntriesAuthenticated','acceptedStateAuthenticated','nextWaveAllowed','actualMempoolWritten','broadcastAllowed','txSubmitted'))
   pb,pw,pi=outer_bytes(peer,C)
   if mode:
    assert (pair/'tx-peer-diagnostic.snap').read_bytes()==pb and (pair/'tx-peer-diagnostic.wal').read_bytes()==pw
    assert set(pairtree(pair))=={'tx-peer-diagnostic.snap','tx-peer-diagnostic.wal'}
    if mode=='recover':assert pairtree(pair)==before
    else:protected_pairs[pair]=pairtree(pair)
   if earlier is not None:assert peer==earlier
   entry.update(pairPin=peer['pairPin'],scope=peer['scope'],basePin=peer['basePin'],walPin=peer['walPin'],imagePin=peer['imagePin'],baseBytes=len(pb),walBytes=len(pw),immutable=(mode!='retain'))
   checks.append(entry);print('PASS',name,flush=True);return peer
  try:
   p=fresh();r=run_case('valid-outer-retain',a.latest,(91,92),a.bundle,'retain',p);proofs['baseline']=r
   run_case('exact-cold-recover',a.latest,(91,92),a.bundle,'recover',p,earlier=r)
   run_case('repeat-cold-recover',a.latest,(91,92),a.bundle,'recover',p,earlier=r)
   run_case('create-only-existing-pair',a.latest,(91,92),a.bundle,'retain',p,True)
   # Distinct valid diagnostic owner labels on exact same report.
   own=fresh();ro=run_case('distinct-valid-owner-retain',a.latest,(191,192),a.bundle,'retain',own);proofs['otherOwner']=ro;assert ro['pairPin']!=r['pairPin'] and ro['scope']==r['scope']
   run_case('distinct-owner-cold',a.latest,(191,192),a.bundle,'recover',own,earlier=ro)
   run_case('foreign-owner-into-baseline',a.latest,(191,192),a.bundle,'recover',p,True)
   run_case('baseline-owner-into-foreign',a.latest,(91,92),a.bundle,'recover',own,True)
   # Distinct valid report, same owners/source and six-item shape.
   pa=fresh();ra=run_case('valid-alternate-report-retain',a.latest,(91,92),alt,'retain',pa);proofs['alternate']=ra
   assert ra['pairPin']!=r['pairPin']and ra['scope']==r['scope']
   assert next(z for z in ra['missing']if z['id']==m)['state']=='NotAnnouncedBySecond'
   assert next(z for z in r['missing']if z['id']==m)['state']=='NotFoundBySecond'
   run_case('alternate-cold',a.latest,(91,92),alt,'recover',pa,earlier=ra)
   run_case('foreign-report-into-baseline',a.latest,(91,92),alt,'recover',p,True)
   run_case('baseline-report-into-alternate',a.latest,(91,92),a.bundle,'recover',pa,True)
   # Same real captured source and same body archive, coherent different
   # generations (both augmented revision 9), earlier independent QA.
   ga=fresh();rb=run_case('coherent-generation-A-retain',a.augmented_a,(91,92),a.bundle,'retain',ga);proofs['genA']=rb
   gb=fresh();rc=run_case('coherent-generation-B-retain',a.augmented_b,(91,92),a.bundle,'retain',gb);proofs['genB']=rc
   assert len({r['pairPin'],rb['pairPin'],rc['pairPin']})==3 and len({r['scope'],rb['scope'],rc['scope']})==3
   run_case('generation-A-cold',a.augmented_a,(91,92),a.bundle,'recover',ga,earlier=rb)
   run_case('generation-B-cold',a.augmented_b,(91,92),a.bundle,'recover',gb,earlier=rc)
   run_case('newer-coherent-generation-into-old',a.augmented_a,(91,92),a.bundle,'recover',p,True)
   run_case('older-coherent-generation-into-new',a.latest,(91,92),a.bundle,'recover',ga,True)
   run_case('same-revision-A-into-B',a.augmented_a,(91,92),a.bundle,'recover',gb,True)
   run_case('same-revision-B-into-A',a.augmented_b,(91,92),a.bundle,'recover',ga,True)
   run_case('earlier-source-generation-preflight',a.older,(91,92),a.bundle,'recover',p,True,allow_preflight=True)
   run_case('mixed-current-marker-preflight',mix,(91,92),a.bundle,'recover',p,True,allow_preflight=True)
   # Actual physical corruption is done only on disposable diagnostic
   # copies, leaving original correct pair and all sources immutable.
   snap=(p/'tx-peer-diagnostic.snap').read_bytes();wal=(p/'tx-peer-diagnostic.wal').read_bytes()
   def broken(name,cp=None,w=None):
    d=copy_pair(p)
    if cp is not None:(d/'tx-peer-diagnostic.snap').write_bytes(cp)
    if w is not None:(d/'tx-peer-diagnostic.wal').write_bytes(w)
    run_case(name,a.latest,(91,92),a.bundle,'recover',d,True)
   broken('valid-header-only-incomplete',w=wal[:24]);broken('torn-last-wal-byte',w=wal[:-1]);broken('unexpected-trailing-wal-byte',w=wal+b'\xa0')
   z=bytearray(wal);z[35]^=1;broken('corrupt-frame-byte',w=bytes(z))
   broken('torn-checkpoint',cp=snap[:-1]);z=bytearray(snap);z[30]^=1;broken('corrupt-checkpoint-byte',cp=bytes(z))
   broken('individually-valid-foreign-base',cp=(own/'tx-peer-diagnostic.snap').read_bytes())
   broken('individually-valid-foreign-wal',w=(pa/'tx-peer-diagnostic.wal').read_bytes())
   d=copy_pair(p);(d/'tx-peer-diagnostic.wal').unlink();run_case('missing-wal-in-disposable-copy',a.latest,(91,92),a.bundle,'recover',d,True)
   d=copy_pair(p);(d/'tx-peer-diagnostic.wal').unlink();(d/'tx-peer-diagnostic.wal').symlink_to(p/'tx-peer-diagnostic.wal');run_case('nofollow-wal-symlink',a.latest,(91,92),a.bundle,'recover',d,True)
   # Symlink root is rejected before retention/recovery. Source pair
   # target remains verified by final exact cold check.
   d=fresh();d.rmdir();d.symlink_to(p,target_is_directory=True)
   run_case('nofollow-pair-root-symlink',a.latest,(91,92),a.bundle,'recover',d,True,allow_preflight=True)
   run_case('final-exact-baseline-cold-after-all',a.latest,(91,92),a.bundle,'recover',p,earlier=r)
   run_case('final-exact-owner-cold-after-all',a.latest,(191,192),a.bundle,'recover',own,earlier=ro)
   run_case('final-exact-alternate-cold-after-all',a.latest,(91,92),alt,'recover',pa,earlier=ra)
   run_case('final-exact-generation-A-cold-after-all',a.augmented_a,(91,92),a.bundle,'recover',ga,earlier=rb)
   run_case('final-exact-generation-B-cold-after-all',a.augmented_b,(91,92),a.bundle,'recover',gb,earlier=rc)
   immutable()
   assert not [x for x in home.rglob('*')if x.is_file()]
   receipt=dict(scope='Actual native current sealed-source diagnostic pair retain, exact cold recover, coherent same-source generation/owner/report cross-replay and physical corruption/no-follow refusal; source files and genuine prior augmented copies unchanged, no external interfaces or state writes',nativeBinarySha256=a.binary_sha,archivePin=ARCHIVE,bundlePin=a.bundle_sha,alternatePin=sha(alternate),sourcePin=SRC,priorAugmentedReceiptPin=PREVIOUS,scopes=scopes,unchangedFiles=dict(latest=len(latest),older=len(older),augmentedA=len(A),augmentedB=len(B)),networkPacketCountersUnchanged=True,actualCurrentAuthority=False,caseCount=len(checks),cases=checks,peerReceiptProofs=proofs)
   a.receipt.write_text(json.dumps(receipt,indent=2,sort_keys=True)+'\n')
   print('PASS',len(checks),'actual native outer cold-replay cases; all original current/older/augmented sources immutable')
  finally:
   for p in reversed(pair_dirs):
    if p.is_symlink():p.unlink()
    elif p.exists():shutil.rmtree(p)
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for n in ('binary','source','latest','older','augmented_a','augmented_b','prior_receipt','archive','bundle','receipt'):p.add_argument(n,type=Path)
 p.add_argument('--binary-sha',required=True);p.add_argument('--bundle-sha',required=True);p.add_argument('--outer',required=True)
 run(p.parse_args())
