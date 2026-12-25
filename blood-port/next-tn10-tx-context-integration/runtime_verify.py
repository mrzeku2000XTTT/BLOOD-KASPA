#!/usr/bin/env python3
"""Reopen a *copy* of an actual previously verified capture24 generation."""
import argparse,hashlib,json,subprocess,tempfile,shutil
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('binary',type=Path);p.add_argument('capture24',type=Path);p.add_argument('source',type=Path);a=p.parse_args()
sha=lambda b:hashlib.sha256(b).hexdigest()
def read(p,pin):b=p.read_bytes();assert sha(b)==pin,p;return b
bp=a.source/'blood-port'
m=json.loads((bp/'tn10-public-capture24-adapter/fixture-manifest.json').read_text())
raw=json.loads(read(bp/'tn10-transaction-evidence/public-body-source.json','14ee3f2d5d64ebdab0d2a10c1ffc2b38e3eadcb6f1ed9f41e0c1b26e63cf3801'))
expected_source={b['id']:b for b in raw['exact_bodies']}
receipt=json.loads((a.capture24/'receipt.json').read_text())
expected_files=receipt['files']
def state(p):return {x.name:sha(x.read_bytes()) for x in p.glob('node-*') if x.is_file()}
assert state(a.capture24)==expected_files
roster=a.capture24/'split'/'consumer'/'expanded24.roster';pin=m['files']['expanded24.roster']['sha256'];read(roster,pin)
def outpoints(b):
 v=int.from_bytes(b[:2],'little');assert v in (0,1)
 n=int.from_bytes(b[2:10],'little');pos=10;out=[]
 for _ in range(n):
  h=b[pos:pos+32].hex();idx=int.from_bytes(b[pos+32:pos+36],'little');pos+=36
  length=int.from_bytes(b[pos:pos+8],'little');pos+=8+length
  pos+=1 if v==0 else 0
  pos+=8+(2 if v==1 else 0)
  assert pos<=len(b);out.append((h,idx))
 return out
with tempfile.TemporaryDirectory(prefix='tn10-roster-reopen-') as tmp:
 w=Path(tmp)
 for x in a.capture24.glob('node-*'):
  if x.is_file():shutil.copyfile(x,w/x.name)
 assert state(w)==expected_files
 n=0
 for r in m['pairs']:
  if not r['input_refs']:continue
  id=r['id'];b=expected_source[id];refs=[]
  for i,s in enumerate(b['preimages']):
    raw=bytes.fromhex(s);full=hashlib.blake2b(raw,key=b'TransactionHash',digest_size=32).hexdigest()
    assert full==r['full_hashes'][i]
    for j,(prev,idx) in enumerate(outpoints(raw)):
      refs.append(dict(ordinal=i,input=j,transactionId=r['tx_ids'][i],fullHash=full,previousId=prev,previousIndex=idx))
  assert len(refs)==r['input_refs']
  argv=[str(a.binary),'--offline-acquire',str(w/'node'),str(roster),pin,'tx-context',id]
  before=state(w);z=subprocess.run(argv,capture_output=True,text=True,timeout=420)
  assert z.returncode==0,(z.stderr,z.stdout)
  o=json.loads(z.stdout)
  assert o['candidate']==id and o['unresolvedAuthenticatedOutpoints']==refs
  assert len(refs)==o['requiredOccurrences'] and len({(k['previousId'],k['previousIndex']) for k in refs})==o['uniqueRequired']
  assert o['zeroLockTransactions']==len(b['preimages']) and o['needClock']==0
  assert o['generation']==m['generations'][-1]['generation'] and o['catalogue']==m['generations'][-1]['catalog']
  assert not any(o[k] for k in ['authenticatedAcceptedPast','contextualRulesComplete','writeAllowed','synced'])
  assert o['verifiedObservedProducerSignatures']==0 and not o['producerScopeAvailable']
  assert state(w)==before
  print('PASS sealed current candidate',id,'exact unresolved',len(refs),'read-only generation unchanged',flush=True);n+=len(refs)
 assert n==150
 before=state(w)
 z=subprocess.run([str(a.binary),'--offline-acquire',str(w/'node'),str(roster),pin,'tx-context','00'*32],capture_output=True,text=True,timeout=420)
 assert z.returncode==2 and z.stdout=='' and state(w)==before
 print('PASS unknown candidate refusal; 2 genuine nonempty bodies, 150 exact unresolved input occurrences, 3 immutable snapshots',flush=True)
