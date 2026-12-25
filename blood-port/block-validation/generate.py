"""Independent fixture expected values from archived TN10 data and previously validated Python PoW oracle."""
from pathlib import Path
import argparse, hashlib, json, runpy, sys
HERE=Path(__file__).resolve().parent

def generate():
    # Recheck the prior oracle including its published known-answer vectors and checked-in fixtures.
    # Its --check path reads existing artifacts only and computes all known proofs, no network.
    src=HERE.parent/'pow-validation'/'generate.py'
    old=sys.argv
    try:
        sys.argv=[str(src),'--check']
        oracle=runpy.run_path(str(src),run_name='pow_fixture_oracle')
    finally:sys.argv=old
    hb,proof,decode=oracle['header_bytes'],oracle['pow_value'],oracle['decode']
    cap=HERE.parent/'live-header-fixtures'/'fixtures'/'tn10-getblocks.json'
    data=json.loads(cap.read_text())['capture']['response']['blocks']
    def hsh(data):return hashlib.blake2b(data,digest_size=32,key=b'BlockHash').digest()
    def arr(x):return '['+','.join(map(str,x))+']'
    def fixture(name,pre,claim,now,expected):
        return f'''test "{name}" {{
    let bytes: Vec<u8>={arr(pre)}
    let identity: Vec<u8>={arr(claim)}
    assert validate_preimage(bytes,identity,tn10_limits({now}))=={expected}
}}
'''
    lines=['// Generated offline from canonical archived public headers; never searches for a nonce.',
           'namespace kaspa.block_validation','']
    record=[]
    for i,b in enumerate(data):
        h=b['header']
        preimage=hb(h)
        claim=bytes.fromhex(b['verboseData']['hash'])
        assert hsh(preimage)==claim
        stamp=int(h['timestamp'])
        parents=h['parents'][0]['parentHashes']
        assert h['version']==2 and 0<len(parents)<=16 and ('fe'*32 not in parents)
        pre=hsh(hb(h,True))
        pow_le,attempts=proof(pre,stamp,int(h['nonce']))
        value=int.from_bytes(pow_le,'little')
        assert value<=decode(h['bits'])
        level=max(250-value.bit_length(),0)
        # Exact boundary time equality, not wall-clock dependent.
        now=stamp-132000
        lines.append(fixture(f'archived TN10 {claim.hex()[:12]} exact timestamp boundary and proof level',preimage,claim,now,f'.Accepted({level})'))
        record.append({'id':claim.hex(),'timestamp_ms':stamp,'direct_parents':len(parents),
                       'now_ms':now,'pow_le':pow_le.hex(),'block_level':level,'matrix_attempts':attempts})
        if i==0:
            lines.append(fixture('archive future timestamp plus one millisecond rejected',preimage,claim,now-1,
                                 f'.Rejected(.TimeTooFarIntoTheFuture({stamp},{stamp-1}))'))
            # Same single predetermined changed timestamp used in previous proof suite; unchanged nonce.
            changed=dict(h,timestamp=str(stamp+1))
            mutated=hb(changed); changed_id=hsh(mutated)
            changed_pow,_=proof(pre,stamp+1,int(h['nonce']))
            assert int.from_bytes(changed_pow,'little')>decode(h['bits'])
            lines.append(fixture('archive one fixed changed timestamp invalid proof',mutated,changed_id,now+1,
                                 '.Rejected(.InvalidPoW)'))
            record.append({'negative':'fixed timestamp +1, no nonce search','id':changed_id.hex(),
                           'pow_le':changed_pow.hex(),'original_nonce_unchanged':True,'result':'InvalidPoW'})
            lines.append(fixture('archive stale identity on changed timestamp',mutated,claim,now+1,'.IdentityMismatch'))
    payload={'source':str(cap.relative_to(HERE.parent.parent)),'source_sha256':hashlib.sha256(cap.read_bytes()).hexdigest(),
             'policy':{'version':2,'max_direct_parents':16,'timestamp_deviation_tolerance_sec':132,'max_block_level':250},
             'records':record}
    return '\n'.join(lines)+'\n',json.dumps(payload,indent=2)+'\n'

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--check',action='store_true')
    args=p.parse_args()
    text,manifest=generate()
    for file,data in [(HERE/'archive_tests.blood',text),(HERE/'fixture-manifest.json',manifest)]:
        if args.check:
            if file.read_text()!=data:raise SystemExit('fixture drift '+file.name)
        else:file.write_text(data)
    print('ok: 5 independent archived proof levels, 3 deterministic negative cases')
