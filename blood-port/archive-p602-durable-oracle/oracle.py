#!/usr/bin/env python3
"""Independent original p602→657→602 scope5 physical journal, no Blood output."""
from pathlib import Path
import argparse,json,hashlib,runpy,sys
H=Path(__file__).resolve().parent;P=H.parent;sys.dont_write_bytecode=True
sha=lambda b:hashlib.sha256(b).hexdigest();h=lambda b:hashlib.sha256(b).digest();le=lambda n,s=8:n.to_bytes(s,'little');hx=bytes.fromhex
SOURCE=P/'archive-continuous-pruning-advance';CAP=P/'archive-p602-ordinary-replay';OLD=P/'archive-ibd-durable-state/oracle.py';ROUTE=[602,657,602]
def build():
 old=sys.argv;sys.argv=[str(SOURCE/'generate.py'),'--check']
 try:a=runpy.run_path(sys.argv[0],run_name='p602_original_independent_state')
 finally:sys.argv=old
 src=json.loads((SOURCE/'source-receipt.json').read_text());assert a['receipt']==src
 p=runpy.run_path(str(OLD),run_name='p602_original_physical_codec')
 actual=json.loads((CAP/'ACTUAL-P602-ORDINARY.json').read_text());verified=json.loads((CAP/'VERIFICATION.json').read_text());fix=json.loads((CAP/'FIXTURES.json').read_text())
 assert sha((CAP/'ACTUAL-P602-ORDINARY.json').read_bytes())==verified['actual_capture_sha256']=='0f8c69c323e2908efef957f8a83dfb27ad3e0fb65af73999039edae67ccbe1bd'
 proof='e9746644b022d0b4067091500a4f26f35850e72bb6fc456daa690d78b34c3ed8';assert actual['archive_state_identity']==verified['identity']==proof and len(actual['cases'][0]['actual'])==333
 states={}
 for row in (602,657):
  b=a['H'][row];rx=[a['q']['rb'](r)for r in a['states'][row]];raw=sorted(rx,key=lambda x:x[:36]);pin=sha(le(len(raw))+b''.join(le(len(x))+x for x in raw));s=src['states'][str(row)]
  assert p['muhash'](raw)==b['utxoCommitment']==s['root'] and pin==s['state_digest'] and len(rx)==s['count']
  assert b['hash']==a['ids'][row].hex() and b['hash']==fix['point'if row==602 else'high']
  g=[{}for _ in range(16)]
  for x in raw:
   n,k,v=p['physical'](x);assert k not in g[n];g[n][k]=v
  states[row]=dict(id=b['hash'],root=b['utxoCommitment'],sequence=b['acceptedIdMerkleRoot'],count=len(raw),checkpointPin=pin,groups=g,canonicalSortedDigest=sha(b''.join(le(len(x))+x for x in sorted(raw))))
 prev=bytes(32);prior=None;reports=[];objects={}
 for rev,row in enumerate(ROUTE):
  r=states[row];groups=r['groups'];entries=[];images=[];names=[];changes=[];sizes=[]
  for i,q in enumerate(groups):
   base=q if prior is None else prior[i];obj,img,rm,ad=p['redo'](base,q,rev);d=sha(obj);name='shard-'+d
   entries.append(le(len(q),2)+hx(d)+le(len(obj),4));images.append(sha(img));names.append(name);sizes.append(len(obj));changes.append([rm,ad]);assert name not in objects or objects[name]==obj;objects[name]=obj
  raw=b'KBBSH001'+le(rev)+b'\x05'+le(row)+hx(r['id'])+hx(r['root'])+hx(r['sequence'])+le(r['count'])+prev+b''.join(entries);m=raw+h(raw);assert len(m)==801;d=sha(m);objects['manifest-'+d]=m
  reports.append(dict(scope='archival skip-PoW p602 journal only',archiveScope=5,revision=rev,row=row,id=r['id'],root=r['root'],sequence=r['sequence'],count=r['count'],previous=prev.hex(),digest=d,proofReceipt=proof,checkpointPin=r['checkpointPin'],verifiedDiskRoot=r['root'],canonicalRows=r['count'],imageDigests=images,archivalOnly=True,currentAdmissionAllowed=False,activeCurrentStateWriteAllowed=False,canonicalSortedDigest=r['canonicalSortedDigest'],shardCounts=list(map(len,groups)),objects=names,objectBytes=sizes,diffCounts=changes))
  prev=h(m);prior=groups
 assert reports[0]['root']==reports[2]['root'] and reports[0]['canonicalSortedDigest']==reports[2]['canonicalSortedDigest'] and reports[0]['digest']!=reports[2]['digest']
 files=[SOURCE/'generate.py',SOURCE/'source-receipt.json',OLD,CAP/'ACTUAL-P602-ORDINARY.json',CAP/'VERIFICATION.json',CAP/'FIXTURES.json',P/'archive-sharded-state/shards.blood',P/'archive-sharded-state/disk.blood']
 return dict(scope='actual original archive p602→657→602 scope5 journal, deliberate inverse archival control only',actual_capture_sha256=verified['actual_capture_sha256'],archive_state_identity=proof,route=ROUTE,source_sha256={str(f.relative_to(P)):sha(f.read_bytes())for f in files},generations=reports,immutable_objects={k:sha(v)for k,v in sorted(objects.items())}),objects
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--check',action='store_true');p.add_argument('--emit',type=Path);a=p.parse_args();d,obj=build();text=json.dumps(d,indent=2,sort_keys=True)+'\n';f=H/'oracle.json'
 if a.check:assert f.read_text()==text
 else:f.write_text(text)
 if a.emit:
  a.emit.mkdir(parents=True)
  for k,v in obj.items():(a.emit/k).write_bytes(v)
 print('independent exact scope5 original endpoints',[(x['row'],x['count'],x['digest'])for x in d['generations']],len(obj),'objects',flush=True)
