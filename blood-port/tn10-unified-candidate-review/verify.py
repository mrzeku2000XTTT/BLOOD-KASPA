"""Exercise the shipped native entry on independently parsed archival TN10 inputs."""
import argparse,hashlib,json,subprocess
from pathlib import Path
sha=lambda b:hashlib.sha256(b).hexdigest()
def run(exe,src,w):
 w.mkdir();f=w/'inputs';f.mkdir()
 subprocess.run(['python3',str(src/'blood-port/tn10-native-acquisition-node/generate.py'),'--check','--emit',str(f)],check=True)
 m=json.loads((f/'manifest.json').read_text());g,t=m['configured_genesis'],m['target']
 prefix=w/'node';r=f/'initial.roster';rp=m['files'][r.name]['sha256']
 # Independent oracle from original capture (not candidate-review JSON).
 vpath=src/'blood-port/cli-replay/public-tn10-same-block/vectors.json'
 assert sha(vpath.read_bytes())==m['vector_projection_sha256']
 vr=next(v for v in json.loads(vpath.read_bytes()) if v['hash']==t);h=bytes.fromhex(vr['header_hex'])
 assert hashlib.blake2b(h,digest_size=32,key=b'BlockHash').hexdigest()==t
 count=int.from_bytes(h[10:18],'little');assert 0<count<=16
 parents=[h[18+i*32:50+i*32].hex() for i in range(count)]
 body=f/'body8.bin';raw=body.read_bytes()
 assert raw[:8]==b'KBNBODY1' and sha(raw)==m['files'][body.name]['sha256']
 n=int.from_bytes(raw[8:10],'little');bv=b'BTN10BODY1'+bytes.fromhex(t)+n.to_bytes(8,'little');pos=10
 for _ in range(n):
  ln=int.from_bytes(raw[pos:pos+4],'little');pos+=4;bv+=ln.to_bytes(8,'little')+raw[pos:pos+ln];pos+=ln
 assert pos==len(raw) and n>0
 def state():return {str(p.relative_to(w)):sha(p.read_bytes())for p in w.glob('node-*')if p.is_file()}
 calls=[];readchecks=[]
 def cli(*args,expect=0,pin=rp,file=r):
  proc=subprocess.run([str(exe),'--offline-acquire',str(prefix),str(file),pin,*map(str,args)],text=True,capture_output=True,timeout=160)
  assert proc.returncode==expect,(args,proc.returncode,proc.stdout,proc.stderr)
  calls.append([args[0],expect]);return json.loads(proc.stdout) if expect==0 else proc
 def review(*args,expected=None,**kw):
  before=state();obj=cli('candidate-review',*args,expect=0 if expected is None else 2,**kw)
  assert state()==before
  readchecks.append(len(readchecks)+1)
  if expected is not None:assert obj.stdout=='' and expected in obj.stderr,(expected,obj.stderr)
  return obj
 review(t,expected='Local node view refused')
 state0=cli('init');review(t,expected='No acquisition generation')
 seeded=cli('seed',m['source_pins']['initial8'],t,1,400);a=review(t)
 def exact(q,s):
  assert q['network']=='kaspa-testnet-10' and q['candidate']==t and q['sourcePin']==s['progress']['sourcePin']
  assert q['generationDigest']==s['progress']['generationDigest'] and q['catalogDigest']==s['progress']['catalogDigest'] and q['lifecycleDigest']==s['lifecycleDigest']
  assert q['localGenesis']==g and q['localKnownStatusRows']==1 and q['declaredTargetProofPassed'] is True
  assert q['directParents']==parents and q['authenticatedParents']==[x for x in parents if x==g] and q['missingAuthenticatedParents']==[x for x in parents if x!=g]
  assert q['admissionAllowed'] is False and q['synced'] is False and q['historicalWallClockVerified'] is False
  for barrier in ['AuthenticatedPredecessorStatus','AdoptedProcessingPruning','AuthenticatedDaaWindow','AuthenticatedMedianWindow','FullContextualHeaderValidation','HistoricalValidationClock','RootAuthenticatedAcceptedPastUtxos','CompleteAcceptedMergeSources','ContextualTransactionRules','ExactCoinbaseRewards','AuthenticatedParentSequenceLanes','RecomputedBodyStateCommitments','DurableCurrentTn10Authority']:
   assert barrier in q['writeBarriers']
 exact(a,seeded);assert a['body'] is None and 'BoundBody' in a['writeBarriers']
 acquired=cli('body',t,body,m['files'][body.name]['sha256']);b=review(t);exact(b,acquired)
 assert b['body']=={'isolationPassed':True,'transactionCount':n,'bodyDigest':sha(bv)}
 assert b['writeBarriers']==[x for x in a['writeBarriers'] if x!='BoundBody']
 assert (a['generationDigest'],a['catalogDigest'])!=(b['generationDigest'],b['catalogDigest'])
 assert b==review(t) # new OS process and identical evidence receipt
 for id in (g,'00'*32,m['fork_target']):review(id,expected='Not in acquisition')
 for id in (t.upper(),'abc',t+'00'):review(id,expected='Invalid candidate ID')
 review(t,'true',expected='Expected candidate-review')
 review(t,pin='00'*32,expected='Pinned roster refused')
 changed=f/'altered.roster';buf=bytearray(r.read_bytes());buf[-1]^=1;changed.write_bytes(buf)
 review(t,file=changed,expected='Pinned roster refused')
 # Test partial disk loss in a throw-away node prefix; must not silently fall
 # back to the prior generation or the configured genesis.
 active=Path(str(prefix)+'-sync-active')
 if not active.is_file():
  candidates=list(w.glob('node-*-active'));assert len(candidates)==1,candidates;active=candidates[0]
 saved=active.read_bytes();active.unlink()
 review(t,expected='Local node view refused');active.write_bytes(saved)
 assert b==review(t)
 return dict(scope='Read-only TN10 unified native node; archived candidate, no sync or admission',subprocesses=len(calls),read_only_snapshot_checks=len(readchecks),approved_source='2607c4629fe3eddad4e957247c6955358fc96e04',archived_candidate=t,local_genesis=g,header_only=a,body_acquired=b,real_transaction_count=n,source_vector_sha256=sha(vpath.read_bytes()))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('exe',type=Path);p.add_argument('src',type=Path);p.add_argument('work',type=Path);p.add_argument('receipt',type=Path);a=p.parse_args()
 result=run(a.exe,a.src,a.work);a.receipt.write_text(json.dumps(result,indent=2)+'\n');print(f"{result['subprocesses']} real native CLI subprocesses, {result['read_only_snapshot_checks']} unchanged durable snapshots.")
