"""Generate offline tests from the existing public-data header vector files."""
import json,hashlib
from pathlib import Path
here=Path(__file__).resolve().parent
raw=json.loads((here.parent/'consensus-header/fixtures/header-vectors.json').read_text())
live=json.loads((here.parent/'live-header-fixtures/fixtures/expected-vectors.json').read_text())
def arr(b):return '['+','.join(map(str,b))+']'
lines=['namespace kaspa.header','']
def case(name,blob,digest,good=True,fields=None):
    blob=bytes.fromhex(blob);digest=bytes.fromhex(digest)
    lines.extend([f'test "{name}" {{',f'    let data: Vec<u8> = {arr(blob)}'])
    if good:
        assert hashlib.blake2b(blob,key=b'BlockHash',digest_size=32).digest()==digest
        lines.extend(['    let .Some(h) = parse_preimage(data) else { assert false; return }'])
        if fields:
            for field in ('version','timestamp','daa_score'):
                lines.append(f'    assert h.{field} == {fields[field]}')
        lines.extend(['    let .Some(reencoded) = preimage(h) else { assert false; return }','    assert reencoded == data',f'    assert matches_preimage_hash(data,{arr(digest)})'])
    else:
        assert hashlib.blake2b(blob,key=b'BlockHash',digest_size=32).digest()!=digest
        lines.append(f'    assert !matches_preimage_hash(data,{arr(digest)})')
    lines.append('}')
for x in raw:case(x['name'],x['preimage_hex'],x['blake2b_hash'])
for n,x in enumerate(live):case('captured_TN10_'+str(n),x['preimage_hex'],x['hash'],not x.get('rejected_incomplete_projection',False),x)
genesis=bytes.fromhex(raw[0]['preimage_hex'])
lines.extend(['fn genesis_bytes() -> Vec<u8> { '+arr(genesis)+' }',
'test "all truncated prefixes rejected" {',
'    let data = genesis_bytes()',
'    for n in 0..data.len() {',
'        let prefix: Vec<u8> = []',
'        for i in 0..n { prefix.push(data[i]) }',
'        assert parse_preimage(prefix) is .None',
'    }','}',
'test "reject trailing bytes" { let data = genesis_bytes(); data.push(0); assert parse_preimage(data) is .None }',
'test "reject excessive parent level count" { let data = genesis_bytes(); data[2] = 0; data[3] = 1; assert parse_preimage(data) is .None }',
'test "reject work length above uint192" { let data = genesis_bytes(); data[142] = 25; assert parse_preimage(data) is .None }',
'test "reject leading zero blue work encoding" { let data = genesis_bytes(); let bad: Vec<u8> = []; for i in 0..150 { bad.push(data[i]) }; bad[142] = 1; bad.push(0); for i in 150..data.len() { bad.push(data[i]) }; assert parse_preimage(bad) is .None }'])
(here/'parser_tests.blood').write_text('\n'.join(lines)+'\n')
