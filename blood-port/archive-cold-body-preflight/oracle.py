"""Regenerate only the genuine original header/transaction preimages needed here."""
from pathlib import Path
import json,gzip,hashlib,runpy
def generate(source,out):
 p=source/'testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz';assert hashlib.sha256(p.read_bytes()).hexdigest()=='b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970'
 with gzip.open(p,'rt')as f:
  assert json.loads(next(f))['skip_proof_of_work'];B=[json.loads(next(f))for _ in range(665)]
 q=runpy.run_path(str(source/'blood-port/historical-transaction-replay-later/generate_vectors.py'),run_name='canonical_only');arr=lambda b:'['+','.join(map(str,b))+']'
 rows=[];s=['namespace kaspa.archive_virtual_selection','priv fn actual_preflight_input(row:u64)->ColdBodyInput{']
 for row in [656,657,660,661,664]:
  b=B[row];h=b['header'];head=q['hb'](h);tx=[q['full'](x)for x in b['transactions']]
  assert hashlib.blake2b(head,key=b'BlockHash',digest_size=32).hexdigest()==h['hash']
  hs=[q['txhash'](x)for x in b['transactions']];assert q['body']['merkle'](hs).hex()==h['hashMerkleRoot']
  rows.append(dict(row=row,id=h['hash'],merkle=h['hashMerkleRoot'],state=h['utxoCommitment'],sequence=h['acceptedIdMerkleRoot'],header_sha256=hashlib.sha256(head).hexdigest(),body_sha256=[hashlib.sha256(x).hexdigest()for x in tx],tx_count=len(tx),reward=[x['value']for x in b['transactions'][0]['outputs']]))
  s.append(f'if row=={row}{{return ColdBodyInput{{header:{arr(head)},body:['+','.join(arr(x)for x in tx)+']}}')
 s.append('ColdBodyInput{header:[],body:[]} }')
 (out/'vectors.blood').write_text('\n'.join(s)+'\n')
 assert rows[2]['state']==rows[3]['state']and rows[2]['sequence']==rows[3]['sequence']and rows[2]['merkle']!=rows[3]['merkle']and rows[2]['id']!=rows[3]['id']
 assert rows[3]['id']=='ba9d1e6a1376dc0f85b87713a92029349b5169a0bed3db106ec2332352c7d10c'
 assert rows[2]['reward']==rows[3]['reward']==[44000000001]
 (out/'vectors.json').write_text(json.dumps(rows,indent=2)+'\n')
 # Minimal independently checked archive roster addition in staged copy
 # only: one new known child identity and its actual singleton merge edge.
 assert B[661]['header']['parentsByLevel'][0]==[B[657]['header']['hash']]
 return rows
