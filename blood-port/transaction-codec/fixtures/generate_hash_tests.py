"""Offline generation of public-data tests; official upstream vectors and Python hash oracle."""
from pathlib import Path
import hashlib,json,re
from blake3 import blake3
HERE=Path(__file__).resolve().parent
def arr(x):return '['+','.join(str(i) for i in x)+']'
source=(HERE.parent/'tx_tests.blood').read_text()
records=json.loads((HERE/'tx-vectors.json').read_text())
b2=['namespace kaspa.txhash\n']; b3=['namespace kaspa.txhash3\n']
for v in records:
    case=v['case']; t=re.search(r'test "upstream fixture '+str(case)+r' mode 0" \{\n    let t = (.*)\n',source)[1].replace('Tx {','kaspa.txlab.Tx {').replace('Input {','kaspa.txlab.Input {').replace('Output {','kaspa.txlab.Output {')
    def testbuf(namespace,name,fn,expected):
        return f'test "{name}" {{\n    let t = {t}\n    let .Some(actual) = {fn}(t) else {{ assert false; return }}\n    let expected: Vec<u8> = {arr(bytes.fromhex(expected))}\n    assert actual == expected\n}}\n'
    b2.append(testbuf('kaspa.txhash',f'official fixture {case} full hash','full_hash',v['official_hash']))
    assert hashlib.blake2b(bytes.fromhex(v['full_hex']),digest_size=32,key=b'TransactionHash').hexdigest()==v['official_hash']
    if v['version']==0:
        assert hashlib.blake2b(bytes.fromhex(v['identity_or_rest_hex']),digest_size=32,key=b'TransactionID').hexdigest()==v['official_id']
        b2.append(testbuf('kaspa.txhash',f'official fixture {case} v0 id','txid_v0',v['official_id']))
    else:
        b3.append(testbuf('kaspa.txhash3',f'official fixture {case} v1 id','txid_v1',v['official_id']))
# Independent long vectors use the Python blake3 1.0.8 binding and pinned,
# publicly published BLAKE3-team keyed test vectors. No private keys.
official=json.loads((HERE/'official-blake3-vectors.json').read_text())
selected={0,1,63,64,65,1023,1024,1025,2048,2049,3073,4096,4097,8193}
for row in official['cases']:
    n=row['input_len']
    if n not in selected:continue
    expected=bytes.fromhex(row['keyed_hash'])[:32]
    key=official['key'].encode()
    assert blake3(bytes(i%251 for i in range(n)),key=key).digest()==expected
    b3.append(f'test "official BLAKE3 team keyed vector {n} bytes" {{\n    let data: Vec<u8> = []\n    for i in 0..{n} {{ data.push((i%251).to_u8()) }}\n    let .Some(actual) = keyed(data,{arr(key)}) else {{ assert false; return }}\n    let expected: Vec<u8> = {arr(expected)}\n    assert actual == expected\n}}\n')
for domain,fn in [(b'PayloadDigest','payload_digest'),(b'TransactionRest','rest_digest')]:
    for n in [0,64,1025,3073,4097]:
        expected=blake3(bytes(i%251 for i in range(n)),key=domain.ljust(32,b'\x00')).digest()
        b3.append(f'test "Kaspa {domain.decode()} oracle {n} bytes" {{\n    let data: Vec<u8> = []\n    for i in 0..{n} {{ data.push((i%251).to_u8()) }}\n    let .Some(actual) = {fn}(data) else {{ assert false; return }}\n    let expected: Vec<u8> = {arr(expected)}\n    assert actual == expected\n}}\n')
# Pin upstream ZERO_PAYLOAD_DIGEST directly too.
assert blake3(b'',key=b'PayloadDigest'.ljust(32,b'\0')).hexdigest()=='9c0ca2acb45e92ffe6ceb4ae29188b35c82d9676cdd3ce067fd6ccc30a9c4a38'
b3.append('test "reject inconsistent digest lengths" {\n    assert v1_id_digests([1,2],[]).is_none()\n}\n')
(HERE.parent/'blake2_tests.blood').write_text('\n'.join(b2))
(HERE.parent/'blake3_tests.blood').write_text('\n'.join(b3))
print(f'Generated {len(b2)-1} BLAKE2b and {len(b3)-1} BLAKE3 tests, public fixture oracles checked.')
