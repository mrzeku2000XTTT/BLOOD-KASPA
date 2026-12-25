"""Independent standard-library byte packer using known static upstream tests.
Only synthetic Rust fixtures; no UTXO data, signatures, network or keys."""
import pathlib, json, hashlib, re, struct
from blake3_fixture import keyed
HERE=pathlib.Path(__file__).resolve().parent
RUST=HERE.parent.parent/'kaspa-blood-port-reference/consensus/core/src/hashing/tx.rs'
def p(width,n): return int(n).to_bytes(width,'little')
def arr(b): return '['+','.join(str(x) for x in b)+']'
def vbytes(b): return p(8,len(b))+b
def fixture(version=0, ins=[], outs=[], lock=0, subnet=0, gas=0, payload=b'', mass=0):
    return dict(version=version,inputs=ins,outputs=outs,lock_time=lock,subnet=bytes([subnet])+bytes(19),gas=gas,payload=payload,storage_mass=mass)
def reference(t,mode):
    full=mode==0; v=t['version']; b=p(2,v)+p(8,len(t['inputs']))
    for i in t['inputs']:
        b += i[0]+p(4,i[1])+vbytes(i[2] if full else b'')
        if full and v==0:b += p(1,i[4])
        b+=p(8,i[3])
        if full and v==1:b+=p(2,i[5])
    b+=p(8,len(t['outputs']))
    for o in t['outputs']:
        b+=p(8,o[0])+p(2,o[1])+vbytes(o[2])+(b'\x00' if v==1 else b'')
    b+=p(8,t['lock_time'])+t['subnet']+p(8,t['gas'])+vbytes(b'' if mode==2 else t['payload'])
    if full and (v==1 or t['storage_mass']):b+=p(8,t['storage_mass'])
    return b
i=(bytes(32),2,b'\x01\x02',7,5,0)
j=(bytes.fromhex('59b3d6dc6cdc660c389c3fdb5704c48c598d279cdf1bab54182db586a4c95dd5'),2,b'\x01\x02',7,5,0)
o=(1564,7,bytes(range(1,6)))
cases=[fixture(),fixture(ins=[i]),fixture(ins=[i],outs=[o]),fixture(ins=[i],outs=[o],lock=54,gas=3),fixture(ins=[j],outs=[o],lock=54,gas=3),fixture(outs=[o],lock=54,subnet=1,gas=3),fixture(ins=[j],outs=[o],lock=54,subnet=2,gas=3),fixture(ins=[j],outs=[o],lock=54,subnet=2,gas=3,payload=b'\1\2\3'),fixture(ins=[j],outs=[o],lock=54,subnet=2,gas=3,payload=b'\1\2\3',mass=5),fixture(version=1,ins=[j],outs=[o],lock=54,subnet=2,gas=3,payload=b'\1\2\3')]
for sigops,budget in [(0,111),(0,222),(111,0),(222,0)]:cases.append(fixture(version=1,ins=[(bytes(32),0,b'',0,sigops,budget)]))
upstream=re.findall(r'expected_id:\s*"([0-9a-f]{64})",\s*expected_hash:\s*"([0-9a-f]{64})"',RUST.read_text())
assert len(upstream)==len(cases)==14
def digest(b,domain):return hashlib.blake2b(b,digest_size=32,key=domain).hexdigest()
def blood_tx(t):
    ins=['Input {transaction_id: '+arr(i[0])+', index: '+str(i[1])+', signature_script: '+arr(i[2])+', sequence: '+str(i[3])+', sigops: '+str(i[4])+', budget: '+str(i[5])+'}' for i in t['inputs']]
    outs=['Output {value: '+str(o[0])+', script_version: '+str(o[1])+', script: '+arr(o[2])+', has_covenant: false}' for o in t['outputs']]
    return f"Tx {{version: {t['version']}, inputs: [{','.join(ins)}], outputs: [{','.join(outs)}], lock_time: {t['lock_time']}, subnet: {arr(t['subnet'])}, gas: {t['gas']}, payload: {arr(t['payload'])}, storage_mass: {t['storage_mass']}}}"
tests=['namespace kaspa.txlab\n']
records=[]
for k,(t,(expected_id,expected_hash)) in enumerate(zip(cases,upstream),1):
    full=reference(t,0)
    assert digest(full,b'TransactionHash')==expected_hash,(k,digest(full,b'TransactionHash'),expected_hash)
    mode=1 if t['version']==0 else 2
    short=reference(t,mode)
    if mode==1:assert digest(short,b'TransactionID')==expected_id,(k,digest(short,b'TransactionID'),expected_id)
    else:
        actual_id=keyed(keyed(t['payload'],b'PayloadDigest')+keyed(short,b'TransactionRest'),b'TransactionV1Id').hex()
        assert actual_id==expected_id,(k,actual_id,expected_id)
    records.append(dict(case=k,version=t['version'],full_hex=full.hex(),identity_or_rest_hex=short.hex(),official_hash=expected_hash,official_id=expected_id,verified_id=True))
    for m,b in [(0,full),(mode,short)]:
        tests.append(f'test "upstream fixture {k} mode {m}" {{\n    let t = {blood_tx(t)}\n    let .Some(actual) = preimage(t,{m}) else {{ assert false; return }}\n    let expected: Vec<u8> = {arr(b)}\n    assert actual == expected\n}}\n')
(HERE/'tx-vectors.json').write_text(json.dumps(records,indent=2)+'\n')
(HERE.parent/'tx_tests.blood').write_text('\n'.join(tests))
print('14 official full hashes, 14 official v0/v1 IDs independently matched; 28 preimages generated')
