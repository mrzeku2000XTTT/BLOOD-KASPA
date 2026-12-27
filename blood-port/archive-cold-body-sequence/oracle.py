"""Independent activity leaves, lane tips, context/payload and full original
sequence fold from actual original parent body and previously reference-bound
parent lane map. No native output is used as oracle."""
from pathlib import Path
import json,gzip,hashlib,runpy
def generate(source,out):
 p=source/'blood-port';archive=source/'testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz'
 assert hashlib.sha256(archive.read_bytes()).hexdigest()=='b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970'
 with gzip.open(archive,'rt')as f:
  assert json.loads(next(f))['skip_proof_of_work'];B=[json.loads(next(f))for _ in range(662)]
 original=runpy.run_path(str(p/'smt-incremental-batch/fixture.py'),run_name='original_lane_oracle')
 old=runpy.run_path(str(p/'historical-transaction-replay-later/generate_vectors.py'),run_name='actual_transactions')
 h=runpy.run_path(str(p/'kip21-smt-proof-stream/generate.py'),run_name='method_oracle')
 b3=h['b3'];branch=h['branch'];le=h['le'];hx=bytes.fromhex
 case=json.loads((p/'archive-qualified-smt-batch/FIXTURES.json').read_text())['case']
 lanes={l['key']:l.copy()for l in case['lanes']};prior,child_step=case['steps']
 for a in prior['edits']:lanes[a['key']]=dict(key=a['key'],tip=a['tip'],score=prior['blue'])
 assert original['canon'](lanes)[0]==prior['canonical_root']
 parent=B[657]['header'];tx=B[657]['transactions'];assert len(tx)==2
 ids=[old['tid'](x)for x in tx]
 actual=json.loads((p/'archive-processed-virtual-commit/FIXTURES.json').read_text())['virtual_657']
 assert [x.hex()for x in ids]==actual['accepted_ids']
 docs=[]
 for row in (660,661):
  child=B[row]['header'];assert child['parentsByLevel'][0]==[parent['hash']]
  ctx=b3('SeqCommitMergesetContext',le(parent['timestamp'])+le(child['daaScore'])+le(child['blueScore']))
  updated=lanes.copy()
  for j,t in enumerate(tx):
   key=b3('SeqCommitLaneKey',hx(t['subnetworkId']));k=key.hex();assert k in lanes
   leaf=b3('SeqCommitActivityLeaf',ids[j]+le(t['version'],2)+le(j,4))
   tip=b3('SeqCommitLaneTip',hx(lanes[k]['tip'])+key+leaf+ctx)
   updated[k]=dict(key=k,tip=tip.hex(),score=child['blueScore'])
  assert sorted((x['key'],x['tip'])for x in updated.values())==sorted((x['key'],x['tip'])for x in child_step['edits'])
  root=hx(original['canon'](updated)[0]);assert root.hex()==child_step['canonical_root']
  work=hx(parent['blueWork']).lstrip(b'\0');payload=b3('PayloadDigest',hx(tx[0]['payload']))
  pl=b3('SeqCommitMinerPayloadLeaf',hx(parent['hash'])+le(len(work))+work+payload)
  pc=branch(ctx,pl);assert pc.hex()==child_step['metadata']['payload']
  sc=B[456]['header'];assert sc['hash']==child_step['metadata']['shortcut']
  sequence=h['seq'](root,pc,hx(parent['acceptedIdMerkleRoot']),hx(sc['acceptedIdMerkleRoot']))
  assert sequence.hex()==child['acceptedIdMerkleRoot']
  docs.append(dict(row=row,id=child['hash'],timestamp=child['timestamp'],selected_timestamp=parent['timestamp'],context=ctx.hex(),lane_root=root.hex(),payload=pc.hex(),shortcut=sc['hash'],sequence=sequence.hex(),accepted_ids=[a.hex()for a in ids]))
 assert docs[0]['context']==docs[1]['context'] and docs[0]['timestamp']!=docs[1]['timestamp'] and docs[0]['sequence']==docs[1]['sequence']
 (out/'vectors.json').write_text(json.dumps(docs,indent=2)+'\n')
 arr=lambda s:'['+','.join(map(str,hx(s)))+']'
 s=['namespace kaspa.archive_virtual_selection','priv struct SeqVector{row:u64,id:Vec<u8>,timestamp:u64,context:Vec<u8>,lane_root:Vec<u8>,payload:Vec<u8>,shortcut:Vec<u8>,sequence:Vec<u8>,accepted_ids:Vec<Vec<u8>>}','priv fn seq_vectors_cold()->Vec<SeqVector>{[']
 for x in docs:
  fields=[f'row:{x["row"]}',f'timestamp:{x["timestamp"]}']+[k+':'+arr(x[k])for k in ['id','context','lane_root','payload','shortcut','sequence']]+['accepted_ids:['+','.join(arr(y)for y in x['accepted_ids'])+']']
  s.append('SeqVector{'+','.join(fields)+'},')
 (out/'vectors.blood').write_text('\n'.join(s+ [']}'])+'\n');return docs
