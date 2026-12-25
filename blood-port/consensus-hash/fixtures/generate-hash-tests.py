#!/usr/bin/env python3
"""Pure stdlib golden fixture builder; digest independent of Blood code."""
from pathlib import Path
import hashlib,json
root=Path(__file__).resolve().parent
hsh=lambda data:hashlib.blake2b(data,digest_size=32,key=b'BlockHash').digest()
blist=lambda data:'['+','.join(map(str,data))+']'
def header(h):
    vs=[f'{k}: '+(blist(bytes.fromhex(v)) if isinstance(v,str) else str(v)) for k,v in h.items() if k!='levels']
    vs += ['level_counts: '+blist([len(level) for level in h['levels']]), 'parents: '+blist(b''.join(bytes.fromhex(x) for level in h['levels'] for x in level))]
    return 'kaspa.header.Header {'+', '.join(vs)+'}'
src=['namespace kaspa.hash','']
fixtures=json.loads((root/'header-vectors.json').read_text())
for row in fixtures:
    h=row['header']; p=bytes.fromhex(row['preimage_hex']); expected=bytes.fromhex(row['blake2b_hash'])
    assert hsh(p)==expected
    call='header_hash(h)' if row['override_timestamp'] is None else f'header_hash_override(h, {row["override_timestamp"]}, {row["override_nonce"]})'
    src+= [f'test "{row["name"]}" {{',f'    let h = {header(h)}',f'    let .Some(actual) = {call} else {{ assert false; return }}',f'    let expected: Vec<u8> = {blist(expected)}','    assert actual == expected','}','']
boundary=[]
for n in [0,1,9,127,128,129,255,256,257,1024]:
    data=bytes((i*31+7)%256 for i in range(n)); expected=hsh(data)
    boundary.append(dict(length=n,input_hex=data.hex(),expected_digest=expected.hex()))
    src += [f'test "keyed block hash {n} bytes" {{',f'    let data: Vec<u8> = {blist(data)}',f'    let .Some(actual) = block_hash(data) else {{ assert false; return }}',f'    let expected: Vec<u8> = {blist(expected)}','    assert actual == expected','}','']
(root/'hash-boundary-vectors.json').write_text(json.dumps(boundary,indent=2)+'\n')
(root.parent/'hash_tests.blood').write_text('\n'.join(src)+'\n')
print(f'Generated {len(fixtures)} header digest fixtures and {len(boundary)} keyed digest boundaries')
