#!/usr/bin/env python3
"""Independent full original scoped virtual milestone storage oracle.
No Blood output, no full typed replay or generated remote response.
"""
from pathlib import Path
import argparse,gzip,hashlib,json,runpy,sys
H=Path(__file__).resolve().parent;P=H.parent;A=P.parent/'testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz';sys.dont_write_bytecode=True
sha=lambda b:hashlib.sha256(b).hexdigest();h=lambda b:hashlib.sha256(b).digest();le=lambda n,s=8:n.to_bytes(s,'little');hx=bytes.fromhex
ROUTE=[206,256,257,319,320]
def build():
 old=P/'archive-ibd-durable-state/oracle.py';prior=runpy.run_path(str(old),run_name='scope4_existing_physical_oracle')
 states,proof,pins=prior['state_inputs']();assert prior['sha'](A.read_bytes())==prior['SHA_ARCHIVE']
 virtual=json.loads((P/'archive-live-smt-depth-virtual/virtual-source-receipt.json').read_text());assert virtual['largest_reorg']['common']==241 and virtual['largest_reorg']['prior']==256 and virtual['largest_reorg']['sink']==257
 later=json.loads((P/'historical-transaction-replay-later/source-receipt.json').read_text())['Custom450']['steps']
 source=json.loads((P/'archive-context-windows/source-receipt.json').read_text());ctx={f['row']:f for f in source['frames']}
 with gzip.open(A,'rt')as f:
  config=json.loads(next(f));blocks=[json.loads(next(f))for _ in range(321)]
 headers=[x['header']for x in blocks];assert config['skip_proof_of_work'] and source['source_sha256']==prior['SHA_ARCHIVE']
 # Source row checkpoint hashes: exact existing History checkpoint encoding,
 # with original numerical outpoint order (not physical compressed key order).
 def checkpoint(row,rr):
  b=headers[row];sp=ctx[row]['window']['selected'];raw=[prior['canonical_row'](r)for r in sorted(rr,key=lambda x:(x['id'],x['index']))]
  pre=b'BHARCHCP1'+le(row)+hx(b['hash'])+le(sp)+hx(headers[sp]['hash'])+le(b['daaScore'])+le(b['blueScore'])+le(b['timestamp'])+hx(b['utxoCommitment'])+hx(b['acceptedIdMerkleRoot'])+hx(b['hashMerkleRoot'])+le(len(raw))+b''.join(le(len(r))+r for r in raw)
  return sha(b'BloodArchiveCheckpointV1\0'+pre)
 assert checkpoint(320,later['320']['rows'])==states[320]['checkpointPin']
 for row in (256,257,319):
  r=later[str(row)];raw=[prior['canonical_row'](x)for x in r['rows']]
  identity,root,seq=prior['header_fields'](hx(source['source_rows'][row-1]['header_preimage']));b=headers[row]
  assert identity==b['hash']==r['header']!=None and root==b['utxoCommitment']==r['root'] and seq==b['acceptedIdMerkleRoot'] and prior['muhash'](raw)==root and len(raw)==r['row_count']
  g=[{}for _ in range(16)]
  for x in raw:
   i,k,v=prior['physical'](x);assert k not in g[i];g[i][k]=v
  states[row]=dict(id=identity,root=root,sequence=seq,count=len(raw),checkpointPin=checkpoint(row,r['rows']),groups=g,canonical_sorted_digest=sha(b''.join(le(len(x))+x for x in sorted(raw))))
 def selected(n):
  r=[n]
  while n:n=ctx[n]['window']['selected'];r.append(n)
  return r[::-1]
 prev=bytes(32);old_state=None;old_path=None;reports=[];objects={};paths=[]
 for rev,row in enumerate(ROUTE):
  q=states[row];groups=q['groups'];entries=[];images=[];sizes=[];changes=[];names=[];added=removed=[];common=206
  path=selected(row);assert 206 in path
  if old_path is not None:
   k=0
   while k<min(len(old_path),len(path))and old_path[k]==path[k]:k+=1
   common=old_path[k-1];removed=old_path[k:][::-1];added=path[k:];assert common>=206
  for i,group in enumerate(groups):
   base=group if old_state is None else old_state[i]
   obj,b,rem,add=prior['redo'](base,group,rev);dg=sha(obj);n='shard-'+dg
   entries.append(le(len(group),2)+hx(dg)+le(len(obj),4));images.append(sha(b));sizes.append(len(obj));changes.append([rem,add]);names.append(n)
   assert n not in objects or objects[n]==obj;objects[n]=obj
  raw=b'KBBSH001'+le(rev)+b'\x04'+le(row)+hx(q['id'])+hx(q['root'])+hx(q['sequence'])+le(q['count'])+prev+b''.join(entries)
  manifest=raw+h(raw);assert len(manifest)==801;pin=sha(manifest);objects['manifest-'+pin]=manifest
  row_data=dict(revision=rev,row=row,archiveScope=4,id=q['id'],root=q['root'],sequence=q['sequence'],count=q['count'],checkpointPin=q['checkpointPin'],proofReceipt=proof['receipt'],previous=prev.hex(),digest=pin,verifiedDiskRoot=q['root'],canonicalRows=q['count'],imageDigests=images,archivalOnly=True,currentAdmissionAllowed=False,activeCurrentStateWriteAllowed=False,shardCounts=list(map(len,groups)),canonicalSortedDigest=q['canonical_sorted_digest'],objects=names,objectBytes=sizes,diffCounts=changes,selectedPath=path,pathPin=sha(b"KBVMAP01"+le(len(path))+b"".join(le(t)+hx(headers[t]["hash"])for t in path)),common=common,removed=removed,added=added,localComplement=(row==319))
  reports.append(row_data);prev=h(manifest);old_state=groups;old_path=path
 assert reports[2]['common']==241 and reports[2]['removed']==virtual['largest_reorg']['removed'] and reports[2]['added']==virtual['largest_reorg']['added']
 assert sum(c[0]for c in reports[2]['diffCounts'])==virtual['forward_diff']['remove']==26 and sum(c[1]for c in reports[2]['diffCounts'])==virtual['forward_diff']['add']==29
 assert reports[3]['localComplement'] and reports[4]['common']==316 and reports[4]['removed']==[319] and reports[4]['added']==[320]
 for f in (old,P/'archive-ibd-durable-state/oracle.py',P/'archive-live-smt-depth-virtual/virtual-source-receipt.json',P/'archive-history-bridge/generate.py',P/'archive-live-smt-ibd-state-loopback/ACTUAL-LIVE-SMT-STATE-IBD.json',P/'archive-live-smt-ibd-state-loopback/VERIFICATION.json'):
  if isinstance(f,Path):pins[str(f.relative_to(P))]=sha(f.read_bytes())
 actual=P/'archive-live-smt-ibd-state-loopback/ACTUAL-LIVE-SMT-STATE-IBD.json';observed=json.loads(actual.read_text());assert sha(actual.read_bytes())=='55fd30c3c52613ab2cdca5b0e55dea471b7abcc4e22fb3d4bbcb3448a84ff580' and observed['wire_smt_and_state_same_running_native_process'] and len(observed['events'])==459
 return dict(scope='actual original archived virtual milestones and local-complement sibling only, skip-PoW; no current state authority',archive_sha256=prior['SHA_ARCHIVE'],source_sha256=pins,actual_source_capture_sha256=sha(actual.read_bytes()),actual_prior_proof_receipt=proof['receipt'],route=ROUTE,virtual_reference_digest=virtual['digest'],proof_source=proof['sourcePin'],generations=reports,immutable_objects={n:sha(b)for n,b in sorted(objects.items())}),objects
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--check',action='store_true');p.add_argument('--emit',type=Path);a=p.parse_args();d,objs=build();text=json.dumps(d,indent=2,sort_keys=True)+'\n';file=H/'oracle.json'
 if a.check:assert file.read_text()==text
 else:file.write_text(text)
 if a.emit:
  a.emit.mkdir(parents=True)
  for n,v in objs.items():(a.emit/n).write_bytes(v)
 print('Independent exact scope4 original milestones',[(x['row'],x['count'],x['digest'])for x in d['generations']],len(objs),'unique immutable objects',flush=True)
