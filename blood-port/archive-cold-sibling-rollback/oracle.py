"""Independent original sibling ordering facts from actual public headers."""
from pathlib import Path
import json,gzip,hashlib,runpy,subprocess
def generate(source,rust,out):
 p=source/'testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz';assert hashlib.sha256(p.read_bytes()).hexdigest()=='b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970'
 with gzip.open(p,'rt')as f:
  assert json.loads(next(f))['skip_proof_of_work'];h=[json.loads(next(f))['header']for _ in range(662)]
 q=runpy.run_path(str(source/'blood-port/historical-transaction-replay-later/generate_vectors.py'),run_name='original_headers')
 for row in [657,660,661]:assert hashlib.blake2b(q['hb'](h[row]),key=b'BlockHash',digest_size=32).hexdigest()==h[row]['hash']
 a,b=h[660],h[661];assert a['parentsByLevel'][0]==b['parentsByLevel'][0]==[h[657]['hash']]
 assert a['blueWork']==b['blueWork']and a['blueScore']==b['blueScore']and a['utxoCommitment']==b['utxoCommitment']and a['acceptedIdMerkleRoot']==b['acceptedIdMerkleRoot']and a['hashMerkleRoot']!=b['hashMerkleRoot']
 winner=max([660,661],key=lambda row:(int(h[row]['blueWork'],16),bytes.fromhex(h[row]['hash'])))
 assert winner==660
 original=rust/'consensus/src/processes/ghostdag/ordering.rs';text=original.read_text();assert 'self.blue_work.cmp(&other.blue_work).then_with(|| self.hash.cmp(&other.hash))' in text
 result=dict(original_ordering_source_sha256=hashlib.sha256(original.read_bytes()).hexdigest(),ancestor=657,canonical=winner,sibling=661,ancestor_id=h[657]['hash'],equal_work=a['blueWork'],canonical_id=a['hash'],sibling_id=b['hash'],canonical_body_merkle=a['hashMerkleRoot'],sibling_body_merkle=b['hashMerkleRoot'],equal_root=a['utxoCommitment'],equal_sequence=a['acceptedIdMerkleRoot'],original_raw_hash_tiebreak=True)
 (out/'oracle.json').write_text(json.dumps(result,indent=2)+'\n');return result
