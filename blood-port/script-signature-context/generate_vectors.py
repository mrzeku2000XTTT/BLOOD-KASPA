#!/usr/bin/env python3
"""Public upstream fixture signature/digest KATs, then synthetic contexts.
No user archive identifiers/ledger fixtures, keys, signing, or network operations.
"""
from pathlib import Path
import hashlib,struct,json,copy,importlib.util,sys,re
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('public_verify',HERE/'../signature-verification/generate_vectors.py')
oracle=importlib.util.module_from_spec(spec);spec.loader.exec_module(oracle)
q=lambda x:struct.pack('<Q',x)
w=lambda x:struct.pack('<H',x)
d=lambda x:struct.pack('<I',x)
zero=bytes(32)
def h(x):return hashlib.blake2b(x,digest_size=32,key=b'TransactionSigningHash').digest()
def spk(version,raw):return w(version)+q(len(raw))+raw
def digest(tx,mode,ecdsa=False):
    acp=mode&128;base=mode&7
    outpoint=tx['id']+d(tx['index'])
    out=tx['out']
    outh=zero if base==2 else h(b''.join(q(v)+spk(0,s) for v,s in (out[:1] if base==4 else out)))
    pre=(w(0)+(zero if acp else h(outpoint))+(zero if acp or base!=1 else h(q(tx['sequence'])))+
      (zero if acp else h(b'\x01'))+outpoint+spk(0,tx['script'])+q(tx['value'])+q(tx['sequence'])+
      b'\x01'+outh+q(tx['lock'])+bytes(20)+q(0)+zero+bytes([mode]))
    s=h(pre)
    return hashlib.sha256(hashlib.sha256(b'TransactionSigningHashECDSA').digest()+s).digest() if ecdsa else s
def upstream_fixture(mode):
    source=HERE/'../../crypto/txscript/test-data/script_tests.json'
    assert hashlib.sha256(source.read_bytes()).hexdigest()=='be49304b40f56e83240f73be088626aa8e441a0b319372239bb5fe4911dc99aa'
    row=678 if mode=='schnorr' else 679
    i=json.loads(source.read_bytes())[row][1].split()
    sig,msg,key=[bytes.fromhex(i[n][2:]) for n in (1,3,5)]
    assert oracle.verify(mode,key,msg,sig)=='Valid'
    raw=bytes([len(key)])+key+bytes([0xac if mode=='schnorr' else 0xab])
    # Deliberately synthetic outpoint and amounts. No existing ledger reference.
    t=dict(id=bytes([0x42])*32,index=7,sequence=11,value=10000,script=raw,out=[(1000,raw),(8000,raw)],lock=123)
    return t,b'\x41'+sig+b'\x01',key,msg
def upstream_tx_fixture():
    # Published Rust reference context, not a private archive checkpoint.
    source=HERE/'../../consensus/src/processes/transaction_validator/tx_validation_in_utxo_context.rs'
    raw=source.read_bytes()
    assert hashlib.sha256(raw).hexdigest()=='8e6f22b0f0280df9c3baad39654e3ce15c0b25cc5a97b720add1bbdc721e6786'
    section=raw.decode().split('fn check_signature_test() {',1)[1].split('fn check_incorrect_signature_test() {',1)[0]
    prev=bytes.fromhex(re.search(r'TransactionId::from_str\("([0-9a-f]+)"\)',section)[1])
    witness,spk1,spk2=(bytes.fromhex(x) for x in re.findall(r'faster_hex::hex_decode\("([0-9a-f]+)"',section))
    values=[int(x) for x in re.findall(r'\bvalue: (\d+)',section)]
    amount=int(re.search(r'\bamount: (\d+)',section)[1])
    index=int(re.search(r'previous_outpoint: TransactionOutpoint \{ transaction_id: prev_tx_id, index: (\d+) \}',section)[1])
    assert len(values)==2 and len(witness)==66 and witness[0]==65 and witness[-1]==1
    tx=dict(id=prev,index=index,sequence=0,value=amount,script=spk1,out=[(values[0],spk2),(values[1],spk1)],lock=0)
    assert oracle.verify('schnorr',spk1[1:-1],digest(tx,1),witness[1:-1])=='Valid'
    bad=copy.deepcopy(tx);bad['script']=spk2
    assert oracle.verify('schnorr',spk2[1:-1],digest(bad,1),witness[1:-1])=='Invalid'
    return tx,witness,bad
def arr(b):return '['+','.join(str(i) for i in b)+']'
def hv(b):return f'hex_bytes("{b.hex()}")'
def fixture(name,t,witness):
    outputs=', '.join(f'kaspa.script_crypto.Output{{value:{v}u64,script_version:0,script:{hv(s)},covenant:.None}}' for v,s in t['out'])
    return f'''fn {name}()->kaspa.script_crypto.DigestTx {{
    kaspa.script_crypto.DigestTx{{
      version:0,
      inputs:[kaspa.script_crypto.PopulatedInput{{txid:{arr(t['id'])},index:{t['index']},sequence:{t['sequence']}u64,commit:.Sigops(1),utxo_value:{t['value']}u64,utxo_script_version:0,utxo_script:{hv(t['script'])}}}],
      outputs:[{outputs}],lock_time:{t['lock']}u64,subnet:[0u8;20],gas:0,payload:[]
    }}
}}
fn {name}_witness()->Vec<u8> {{ {hv(witness)} }}'''
def main():
    t,wit,sk,sm=upstream_fixture('schnorr')
    u,ewit,ek,em=upstream_fixture('ecdsa')
    text=['namespace kaspa.script_signature_context','// Upstream synthetic public raw-digest KATs and deliberately synthetic transaction contexts.',fixture('schnorr_synthetic',t,wit),fixture('ecdsa_synthetic',u,ewit)]
    for name,tx,witness,alg,key,msg in [('schnorr_synthetic',t,wit,'Schnorr',sk,sm),('ecdsa_synthetic',u,ewit,'Ecdsa',ek,em)]:
        # Raw digest positive is upstream public fixture, not a transaction-context positive.
        text.append(f'''test "{alg} pinned upstream positive on original public digest" {{
    assert kaspa.sigverify.verify_{alg.lower()}({hv(key)},{hv(msg)},{hv(witness[1:-1])})?==kaspa.sigverify.Verification.Valid
}}''')
        for m in [1,2,4,129,130,132]:
            dig=digest(tx,m,alg=='Ecdsa')
            assert oracle.verify(alg.lower(),key,dig,witness[1:-1])=='Invalid'
            text.append(f'''test "{name} sighash mode {m}" {{
    let t={name}()
    let w={name}_witness()
    w[65]={m}
    let .Ok(prepared)=prepare_standard_spend(t,w) else {{assert false;return}}
    assert prepared.algorithm==Algorithm.{alg}
    assert prepared.hash_type=={m}
    assert same(prepared.digest,{hv(dig)})
    assert same(prepared.key,t.inputs[0].utxo_script[1..t.inputs[0].utxo_script.len()-1])
    assert same(prepared.signature,w[1..65])
    assert verify_standard_spend(t,w) is .Err(.InvalidSignature)
}}''')
    mutations=[
      ('outpoint index','t.inputs[0].index=1',lambda t:t.update(index=1)),
      ('outpoint hash','t.inputs[0].txid[0]=43',lambda t:t.update(id=bytes([43])+t['id'][1:])),
      ('sequence','t.inputs[0].sequence=1',lambda t:t.update(sequence=1)),
      ('lock time','t.lock_time=1',lambda t:t.update(lock=1)),
      ('previous output amount','t.inputs[0].utxo_value+=1',lambda t:t.update(value=t['value']+1)),
      ('destination output amount','t.outputs[0].value+=1',lambda t:t['out'].__setitem__(0,(t['out'][0][0]+1,t['out'][0][1]))),
      ('destination output script','t.outputs[0].script[1]=42',lambda t:t['out'].__setitem__(0,(t['out'][0][0],t['out'][0][1][:1]+bytes([42])+t['out'][0][1][2:])))
    ]
    for name,code,mutate in mutations:
        changed=copy.deepcopy(t);mutate(changed);dig=digest(changed,1)
        assert dig!=digest(t,1)
        assert oracle.verify('schnorr',sk,dig,wit[1:-1])=='Invalid'
        text.append(f'''test "synthetic context mutation {name}" {{
    let t=schnorr_synthetic()
    {code}
    let w=schnorr_synthetic_witness()
    let .Ok(prepared)=prepare_standard_spend(t,w) else {{assert false;return}}
    assert same(prepared.digest,{hv(dig)})
    assert verify_standard_spend(t,w) is .Err(.InvalidSignature)
}}''')
    tx,wit2,bad=upstream_tx_fixture()
    text.extend([fixture('public_reference_tx',tx,wit2),f'''test "pinned Rust check_signature_test positive" {{
    let t=public_reference_tx()
    let w=public_reference_tx_witness()
    let .Ok(v)=verify_standard_spend(t,w) else {{assert false;return}}
    assert v.algorithm==Algorithm.Schnorr && v.hash_type==1 && v.used_sigops==1
    assert same(v.digest,{hv(digest(tx,1))})
}}''',f'''test "pinned Rust check_incorrect_signature_test wrong UTXO key" {{
    let t=public_reference_tx()
    t.inputs[0].utxo_script={hv(bad['script'])}
    let w=public_reference_tx_witness()
    let .Ok(prepared)=prepare_standard_spend(t,w) else {{assert false;return}}
    assert same(prepared.digest,{hv(digest(bad,1))})
    assert verify_standard_spend(t,w) is .Err(.InvalidSignature)
}}'''])
    # Original reference signature is proven positive, so these are meaningful
    # changed-context negative cases, not merely an unrelated invalid signature.
    for name,code,mutate in mutations:
        # The original fixture spends its full value. Lower the destination
        # amount in this case to preserve the narrow adapter's value rule.
        changed=copy.deepcopy(tx)
        if name=='destination output amount':
            code='t.outputs[0].value-=1';changed['out'][0]=(tx['out'][0][0]-1,tx['out'][0][1])
        else:
            # Upstream reference outpoint index is 1, so use a different index.
            if name=='outpoint index': code='t.inputs[0].index=2';changed['index']=2
            else:mutate(changed)
        dig=digest(changed,1)
        assert dig!=digest(tx,1)
        assert oracle.verify('schnorr',tx['script'][1:-1],dig,wit2[1:-1])=='Invalid'
        text.append(f'''test "pinned positive witness rejects altered {name}" {{
    let t=public_reference_tx()
    {code}
    let w=public_reference_tx_witness()
    let .Ok(prepared)=prepare_standard_spend(t,w) else {{assert false;return}}
    assert same(prepared.digest,{hv(dig)})
    assert verify_standard_spend(t,w) is .Err(.InvalidSignature)
}}''')
    out='\n\n'.join(text)+'\n'
    dest=HERE/'public_context_vectors_tests.blood'
    if '--check' in sys.argv:assert dest.read_text()==out
    else:dest.write_text(out)
    print(f'2 pinned raw-digest positives, 12 synthetic transaction mode rejections, 7 synthetic context mutations, 1 upstream transaction-context positive + 8 negatives checked with independent affine verifier and hashlib; generated SHA256 {hashlib.sha256(out.encode()).hexdigest()}')
if __name__=='__main__':main()
