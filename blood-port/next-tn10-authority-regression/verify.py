"""Actual combined native entrypoint cross-generation negative controls.

The earlier and later candidate checkpoints are genuine prior fixture
generations. Only disposable copies receive altered pointer files. No
network, remote peer, actual state writer, keys or funds are involved.
"""
from pathlib import Path
import argparse,hashlib,json,shutil,struct,subprocess
sha=lambda b:hashlib.sha256(b).hexdigest()
NAMES=['node-sync-active','node-catalog-active.manifest','node-lifecycle']
def files(d):return {p.name:sha(p.read_bytes()) for p in sorted(d.glob('node-*')) if p.is_file()}
def copy(d,q):
 q.mkdir()
 for p in d.glob('node-*'):
  if p.is_file():shutil.copy2(p,q/p.name)
 return q
def read_roster(raw):
 assert raw[:8]==b'KBNACQ01';off=10;sources={}
 for _ in range(struct.unpack_from('<H',raw,8)[0]):
  key=raw[off:off+32].hex();clock,n=struct.unpack_from('<QH',raw,off+32);off+=42
  rows={}
  for _ in range(n):
   h=raw[off:off+32].hex();size=struct.unpack_from('<I',raw,off+32)[0];off+=36
   b=raw[off:off+size];off+=size
   assert hashlib.blake2b(b,key=b'BlockHash',digest_size=32).hexdigest()==h
   rows[h]=b
  assert key not in sources;sources[key]=rows
 assert off==len(raw)
 return sources
def snapshot(d,m,g):
 assert (d/'node-sync-active').read_bytes()[8:40].hex()==g['generation']
 assert sha((d/'node-catalog-active.manifest').read_bytes())==g['catalog']
 life=(d/'node-lifecycle').read_bytes()
 assert life[:8]==b'KBNODE01' and life[9]==1 and sha(life[:356])==life[356:].hex()
 return sha(life)
def run(exe,src,old,latest,proof,work,protoc):
 work.mkdir();reports=[]
 manifest=json.loads((src/'blood-port/tn10-public-capture24-adapter/fixture-manifest.json').read_text());g1=manifest['generations'][1];g7=manifest['generations'][7]
 oldlife=snapshot(old,manifest,g1);newlife=snapshot(latest,manifest,g7);assert oldlife!=newlife
 original_old=files(old);original_new=files(latest)
 roster=latest/'split/consumer/expanded24.roster';rp=manifest['files'][roster.name]['sha256'];look=manifest['reference_pin'];t=manifest['target_id']
 raw=roster.read_bytes();assert sha(raw)==rp
 rows=read_roster(raw);p1=g1['source_pin'];p7=g7['source_pin'];assert p7==look and p1!=p7
 additions=sorted(set(rows[p7])-set(rows[p1]));assert len(additions)==5 and t in rows[p1] and rows[p1][t]==rows[p7][t]
 future_id=additions[0] # independently verified canonical revealed-later header.
 declared=rows[p7][t][-32:].hex()
 schema=src/'protocol/p2p/proto';pc=[protoc,'-I'+str(schema),'--encode=protowire.KaspadMessage','messages.proto']
 def ident(z):return 'blockLocatorHashes {bytes:"'+''.join(chr(92)+'%03o'%x for x in bytes.fromhex(z))+'"}'
 loc=subprocess.check_output(pc,input=('ibdChainBlockLocator {'+ident(t)+ident(declared)+'}').encode())
 locator=work/'no-shared-locator.pbuf';locator.write_bytes(loc);loc_pin=sha(loc)
 proof_pin=sha(proof.read_bytes())
 def invoke(directory,cmd,*args,deny=False,tag,roster_path=roster,roster_pin=rp):
  before=files(directory)
  q=subprocess.run([str(exe),'--offline-acquire',str(directory/'node'),str(roster_path),roster_pin,cmd,*map(str,args)],capture_output=True,text=True,timeout=360)
  assert files(directory)==before and files(old)==original_old and files(latest)==original_new,(tag,cmd,'unexpected state mutation')
  report={'test':tag,'command':cmd,'exit':q.returncode}
  if deny:
   assert q.returncode==2 and not q.stdout,(tag,cmd,q.returncode,q.stdout,q.stderr)
   report['refusal']=q.stderr.strip();reports.append(report);return None
  assert q.returncode==0,(tag,cmd,q.returncode,q.stdout,q.stderr)
  value=json.loads(q.stdout)
  report['output']=value;reports.append(report);return value
 def progression(directory,ref=look,*,tag,deny=False,complete=False):
  args=[ref,locator,loc_pin]
  if complete:args.extend([proof,proof_pin])
  return invoke(directory,'proof-progression',*args,deny=deny,tag=tag)
 def floor(value,g,life,complete):
  assert value['target']==t and value['sourcePin']==g['source_pin'] and value['generation']==g['generation'] and value['lifecycleDigest']==life
  assert value['archivedWireReceiptComplete']==complete
  assert not any(value[k] for k in ('remoteProofAuthenticated','wireResponseCorrelatedToLiveRequest','nextTrustedRequestAllowed','nextSmtRequestAllowed','nextUtxoRequestAllowed','stateImportAllowed','transmissionAllowed','synced'))
  if complete:assert value['blocker']=='LocalGenesisCannotAdvance' and value['nextExactWireRequestHex'] is None
  else:assert value['blocker']=='NeedCompletePeerProof' and value['nextExactWireRequestHex']=='820300'
 latestcopy=copy(latest,work/'latest')
 base=progression(latestcopy,tag='coherent-new-baseline',complete=True);floor(base,g7,newlife,True)
 fresh=invoke(latestcopy,'candidate-review',future_id,tag='newly-visible-candidate-in-latest')
 assert fresh['generationDigest']==g7['generation'] and not fresh['admissionAllowed']
 # One marker from the valid older checkpoint in the otherwise valid newer
 # checkpoint. Both underlying manifests actually exist in the newer store.
 for name in NAMES:
  a=old/name;b=latestcopy/name;assert a.read_bytes()!=b.read_bytes()
  saved=b.read_bytes();b.write_bytes(a.read_bytes())
  try:
   tag='stale-'+name
   progression(latestcopy,tag=tag,deny=True,complete=True)
   invoke(latestcopy,'proof-request-review',locator,loc_pin,tag=tag,deny=True)
   invoke(latestcopy,'proof-terminal',look,proof,proof_pin,tag=tag,deny=True)
   invoke(latestcopy,'candidate-review',t,tag=tag,deny=True)
  finally:b.write_bytes(saved)
  assert files(latestcopy)==original_new
 # Both lookaheads are individually valid sealed source pins from the same
 # roster. Earlier reference cannot replace later persisted active source.
 progression(latestcopy,p1,tag='valid-old-lookahead-against-new-generation',deny=True,complete=True)
 # A synthetic unclean ancestor marker: valid encoding/hash and actual old
 # generation. The core recovery policy may allow diagnostic read_only,
 # but clean-authority commands must refuse; no authority call may advance.
 dirty=bytearray((old/'node-lifecycle').read_bytes());dirty[9]=0;dirty[356:]=bytes.fromhex(sha(dirty[:356]))
 marker=latestcopy/'node-lifecycle';saved=marker.read_bytes();marker.write_bytes(dirty)
 try:
  progression(latestcopy,tag='unclean-ancestor-marker',deny=True,complete=True)
  invoke(latestcopy,'proof-request-review',locator,loc_pin,tag='unclean-ancestor-marker',deny=True)
  invoke(latestcopy,'candidate-review',t,tag='unclean-ancestor-marker',deny=True)
 finally:marker.write_bytes(saved)
 assert files(latestcopy)==original_new
 # Supply a different independently pinned genuine observed roster, not a
 # random bad hash. Neither its valid outer pin nor its separate lookahead
 # can authenticate this local active generation.
 alt=work/'unrelated-capture32';alt.mkdir()
 subprocess.run(['python3',str(src/'blood-port/tn10-public-capture32-adapter/generate.py'),'--check','--split',str(alt/'split')],check=True,timeout=240,capture_output=True)
 m32=json.loads((src/'blood-port/tn10-public-capture32-adapter/fixture-manifest.json').read_text())
 roster32=alt/'split/consumer/expanded32.roster';rp32=m32['files'][roster32.name]['sha256'];assert sha(roster32.read_bytes())==rp32
 invoke(latestcopy,'proof-progression',m32['reference_pin'],locator,loc_pin,proof,proof_pin,tag='separately-valid-32-roster-against-24-active',deny=True,roster_path=roster32,roster_pin=rp32)
 # Earlier coherent checkpoint remains valid evidence for the older
 # generation only. Later-only row must not acquire candidate status via
 # the same authentic roster that happens to contain it.
 oldcopy=copy(old,work/'older')
 earlier=progression(oldcopy,tag='coherent-older-baseline',complete=True);floor(earlier,g1,oldlife,True)
 assert earlier['candidateReviewPin']!=base['candidateReviewPin']
 invoke(oldcopy,'candidate-review',future_id,tag='later-only-header-not-admitted-by-lookahead',deny=True)
 # Entire coherent rollback is not filesystem anti-rollback: restore all
 # three genuine old pointers while retaining immutable newer files. Either
 # refuse or report the exact old generation, never the future candidate.
 rollback=copy(latest,work/'coherent-rollback')
 for name in NAMES:(rollback/name).write_bytes((old/name).read_bytes())
 # The original older snapshot is already known, so a coherent rollback
 # of the active pointers may reopen it. We explicitly check version labels.
 rolled=progression(rollback,tag='all-old-active-markers',complete=True)
 floor(rolled,g1,oldlife,True);assert rolled['candidateReviewPin']==earlier['candidateReviewPin']
 invoke(rollback,'candidate-review',future_id,tag='no-future-row-after-coherent-rollback',deny=True)
 # Restore all original markers and ensure full prior receipt matches.
 for name in NAMES:(rollback/name).write_bytes((latest/name).read_bytes())
 assert files(rollback)==original_new
 restored=progression(rollback,tag='restored-new-generation',complete=True);assert restored==base
 final=progression(latestcopy,tag='original-new-copy-after-test',complete=True);assert final==base
 assert files(latest)==original_new and files(old)==original_old and files(latestcopy)==original_new
 return {'scope':'actual unified native cross-generation candidate authority regression','binary_sha256':sha(exe.read_bytes()),'reference_generation_old':g1['generation'],'reference_generation_new':g7['generation'],'old_files_unchanged':len(original_old),'new_files_unchanged':len(original_new),'future_only_candidate':future_id,'coherent_rollback_reopens_older_not_antirollback':True,'reports':reports}
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for n in ['exe','src','old','latest','proof','work','receipt']:p.add_argument(n,type=Path)
 p.add_argument('--protoc',required=True);a=p.parse_args()
 r=run(a.exe,a.src,a.old,a.latest,a.proof,a.work,a.protoc)
 a.receipt.write_text(json.dumps(r,indent=2)+'\n')
 print('PASS',len(r['reports']),'native calls;',sum(x['exit']==2 for x in r['reports']),'refusals;',r['old_files_unchanged'],'old &',r['new_files_unchanged'],'new original files untouched',flush=True)
