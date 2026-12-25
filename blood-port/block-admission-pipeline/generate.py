"""Deterministic offline same-block witnesses; no network or nonce search."""
import argparse,contextlib,hashlib,io,json,runpy,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
SRC=HERE.parent/'cli-replay'/'public-tn10-same-block'
sys.dont_write_bytecode=True
def arr(v): return '['+','.join(map(str,v))+']'
def hx(x):return bytes.fromhex(x)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def totals(v):
    c,t,s=v
    return f'kaspa.block_body_validation.Totals {{compute:{c},transient:{t},storage_commitment:{s}}}'
def generate():
    # Independent canonical serialization, signed transaction full hashes and
    # actual block Merkle roots, using existing Python oracle.
    check=runpy.run_path(str(HERE.parent/'cli-replay'/'smoke_same_block.py'),run_name='same_block_reference')
    rows=check['check']()
    raw_source=json.loads((SRC/'source.json').read_text())['blocks']
    body=runpy.run_path(str(HERE.parent/'block-body-validation'/'generate.py'),run_name='body_reference')
    header=runpy.run_path(str(HERE.parent/'header-consensus-pipeline'/'generate.py'),run_name='header_reference')
    # Reconfirm prior proof test vectors, then independently check every fixed
    # public block here. Exactly one computation per immutable header.
    old=sys.argv
    try:
        sys.argv=['pow-oracle','--check']
        with contextlib.redirect_stdout(io.StringIO()):
            pow_oracle=runpy.run_path(str(HERE.parent/'pow-validation'/'generate.py'),run_name='proof_reference')
    finally:sys.argv=old
    def proof(h):
        pre=header['digest'](header['encode'](dict(h,timestamp=0,nonce=0)))
        value,attempts=pow_oracle['pow_value'](pre,int(h['timestamp']),int(h['nonce']))
        n=int.from_bytes(value,'little')
        return value,attempts,n<=pow_oracle['decode'](h['bits']),max(250-n.bit_length(),0)
    lines=['// Generated from ten complete same-block public TN10 fixtures, no search.',
           'namespace kaspa.block_admission']
    report=[]
    for i,(d,b) in enumerate(zip(rows,raw_source)):
        h=b['header']; assert header['encode'](h).hex()==d['header_hex']
        v,attempts,good,level=proof(h); assert good
        mass=body['sums']([check['transaction'](t) for t in b['transactions']])
        lines.append(f'''fn public_{i}() -> Fixture {{
    Fixture {{pre:{arr(hx(d['header_hex']))}, identity:{arr(hx(d['hash']))},
        body:[{','.join(arr(hx(x)) for x in d['tx_preimages'])}],
        root:{arr(hx(d['root']))},now_ms:{d['now_ms']},totals:{totals(mass)}}}
}}
test "archived same-block {d['hash'][:12]} exact body and actual PoW, missing ancestor" {{
    expect_missing_context(public_{i}())
}}''')
        report.append(dict(identity=d['hash'],root=d['root'],transactions=d['transaction_count'],totals=mass,
            pow_le=v.hex(),matrix_attempts=attempts,proof_level=level,expect='Incomplete: body accepted, actual header isolation passed, missing predecessor context'))
    assert len(report)==10
    # Keep the prior fixed synthetic context and same independently authored
    # coinbase. The nonce is zero, selected a priori; it is not varied/search.
    h=header['synth'](10100,0)
    tx=body['tx'](v=1,subnet=body['CB'],inputs=[],payload='010203')
    h['hashMerkleRoot']=body['root']([tx]).hex()
    preimage=header['encode'](h); identity=header['digest'](preimage)
    value,attempts,good,level=proof(h); assert not good
    changed=dict(tx,payload='010204')
    changed_root=body['root']([changed])
    lines.append(f'''fn synthetic() -> Fixture {{
    Fixture {{pre:{arr(preimage)},identity:{arr(identity)},
        body:[{arr(body['full'](tx))}],root:{arr(hx(h['hashMerkleRoot']))},
        now_ms:10100,totals:{totals(body['sums']([tx]))}}}
}}
fn changed_body() -> Vec<Vec<u8>> {{[{arr(body['full'](changed))}]}}
fn changed_root() -> [u8;32] {{{arr(changed_root)}}}''')
    manifest=dict(network='kaspa-testnet-10',source=str((SRC/'source.json').relative_to(HERE.parent.parent)),
        source_sha256=sha(SRC/'source.json'),vectors_sha256=sha(SRC/'vectors.json'),
        records=report,fixed_synthetic=dict(identity=identity.hex(),root=h['hashMerkleRoot'],nonce=0,
            pow_le=value.hex(),matrix_attempts=attempts,passed_proof=False,changed_body_root=changed_root.hex(),
            scope='Body isolation and context-only derived checks pass; actual proof fails'))
    return '\n\n'.join(lines)+'\n',json.dumps(manifest,indent=2)+'\n'
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--check',action='store_true');args=p.parse_args()
    for name,data in zip(['fixture_tests.blood','fixture-manifest.json'],generate()):
        f=HERE/name
        if args.check:
            if f.read_text()!=data: raise SystemExit('fixture drift: '+name)
        else: f.write_text(data)
    print('ok: 10 independent public same-block identities, body roots, masses and proof checks; 1 fixed negative synthetic proof')
