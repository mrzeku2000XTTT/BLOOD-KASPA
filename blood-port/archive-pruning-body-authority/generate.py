"""Independent exact selected coinbase UTXO roster for the real archive pruning point."""
from pathlib import Path
import gzip,json,hashlib,sys
HERE=Path(__file__).resolve().parent;PORT=HERE.parent;ROOT=PORT.parent
A=ROOT/'testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz'
assert hashlib.sha256(A.read_bytes()).hexdigest()=='b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970'
P=PORT/'archive-pruning-finality-authority/source-receipt.json';P0=PORT/'genesis-coinbase-archive-extended/source-receipt.json';H=PORT/'archive-history-bridge/fixture-manifest.json'
pr=json.load(open(P));old=json.load(open(P0));hist=json.load(open(H));assert old['source_sha256']==hist['archive_sha256']==pr['source_sha256']
with gzip.open(A,'rt') as f:conf=json.loads(next(f));b=[json.loads(next(f)) for _ in range(321)]
F={x['row']:x for x in old['frames']};le=lambda x,n=8:x.to_bytes(n,'little');hx=bytes.fromhex
source=hx(pr['pins']['1200']);sha=lambda v:hashlib.sha256(v).digest()
point=206;cur=point;rows=[];chain=[]
while cur:
    fr=F[cur];sp=fr['selected_parent'];assert fr['id']==b[cur]['header']['hash'];chain.append(cur)
    tx=b[sp]['transactions'][0];assert len(b[sp]['transactions'])==1;assert len(tx['outputs'])==fr['accepted_output_count']
    for j,o in enumerate(tx['outputs']):
        raw=hx(o['scriptPublicKey']);script=raw[2:];version=int.from_bytes(raw[:2],'big');assert o['covenant'] is None
        rows.append(hx(fr['accepted_coinbase_id'])+le(j,4)+le(fr['daa_score'])+le(o['value'])+b'\x01'+le(version,2)+le(len(script))+script)
    cur=sp
f=F[point];assert f['utxo_count']==len(rows);hh=b[point]['header'];assert f['utxo_root']==hh['utxoCommitment'] and f['sequence']['sequence_commit']==hh['acceptedIdMerkleRoot']
# Exact prior independent MuHash commitment. Independent accepted row digest in
# original selected-chain order, no Blood output used for expected vector.
digest=sha(b'KBPBOD01'+source+le(point)+hx(hh['hash'])+hx(hh['utxoCommitment'])+hx(hh['acceptedIdMerkleRoot'])+le(len(rows))+b''.join(le(len(x))+x for x in rows))
seg=pr['scenarios'][0]['segment'];assert seg[0]==point and len(seg)==68
# Independently derive virtual, double-depth and known previous pruning point
# from actual retained source prefix320, fixed F200 and genesis local point.
ids={h['header']['hash']:j for j,h in enumerate(b)};score=lambda j:b[j]['header']['blueScore']
parents={j:max((ids[x] for x in r['header']['parentsByLevel'][0]),key=lambda k:(int(b[k]['header']['blueWork'],16),b[k]['header']['hash'])) for j,r in enumerate(b) if j}
def path(row):
    r=[row]
    while row:row=parents[row];r.append(row)
    return r[::-1]
def depth(sp,s):
 if s<200:return 0
 eligible=[r for r in path(sp) if score(r)<s-200];return eligible[-1] if eligible else 0
vf=depth(320,score(320)+1);vff=depth(parents[vf],score(vf)) if vf else 65535
receipt=dict(source=source.hex(),point=point,id=hh['hash'],root=hh['utxoCommitment'],sequence=hh['acceptedIdMerkleRoot'],rows=len(rows),accepted_chain=chain,snapshot_digest=digest.hex(),segment=seg,known_body_prefix=321,local_vf=vf,local_vff=vff,known_tip=320,header_source_rows=1200,body_status_missing=[402,602],prior_source_receipts={x.name:sha(x.read_bytes()).hex() for x in [P,P0,H]})
# Local names fixed above include source-receipt.json collision; explicitly domain label.
receipt['prior_source_receipts']={str(x.relative_to(PORT)):sha(x.read_bytes()).hex() for x in [P,P0,H]}
receipt['source_files']={x:sha((PORT/x).read_bytes()).hex() for x in ['archive-pruning-finality-authority/authority.blood','archive-pruning-finality-authority/source.blood','archive-history-bridge/bridge.blood','genesis-coinbase-archive-extended/replay.blood','archive-ordinary-replay-later/replay.blood','utxo-state/state.blood','utxo-commitment/commitment.blood']}
receipt['fixture_source_sha256']=sha((PORT/'archive-history-bridge/fixtures_tests.blood').read_bytes()).hex()
text=json.dumps(receipt,indent=2)+'\n';r=HERE/'source-receipt.json'
if '--check' in sys.argv:assert r.read_text()==text
else:r.write_text(text)
print('real pruning point206',len(rows),'accepted-past UTXOs',digest.hex(),'local VF/VFF',vf,vff)
