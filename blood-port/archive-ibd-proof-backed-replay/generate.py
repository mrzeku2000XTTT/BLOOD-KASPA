#!/usr/bin/env python3
"""Independent original archive range, local complement and exact expected
body-state roots. No transfer-response bytes in local consumer input."""
import argparse,gzip,json,hashlib
from pathlib import Path
H=Path(__file__).resolve().parent;P=H.parent;R=P.parent
A=R/'testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz'
ARC='b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970'
CTX=P/'archive-context-windows/source-receipt.json';CTX_SHA='f9a979ba652f1972ac7eb6bea7d4c3c2e31a3d79c073c3f14b96fef8165ec1c4'
sha=lambda b:hashlib.sha256(b).hexdigest();le=lambda n,w=8:n.to_bytes(w,'little')
assert sha(A.read_bytes())==ARC and sha(CTX.read_bytes())==CTX_SHA
with gzip.open(A,'rt') as f:params=json.loads(next(f));rows=[json.loads(next(f))['header']for _ in range(1200)]
assert params['skip_proof_of_work'] and params['blockrate']['ghostdag_k']==20
def header(h):
 work=bytes.fromhex(h['blueWork']).lstrip(b'\0');levels=h['parentsByLevel']
 return le(h['version'],2)+le(len(levels))+b''.join(le(len(q))+b''.join(bytes.fromhex(x)for x in q)for q in levels)+b''.join(bytes.fromhex(h[k])for k in ('hashMerkleRoot','acceptedIdMerkleRoot','utxoCommitment'))+le(h['timestamp'])+le(h['bits'],4)+le(h['nonce'])+le(h['daaScore'])+le(h['blueScore'])+le(len(work))+work+bytes.fromhex(h['pruningPoint'])
ids=[bytes.fromhex(h['hash'])for h in rows];raw=[header(h)for h in rows];idx={x:i for i,x in enumerate(ids)}
assert len(idx)==1200 and all(hashlib.blake2b(h,key=b'BlockHash',digest_size=32).digest()==i for i,h in zip(ids,raw))
source_pin=sha(b'KBPFAU01'+le(1200)+b''.join(i+le(len(h))+h for i,h in zip(ids,raw)))
assert source_pin=='6433399f4bb735394818ce02a6cd92453231846e7685a72791a26cb9398abf25'
past=[];parents=[];selected=[];merges=[];key=lambda j:(int(rows[j]['blueWork'],16),ids[j])
for j,h in enumerate(rows):
 ps=[idx[bytes.fromhex(x)]for x in h['parentsByLevel'][0]] if j else []
 assert all(i<j for i in ps);p=1<<j
 for q in ps:p|=past[q]
 past.append(p);parents.append(ps)
 sp=max(ps,key=key)if ps else None;selected.append(sp)
 merge=([sp]+sorted([q for q in range(j)if p>>q&1 and not(past[sp]>>q&1)],key=key))if ps else []
 assert len(merge)<=21;merges.append(merge)
low,high=206,320;chain=[];j=high
while j!=low:chain.append(j);j=selected[j];assert j is not None and j>=low
chain.reverse();order=[]
for j in chain:order.extend(q for q in merges[j] if not(past[low]>>q&1))
order.append(high)
assert len(chain)==41 and len(order)==len(set(order))==115 and set(order)=={j for j in range(high+1)if past[high]>>j&1 and not(past[low]>>j&1)}
local=[j for j in range(1,high+1)if j not in set(order)]
assert len(local)==205 and len(set(local)&set(order))==0
ctx=json.loads(CTX.read_bytes());bodies={}
for i,s in enumerate(ctx['source_rows'],1):
 assert bytes.fromhex(s['id'])==ids[i] and bytes.fromhex(s['header_preimage'])==raw[i]
 if i in local:bodies[i]=bytes.fromhex(s['body_wire'])
# Header source remains external independently pinned archive; body
# complement contains no body of the observed 115 rows.
blob=b'KBALOC01'+le(len(ids),4)+b''.join(i+le(len(h),4)+h for i,h in zip(ids,raw))+le(len(local),2)+b''.join(le(j,2)+le(len(bodies[j]),4)+bodies[j] for j in local)
whole=ctx['frames'][319];point=json.loads((P/'archive-pruning-body-authority/source-receipt.json').read_text())
assert point['id']==ids[low].hex() and point['source']==source_pin
manifest={'scope':'Original Custom450 skip-PoW archive only; 115 real observed bodies excluded from independently pinned local complement input','archive_sha256':ARC,'source_context_receipt_sha256':CTX_SHA,'source_header_pin':source_pin,'low_row':low,'high_row':high,'low_id':ids[low].hex(),'high_id':ids[high].hex(),'selected_steps':chain,'ordered_received_rows':order,'local_complement_rows':local,'local_complement_body_count':len(local),'local_file_bytes':len(blob),'local_file_sha256':sha(blob),'low_state_count':point['rows'],'low_root':point['root'],'low_sequence':point['sequence'],'low_snapshot_pin':point['snapshot_digest'],'high_root':whole['declared_utxo_root'],'high_sequence':whole['declared_sequence_root'],'expected_body_batch_counts':[99,16]}
a=argparse.ArgumentParser();a.add_argument('--check',action='store_true');a.add_argument('--emit',type=Path);x=a.parse_args()
s=json.dumps(manifest,indent=2)+'\n';f=H/'fixture-manifest.json'
if x.check:assert f.read_text()==s
else:f.write_text(s)
if x.emit:x.emit.mkdir(parents=True,exist_ok=True);(x.emit/'local-complement.bin').write_bytes(blob)
print('positive archival selected chain',len(chain),'received',len(order),'local complement',len(local),'local file SHA',sha(blob),'point snapshot',point['snapshot_digest'])
