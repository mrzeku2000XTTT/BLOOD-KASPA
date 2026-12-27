"""Canonical original physical-format row bytes for genuine same-state sibling hashes."""
from pathlib import Path
import json,gzip,hashlib,runpy
def generate(source,out):
 p=source/'blood-port';archive=source/'testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz';assert hashlib.sha256(archive.read_bytes()).hexdigest()=='b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970'
 with gzip.open(archive,'rt')as f:
  assert json.loads(next(f))['skip_proof_of_work'];hs=[json.loads(next(f))['header']for _ in range(662)]
 x=json.loads((p/'archive-qualified-smt-batch/FIXTURES.json').read_text())['case'];m=runpy.run_path(str(p/'smt-incremental-batch/fixture.py'),run_name='independent_canonical_tree')
 lanes={l['key']:l.copy()for l in x['lanes']};prior,child=x['steps']
 for e in prior['edits']:lanes[e['key']]=dict(key=e['key'],tip=e['tip'],score=prior['blue'])
 root,before=m['canon'](lanes);assert root==prior['canonical_root']
 updated={}
 for e in child['edits']:
  lanes[e['key']]=dict(key=e['key'],tip=e['tip'],score=child['blue']);updated[bytes.fromhex(e['key'])]=bytes.fromhex(e['tip'])
 root,after=m['canon'](lanes);assert root==child['canonical_root']
 raw=[];records=[];le=lambda n:n.to_bytes(8,'little');hx=bytes.fromhex
 for row in [660,661]:
  h=hs[row];block=hx(h['hash']);assert h['parentsByLevel'][0]==[hs[657]['hash']]and h['blueScore']==child['blue']
  assert h['acceptedIdMerkleRoot']==hs[660]['acceptedIdMerkleRoot']and h['utxoCommitment']==hs[660]['utxoCommitment']
  rev=(2**64-1-h['blueScore']).to_bytes(8,'big')
  pairs=[(bytes([71,d])+k+rev+block,after.get((d,k),b''))for d,k in sorted(set(before)|set(after))if after.get((d,k))!=before.get((d,k))]
  pairs += [(b'I'+k+rev+block,updated[k])for k in sorted(updated)]
  pairs += [(b'J'+rev+b'\0'+block,bytes([child['max_depth']])+b''.join(sorted(updated)))]
  meta=child['metadata'];pairs +=[(b'L'+block,hx(meta['payload'])+le(meta['count'])+hx(meta['shortcut']))]
  wire=m['wire'](pairs);digest=hashlib.sha256(wire).hexdigest()
  if row==660:assert digest==child['rows_sha256']
  records.append(dict(row=row,id=h['hash'],merkle=h['hashMerkleRoot'],digest=digest,bytes=len(wire),rows=len(pairs),depth=child['max_depth'],branches=child['branches']))
  raw.append(wire);(out/f'candidate-{row}.bin').write_bytes(wire)
 assert records[0]['digest']!=records[1]['digest']and records[0]['merkle']!=records[1]['merkle']and len(raw[0])==len(raw[1])==1290
 (out/'candidate.json').write_text(json.dumps(records,indent=2)+'\n')
 arr=lambda b:'['+','.join(map(str,b))+']'
 s=['namespace kaspa.archive_virtual_selection','priv struct ColdStoragePin{id:Vec<u8>,merkle:Vec<u8>,digest:Vec<u8>,bytes:u64,rows:u64,depth:u64,branches:u64}','priv fn cold_storage_pin(row:u64)->Option<ColdStoragePin>{']
 for x in records:
  fields=[k+':'+arr(hx(x[k]))for k in ('id','merkle','digest')]+[f'{k}:{x[k]}'for k in ('bytes','rows','depth','branches')]
  s.append(f'if row=={x["row"]}{{return .Some(ColdStoragePin{{'+','.join(fields)+'})}')
 s += ['.None}','priv fn original_cold_candidate_rows()->Vec<Vec<u8>>{['+','.join(arr(w)for w in raw)+']}']
 (out/'pins.blood').write_text('\n'.join(s)+'\n')
 return records
