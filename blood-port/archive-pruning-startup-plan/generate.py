"""Independent canonical archived pruning-startup plan bytes from original source.
No Blood execution output used; newly derived physical keys/values, context membership
and exact byte receipt are checked against prior independent actual source records.
"""
from pathlib import Path
import hashlib,json,gzip,sys,runpy
HERE=Path(__file__).resolve().parent;PORT=HERE.parent;ROOT=PORT.parent
A=ROOT/'testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz';assert hashlib.sha256(A.read_bytes()).hexdigest()=='b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970'
P=PORT/'archive-pruning-body-authority';W=PORT/'full-window-history-authority/source-receipt.json';C=PORT/'archive-context-windows/source-receipt.json'
# Existing independent body-state generator yields raw accepted UTXO records.
oldargv=sys.argv;sys.argv=[str(P/'generate.py'),'--check'];x=runpy.run_path(str(P/'generate.py'));sys.argv=oldargv
r=json.load(open(P/'source-receipt.json'));c=json.load(open(C));w=json.load(open(W));
assert r['point']==206 and r['rows']==198
with gzip.open(A,'rt') as f:cfg=json.loads(next(f));blocks=[json.loads(next(f)) for _ in range(321)]
assert cfg['skip_proof_of_work']
le=lambda n,k=8:n.to_bytes(k,'little');hx=bytes.fromhex;sha=lambda b:hashlib.sha256(b).digest();blob=lambda v:le(len(v))+v
point=206;h=blocks[point]['header'];a=c['frames'][point-1];z=w['archive_claims']['320'];
def hp(h):
    work=hx(h['blueWork']).lstrip(b'\0');l=h['parentsByLevel'];return le(h['version'],2)+le(len(l))+b''.join(le(len(x))+b''.join(hx(p) for p in x) for x in l)+b''.join(hx(h[k]) for k in ('hashMerkleRoot','acceptedIdMerkleRoot','utxoCommitment'))+le(h['timestamp'])+le(h['bits'],4)+le(h['nonce'])+le(h['daaScore'])+le(h['blueScore'])+le(len(work))+work+hx(h['pruningPoint'])
raw=hp(h);assert hashlib.blake2b(raw,key=b'BlockHash',digest_size=32).hexdigest()==r['id']==a['id'] and not a['pow_meets_target']
assert a['bits']==h['bits']==a['window']['target']['bits'] and a['window']['daa_score']==h['daaScore']
assert len(a['window']['difficulty_samples'])==32 and len(a['window']['pmt_samples'])==20
# Current bincode storage value encodes amount, version,length,script,DAA,coinbase,Option tag; pruning prefix11.
phy=[]
for rawrow in x['rows']:
    id=rawrow[:32];ix=int.from_bytes(rawrow[32:36],'little');daa=rawrow[36:44];amt=rawrow[44:52];coin=rawrow[52:53];vers=rawrow[53:55];ln=rawrow[55:63];script=rawrow[63:];assert int.from_bytes(ln,'little')==len(script) and coin==b'\x01'
    key=b'\x0b'+id+le(ix,max(1,(ix.bit_length()+7)//8));value=amt+vers+ln+script+daa+coin+b'\0';phy.append((key,value,rawrow))
phy.sort();assert len(set(k for k,v,_ in phy))==198
roster=lambda rs:le(len(rs))+b''.join(le(j)+hx(blocks[j]['header']['hash']) for j in rs)
# Every segment and history row within body-backed prefix. No PK/position/sync flag writes.
body=b'KBPRST01'+le(1)+hx(r['source'])+hx(r['snapshot_digest'])+le(206)+le(1199)+le(320)+hx(r['id'])+hx(r['root'])+hx(r['sequence'])+hx(blocks[0]['header']['hash'])+blob(raw)
body+=hx(a['context_hash'])+le(a['bits'])+le(a['window']['daa_score'])+le(a['window']['pmt'])+le(a['block_level'])+hx(a['evaluated_pow_le'])+hx(z['proof_pin'])+hx(w['archive_header_identity_pin'])
body+=roster(a['window']['difficulty_samples'])+roster(a['window']['pmt_samples'])+roster([0,206])+roster(r['segment'])
physical=le(len(phy))+b''.join(blob(k)+blob(v) for k,v,_ in phy)
body+=physical+b'\x01\x01\x00';pin=sha(body);wire=body+pin
receipt=dict(scope='Original archived skip-PoW checkpoint, non-skip proof gate refuses',archive_sha256=hashlib.sha256(A.read_bytes()).hexdigest(),point=206,sink=1199,known_tip=320,point_header_sha256=sha(raw).hex(),
 source=r['source'],snapshot_pin=r['snapshot_digest'],root=r['root'],sequence=r['sequence'],window_source=w['archive_header_identity_pin'],window_pin=z['proof_pin'],point_bits=a['bits'],point_daa=a['window']['daa_score'],point_pmt=a['window']['pmt'],point_daa_count=32,point_pmt_count=20,
 physical_count=len(phy),physical_digest=sha(physical).hex(),checkpoint_pin=pin.hex(),wire_bytes=len(wire),wire_sha256=sha(wire).hex(),first_key=phy[0][0].hex(),first_value=phy[0][1].hex(),first_utxo_preimage=phy[0][2].hex(),live_adoption=False,
 prior_receipts={str(f.relative_to(PORT)):sha(f.read_bytes()).hex() for f in [P/'source-receipt.json',W,C]},source_files={f:sha((PORT/f).read_bytes()).hex() for f in ['archive-pruning-body-authority/authority.blood','archive-pruning-finality-authority/authority.blood','archive-context-windows/archive.blood','full-window-history-authority/authority.blood','pruning-proof-authentication/derive.blood','storage-codec/key.blood','storage-value/value.blood']})
# Independent exact small framing fixture for VM, actual wire checked natively.
for name,text in [('source-receipt.json',json.dumps(receipt,indent=2)+'\n')]:
 p=HERE/name
 if '--check'in sys.argv:assert p.read_text()==text
 else:p.write_text(text)
print('canonical archival startup plan:',len(wire),'bytes',pin.hex(),'physical rows',len(phy))
