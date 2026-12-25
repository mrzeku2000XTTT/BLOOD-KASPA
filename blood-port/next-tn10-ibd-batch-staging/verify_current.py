#!/usr/bin/env python3
"""New native current batch diagnostic, actual capture24 private copy only."""
import argparse,gzip,hashlib,json,shutil,subprocess,tempfile
from pathlib import Path
H=Path(__file__).resolve().parent;P=H.parent
def sha(b):return hashlib.sha256(b).hexdigest()
def pin(p,h):b=p.read_bytes();assert sha(b)==h,p;return b
def hx(s):return bytes.fromhex(s)
def le(n):return int(n).to_bytes(8,'little')
def run(exe,source,capture):
 b=source/'blood-port';m=json.loads(pin(b/'tn10-public-capture24-adapter/fixture-manifest.json','124ab3892e7152b8487da46ff45248264e6f9f65980ececbf05f5c84c5b9ef47'))
 r=json.loads((capture/'receipt.json').read_text());assert r['source_manifest_sha256']=='124ab3892e7152b8487da46ff45248264e6f9f65980ececbf05f5c84c5b9ef47'
 def state(p):return {x.name:sha(x.read_bytes())for x in p.glob('node-*')if x.is_file()}
 prior=r['files'];assert len(prior)==70 and state(capture)==prior
 roster=capture/'split/consumer/expanded24.roster';rp=m['files']['expanded24.roster']['sha256'];rr=pin(roster,rp)
 g=m['generations'][-1];life=r['final']['native']['lifecycleDigest'];gen=g['generation'];cat=g['catalog'];sp=g['source_pin'];assert life==prior['node-lifecycle']
 hh={x['id']:x['header']for x in json.loads(gzip.decompress(pin(b/'tn10-header-bundle-context/public-header-bundle.json.gz',m['header_projection_sha256'])))['rows']}
 bodies={x['id']:x for x in json.loads(pin(b/'tn10-transaction-evidence/public-body-source.json','14ee3f2d5d64ebdab0d2a10c1ffc2b38e3eadcb6f1ed9f41e0c1b26e63cf3801'))['exact_bodies']}
 entries=sorted(m['pairs'],key=lambda x:x['row']);ids=[e['id']for e in entries]
 assert len(ids)==5 and [e['row']for e in entries]==[9,11,17,19,21]
 # The exact canonical native source roster, actual bound source hash.
 ords={};off=10
 for _ in range(int.from_bytes(rr[8:10],'little')):
  src=rr[off:off+32].hex();n=int.from_bytes(rr[off+40:off+42],'little');off+=42
  for i in range(n):
   id=rr[off:off+32].hex();size=int.from_bytes(rr[off+32:off+36],'little');off+=36;raw=rr[off:off+size];off+=size
   if src==sp:
    assert hashlib.blake2b(raw,key=b'BlockHash',digest_size=32).hexdigest()==id;ords[id]=i
 assert off==len(rr) and [ords[x]for x in ids]==[e['row']for e in entries]
 prev=json.loads((P/'next-tn10-commit-regression/VERIFIED.json').read_text());known={x['id']:x['blocker']for x in prev['candidates']}
 prior_gate={x['id']:x for x in json.loads(pin(H/'VERIFICATION-CURRENT-PREFLIGHT.json','256c5a72bbaca0b529f6e61ef16824307973126fef6246cb1b9b95c3395af476'))['entries']};assert set(prior_gate)==set(ids)
 im='3b2169a0b13e81d7cfcce9b4cc27a8dc8c3f5c92dbcdd062f751de11fbd44192';wa='08c894aa96b011aa5893bca5e0a221c2a08d1daca1ffdade9a11c7f23cdab9f1'
 with tempfile.TemporaryDirectory(prefix='tn10-ibd-current-batch-')as tmp:
  w=Path(tmp)
  for x in capture.glob('node-*'):
   if x.is_file():shutil.copyfile(x,w/x.name)
  assert state(w)==prior;checks=[]
  def call(args,ok):
   z=subprocess.run([str(exe),'--offline-acquire',str(w/'node'),str(roster),rp,'ibd-batch-review',*args],capture_output=True,text=True,timeout=420)
   assert state(w)==prior and state(capture)==prior
   checks.append(dict(args=args,status=z.returncode,unchanged=True))
   if not ok:assert z.returncode==2 and not z.stdout,(z.returncode,z.stdout,z.stderr);return None
   assert z.returncode==0,(args,z.stdout,z.stderr);return json.loads(z.stdout)
  good=call([gen,cat,life,*ids],True)
  assert good['event']=='offline-ibd-batch-review' and [good[k]for k in ['generation','catalog','lifecycle','source','imagePin','walPin']]==[gen,cat,life,sp,im,wa]
  assert not any(good[k]for k in ['planIssued','stateWritten','currentAdmissionAllowed']) and len(good['entries'])==5
  def validate(result,wanted):
   data=b'KBIBDCUR1'+b''.join(hx(x)for x in [life,gen,cat,sp,im,wa])+le(len(wanted))
   for id,e in zip(wanted,result['entries']):
    rawtx=[hx(t)for t in bodies[id]['preimages']];bd=sha(b'BTN10BODY1'+hx(id)+le(len(rawtx))+b''.join(le(len(t))+t for t in rawtx))
    orig=next(x for x in entries if x['id']==id)
    assert [hashlib.blake2b(t,key=b'TransactionHash',digest_size=32).hexdigest()for t in rawtx]==orig['full_hashes']
    assert e['ordinal']==ords[id] and e['id']==id and e['declaredRoot']==hh[id]['utxoCommitment'] and e['bodyRoot']==hh[id]['hashMerkleRoot']==orig['body_root'] and e['bodyDigest']==bd and e['bodyIsolated'] and not e['localKnown']
    if id in known:assert e['blocker']==known[id]
    assert {k:e[k] for k in prior_gate[id]}==prior_gate[id]
    if e['selected'] is not None:assert e['selected'] in hh[id]['parents'][0]['parentHashes']
    data+=le(ords[id])+b''.join(hx(e[k])for k in ['id','declaredRoot','bodyRoot'])
    for k in ['selected','bodyDigest']:data+=b'\1'+hx(e[k])if e[k]is not None else b'\0'
    data+=bytes([1,dict(MissingBody=1,MissingSelected=2,MissingParent=3,CurrentAuthority=4)[e['blocker']]])
   assert result['receiptPin']==sha(data);return result['receiptPin']
  whole=validate(good,ids)
  pair=[x for x in ids if x in known];q=call([gen,cat,life,*pair],True);subset=validate(q,pair);assert subset!=whole
  for a in [[gen,cat,life,*ids[::-1]],[gen,cat,life,ids[0],ids[0]],[gen,cat,life,*ids,'00'*32],['00'*32,cat,life,*ids],[gen,'00'*32,life,*ids],[gen,cat,'00'*32,*ids]]:call(a,False)
  assert call([gen,cat,life,*ids],True)==good
  print('actual current native batch: 5 complete genuine captured body rows, 2-row subset, 6 refusal/no-change controls, exact repeated receipt',flush=True)
  return dict(binary_sha256=sha(exe.read_bytes()),scope='capture24 sealed current negative batch only, source roster ordering not authenticated IBD selected chain',native_cases=len(checks),unchanged_files=len(prior),receipt_pin=whole,subset_pin=subset,entries=good['entries'],cases=checks,plan_issued=False,state_written=False)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('binary',type=Path);p.add_argument('source',type=Path);p.add_argument('capture',type=Path);p.add_argument('--receipt',required=True,type=Path);a=p.parse_args();r=run(a.binary,a.source,a.capture);a.receipt.write_text(json.dumps(r,indent=2)+'\n')
