#!/usr/bin/env python3
"""Actual combined native read-only query, using copied verified current capture24."""
import argparse,hashlib,json,shutil,subprocess,tempfile,zlib
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('binary',type=Path);p.add_argument('capture24',type=Path);p.add_argument('source',type=Path);a=p.parse_args()
def sha(b):return hashlib.sha256(b).hexdigest()
hx=bytes.fromhex
def le(n,w=8):return n.to_bytes(w,'little')
def read(p,pin):b=p.read_bytes();assert sha(b)==pin,p;return b
bp=a.source/'blood-port'
m=json.loads((bp/'tn10-public-capture24-adapter/fixture-manifest.json').read_text())
raw=json.loads(read(bp/'tn10-transaction-evidence/public-body-source.json','14ee3f2d5d64ebdab0d2a10c1ffc2b38e3eadcb6f1ed9f41e0c1b26e63cf3801'))
expected_source={b['id']:b for b in raw['exact_bodies']}
receipt=json.loads((a.capture24/'receipt.json').read_text());expected_files=receipt['files']
def state(p):return {x.name:sha(x.read_bytes()) for x in p.glob('node-*') if x.is_file()}
assert state(a.capture24)==expected_files and len(expected_files)==70
roster=a.capture24/'split/consumer/expanded24.roster';pin=m['files']['expanded24.roster']['sha256'];rr=read(roster,pin)
assert rr[:8]==b'KBNACQ01'
generation=m['generations'][-1];source=generation['source_pin']
life=expected_files['node-lifecycle']
genesis=json.loads((bp/'tn10-native-acquisition-node/fixture-manifest.json').read_text())['configured_genesis']
# Independently encode the actual genesis-projection protocol fields, not the
# node's live storage. Digest exactly matches the internal read-only pair.
def pair(g):
 z=bytes(8);rows={b'\x14'+z:g,b'\x15'+g:z,b'\x16':z,b'\x1c\x01':b'KB10COMMITREVIEW'+g}
 im=b'KBP10DB!'+b'\x01'+le(0)+le(len(rows),4)
 for k,v in sorted(rows.items()):im+=le(len(k),2)+le(len(v),4)+k+v
 crc=zlib.crc32(im);cp=im+le(crc,4)
 wal=b'KBPWAL01'+le(0)+le(crc,4);wal+=le(zlib.crc32(wal),4)
 return cp,wal
cp,wal=pair(hx(genesis))
def outpoints(b):
 v=int.from_bytes(b[:2],'little');assert v in (0,1)
 n=int.from_bytes(b[2:10],'little');pos=10;out=[]
 for _ in range(n):
  h=b[pos:pos+32].hex();idx=int.from_bytes(b[pos+32:pos+36],'little');pos+=36
  length=int.from_bytes(b[pos:pos+8],'little');pos+=8+length
  pos+=1 if v==0 else 0;pos+=8+(2 if v==1 else 0)
  assert pos<=len(b);out.append((h,idx))
 return out
def header(target):
 off=10;found=None
 for _ in range(int.from_bytes(rr[8:10],'little')):
  src=rr[off:off+32].hex();n=int.from_bytes(rr[off+40:off+42],'little');off+=42
  for _ in range(n):
   h=rr[off:off+32].hex();sz=int.from_bytes(rr[off+32:off+36],'little');off+=36
   b=rr[off:off+sz];off+=sz
   if src==source and h==target:
    assert found is None;found=b
 assert off==len(rr) and found is not None and hashlib.blake2b(found,digest_size=32,key=b'BlockHash').hexdigest()==target
 pos=10
 for _ in range(int.from_bytes(found[2:10],'little')):
  cnt=int.from_bytes(found[pos:pos+8],'little');pos+=8+32*cnt
 return found[pos+64:pos+96].hex()
with tempfile.TemporaryDirectory(prefix='tn10-combined-commit-') as tmp:
 w=Path(tmp)
 for x in a.capture24.glob('node-*'):
  if x.is_file():shutil.copyfile(x,w/x.name)
 assert state(w)==expected_files
 count=0;pins=[]
 for r in m['pairs']:
  if not r['input_refs']:continue
  id=r['id'];body=expected_source[id]['preimages'];refs=[];rawbody=b'BTN10BODY1'+hx(id)+le(len(body))
  for i,s in enumerate(body):
    b=hx(s);full=hashlib.blake2b(b,key=b'TransactionHash',digest_size=32).hexdigest()
    assert full==r['full_hashes'][i]
    rawbody+=le(len(b))+b
    for j,(prev,idx) in enumerate(outpoints(b)):
      refs.append(dict(ordinal=i,input=j,transactionId=r['tx_ids'][i],fullHash=full,previousId=prev,previousIndex=idx))
  assert len(refs)==r['input_refs']
  root=header(id);bdigest=sha(rawbody)
  canonical=b'KBTN10TXCOMMIT1'+hx(id)+hx(source)+hx(generation['generation'])+hx(generation['catalog'])+hx(life)+hx(root)+hx(bdigest)+le(len(refs))
  for k in refs:
    canonical+=le(k['ordinal'])+le(k['input'])+hx(k['transactionId'])+hx(k['fullHash'])+hx(k['previousId'])+le(k['previousIndex'],4)
  rp=sha(canonical);pins.append(rp)
  argv=[str(a.binary),'--offline-acquire',str(w/'node'),str(roster),pin,'tx-commit-review',id]
  before=state(w);z=subprocess.run(argv,capture_output=True,text=True,timeout=420)
  assert z.returncode==0,(z.stderr,z.stdout)
  o=json.loads(z.stdout);assert o['event']=='offline-tx-commit-review'
  assert o['candidate']==id and o['unresolvedAuthenticatedOutpoints']==refs
  assert len(refs)==o['requiredOccurrences'] and len({(k['previousId'],k['previousIndex']) for k in refs})==o['uniqueRequired']
  assert o['generation']==generation['generation'] and o['catalogue']==generation['catalog'] and o['source']==source and o['lifecycle']==life
  assert o['bodyDigest']==bdigest and o['unresolvedPin']==rp and o['requiredRoot']==root
  assert o['projectionRevision']==0 and o['projectionImagePin']==sha(cp) and o['projectionWalPin']==sha(wal)
  assert o['blocker'] in ['MissingSelected','MissingParent','CurrentAuthority']
  assert not any(o[k] for k in ['authenticatedAcceptedPast','contextualRulesComplete','planIssued','stateWritten','synced','producerScopeAvailable'])
  assert o['observedProducerSignatures']==0
  assert state(w)==before and state(a.capture24)==expected_files
  print('PASS',id,'refs',len(refs),'blocker',o['blocker'],'exact joined pin',rp,'no writes',flush=True);count+=len(refs)
 assert count==150 and len(pins)==2 and len(set(pins))==2
 for candidate,extra in [('00'*32,[]),(m['target_id'],['unexpected'])]:
  before=state(w);z=subprocess.run([str(a.binary),'--offline-acquire',str(w/'node'),str(roster),pin,'tx-commit-review',candidate,*extra],capture_output=True,text=True,timeout=420)
  assert z.returncode==2 and z.stdout=='' and state(w)==before and state(a.capture24)==expected_files
 print('PASS 2 actual bound nonempty bodies, 150 exact unresolved refs, distinct pins, 2 no-write refusals, 4 immutable 70-file snapshots',flush=True)
