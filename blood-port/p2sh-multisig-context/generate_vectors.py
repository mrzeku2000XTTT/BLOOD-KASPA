#!/usr/bin/env python3
"""Pinned public Rust P2SH fixtures, independent affine verifier and hash oracle.
No private data, signing, secret keys, network or transaction submission.
"""
from pathlib import Path
import hashlib, importlib.util, json, re, struct, sys, copy
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('public_verify',HERE/'../signature-verification/generate_vectors.py')
oracle=importlib.util.module_from_spec(spec);spec.loader.exec_module(oracle)
q=lambda x:struct.pack('<Q',x)
w=lambda x:struct.pack('<H',x)
d=lambda x:struct.pack('<I',x)
zero=bytes(32)
def h(x):return hashlib.blake2b(x,digest_size=32,key=b'TransactionSigningHash').digest()
def spk(s):return w(0)+q(len(s))+s
def sh(s):return hashlib.blake2b(s,digest_size=32).digest()
def dg(t,mode,ecdsa=False):
    acp=mode&128;base=mode&7
    op=t['id']+d(t['index'])
    out=t['out'];oh=zero if base==2 else h(b''.join(q(v)+spk(s) for v,s in (out[:1] if base==4 else out)))
    pre=w(0)+(zero if acp else h(op))+(zero if acp or base!=1 else h(q(t['sequence'])))+(zero if acp else h(bytes([t['sigops']])))+op+spk(t['script'])+q(t['value'])+q(t['sequence'])+bytes([t['sigops']])+oh+q(t['lock'])+bytes(20)+q(0)+zero+bytes([mode])
    digest=h(pre)
    return hashlib.sha256(hashlib.sha256(b'TransactionSigningHashECDSA').digest()+digest).digest() if ecdsa else digest
def push(b):
    if len(b)<=75:return bytes([len(b)])+b
    if len(b)<=255:return b'\x4c'+bytes([len(b)])+b
    return b'\x4d'+w(len(b))+b
def pushes(script):
    v=[];j=0
    while j<len(script):
        n=script[j];j+=1
        if n>=0x4c:
            k={0x4c:1,0x4d:2,0x4e:4}[n];n=int.from_bytes(script[j:j+k],'little');j+=k
        v.append(script[j:j+n]);j+=n
    assert j==len(script);return v
def unpack(t):
    *sigs,redeem=pushes(t['witness'])
    assert sh(redeem)==t['script'][2:34]
    m=redeem[0]-0x50;n=redeem[-2]-0x50
    mode='schnorr' if redeem[-1]==0xae else 'ecdsa'
    klen=32 if mode=='schnorr' else 33
    keys=[];i=1
    for j in range(n):
        assert redeem[i]==klen;keys.append(redeem[i+1:i+1+klen]);i+=klen+1
    assert i==len(redeem)-2 and len(sigs)==m
    return m,n,mode,sigs,keys,redeem
def ordered(t):
    m,n,alg,sigs,keys,redeem=unpack(t)
    j=0;trace=[];matched=[]
    used=2*len(redeem)+33;allowance=t['sigops']*100000+9999
    for i,sig in enumerate(sigs):
        if not sig:return ('NullFail' if any(sigs) else 'EvalFalse',trace,matched,used)
        di=dg(t,sig[-1],alg=='ecdsa')
        while True:
            if n-j<m-i:return ('NullFail',trace,matched,used)
            if used+100000>allowance:return ('ExceededScriptUnits',trace,matched,used)
            used+=100000
            result=oracle.verify(alg,keys[j],di,sig[:-1])
            assert result in ('Valid','Invalid')
            trace.append((i,j,result=='Valid'))
            if result=='Valid':
                matched.append(j);j+=1;break
            j+=1
    return ('Valid',trace,matched,used+1)
def fixture_from_source(name,next_name):
    p=HERE/'../../consensus/src/processes/transaction_validator/tx_validation_in_utxo_context.rs'
    raw=p.read_bytes()
    assert hashlib.sha256(raw).hexdigest()=='8e6f22b0f0280df9c3baad39654e3ce15c0b25cc5a97b720add1bbdc721e6786'
    s=raw.decode().split('fn '+name+'() {',1)[1].split('fn '+next_name+'()',1)[0]
    prev=bytes.fromhex(re.search(r'TransactionId::from_str\("([0-9a-f]+)"\)',s)[1])
    witness,a,b=(bytes.fromhex(x) for x in re.findall(r'faster_hex::hex_decode\("([0-9a-f]+)"',s))
    values=[int(x) for x in re.findall(r'\bvalue: (\d+)',s)]
    amount=int(re.search(r'\bamount: (\d+)',s)[1])
    idx=int(re.search(r'previous_outpoint: TransactionOutpoint \{ transaction_id: prev_tx_id, index: (\d+) \}',s)[1])
    daa=int(re.search(r'block_daa_score: (\d+)',s)[1]);k=int(re.search(r'ComputeCommit::SigopCount\((\d+)\.into\(\)\)',s)[1])
    return dict(id=prev,index=idx,sequence=0,lock=0,sigops=k,value=amount,script=a,out=[(values[0],b),(values[1],a)],daa=daa,witness=witness)
def fee(t):return t['value']-sum(v for v,_ in t['out'])
def mass(t):
    p=lambda s:(63+len(s)+99)//100
    assert p(t['script'])==1
    return max(0,sum(10**12*p(s)**2//v for v,s in t['out'])-10**12//t['value'])
def arr(b):return '['+','.join(map(str,b))+']'
def hx(b):return f'hex_bytes("{b.hex()}")'
def fixture(name,t):
    out=','.join(f'kaspa.validation.Output{{value:{v}u64,script_version:0,script:{hx(s)},covenant:.None}}'for v,s in t['out'])
    return f'''fn {name}_tx()->kaspa.validation.Tx {{
    kaspa.validation.Tx{{version:0,inputs:[kaspa.validation.Input{{transaction_id:{arr(t['id'])},index:{t['index']},signature_script:{hx(t['witness'])},sequence:{t['sequence']}u64,commit:.Sigops({t['sigops']})}}],outputs:[{out}],lock_time:{t['lock']}u64,subnet:[0u8;20],gas:0,payload:[],storage_mass:{mass(t)}u64}}
}}
fn {name}_view()->Vec<kaspa.context_validation.UtxoEntry>{{
    [kaspa.context_validation.UtxoEntry{{transaction_id:{arr(t['id'])},index:{t['index']},unspent:true,amount:{t['value']}u64,script_version:0,script:{hx(t['script'])},block_daa_score:{t['daa']}u64,is_coinbase:false,covenant_id:.None}}]
}}
fn {name}_header()->kaspa.context_validation.HeaderContext{{
    kaspa.context_validation.HeaderContext{{header_daa_score:{t['daa']+1000}u64,past_median_time_ms:500000000001,pov_daa_score:{t['daa']+1000}u64}}
}}'''
def main():
    names=['check_multi_signature_test','check_last_sig_incorrect_multi_signature_test','check_first_sig_incorrect_multi_signature_test','check_empty_incorrect_multi_signature_test','check_non_push_only_script_sig_test']
    fs=[fixture_from_source(a,b) for a,b in zip(names,names[1:])]
    labels=['positive','wrong_last','wrong_first','empty']
    cases=list(zip(labels,fs))
    # Swapping existing public signatures is a negative, not a signed transaction.
    m,n,alg,sigs,keys,redeem=unpack(fs[0]);rev=copy.deepcopy(fs[0]);rev['witness']=b''.join(map(push,sigs[::-1]+[redeem]))
    cases.append(('swapped',rev))
    # Canonical synthetic ECDSA m-of-n script over the pinned public stack signature
    # (signature is valid only for its original raw message; deliberately fails here).
    source=HERE/'../../crypto/txscript/test-data/script_tests.json'
    assert hashlib.sha256(source.read_bytes()).hexdigest()=='be49304b40f56e83240f73be088626aa8e441a0b319372239bb5fe4911dc99aa'
    row=json.loads(source.read_bytes())[679][1].split()
    sig,msg,key=[bytes.fromhex(row[i][2:]) for i in (1,3,5)]
    assert oracle.verify('ecdsa',key,msg,sig)=='Valid'
    red=bytes([0x51,33])+key+bytes([0x51,0xa9]);p2sh=b'\xaa\x20'+sh(red)+b'\x87'
    ect=dict(id=bytes([0x42])*32,index=7,sequence=0,lock=0,sigops=1,value=10000,script=p2sh,out=[(9000,p2sh)],daa=1000,witness=push(sig+b'\x01')+push(red))
    cases.append(('ecdsa_synthetic',ect))
    text=['namespace kaspa.p2sh','// Public Rust reference and fictional ECDSA negative.']
    native=['namespace kaspa.p2sh','// Native full ordered matching. VM per-pair tests are separate.']
    expected=['Valid','NullFail','NullFail','EvalFalse','NullFail','NullFail']
    for (name,t),want in zip(cases,expected):
        m,n,alg,sigs,keys,redeem=unpack(t)
        result,trace,matched,units=ordered(t)
        assert result==want,(name,result,trace)
        text.append(fixture(name,t))
        text.append(f'''test "context and redeem parsing {name}" {{
    let .Ok(p)=prepare({name}_tx(),{name}_view(),{name}_header()) else {{assert false;return}}
    assert p.required=={m} && p.keys.len()=={n} && p.signatures.len()=={m}
    assert p.base_units=={2*len(redeem)+33} && p.allowed_units=={t['sigops']*100000+9999}
    assert p.redeem_ops=={n+1} && p.fee=={fee(t)}u64 && p.storage_mass=={mass(t)}u64
    assert p.algorithm==kaspa.script_signature_context.Algorithm.{alg.capitalize()}
    let .Ok(d)=digest_for(p,1) else {{assert false;return}}
    assert same(d,{hx(dg(t,1,alg=='ecdsa'))})
}}''')
        # The actual public crypto operation at every attempted ordered key pair,
        # one per VM test to avoid the previously observed global work cap.
        for i,j,ok in trace:
            text.append(f'''test "{name} pair signature {i} key {j}" {{
    assert verify_pair({name}_tx(),{name}_view(),{name}_header(),{i},{j}) is .Ok({str(ok).lower()})
}}''')
        if result=='Valid':
            native.append(f'''test "native upstream full positive {name}" {{
    let .Ok(v)=validate_standard({name}_tx(),{name}_view(),{name}_header()) else {{assert false;return}}
    assert v.attempts=={len(trace)} && v.required=={m} && v.nkeys=={n}
    assert v.used_script_units=={units} && v.allowed_script_units=={t['sigops']*100000+9999}
    assert v.fee=={fee(t)}u64 && v.storage_mass=={mass(t)}u64 && v.redeem_ops=={n+1}
    assert v.matched_key_indices.len()=={len(matched)}
    '''+'\n    '.join(f'assert v.matched_key_indices[{i}]=={j}' for i,j in enumerate(matched))+'\n}')
        else:
            clause=f'''test "full ordered failure {name}" {{
    assert validate_standard({name}_tx(),{name}_view(),{name}_header()) is .Err(.{result})
}}'''
            (text if len(trace)<=1 else native).append(clause)
        print(name,result,'attempts',trace,'used',units)
    for path,content in [(HERE/'public_vectors_tests.blood','\n\n'.join(text)+'\n'),(HERE/'native-full-tests.blood.native','\n\n'.join(native)+'\n')]:
        if '--check' in sys.argv:assert path.read_text()==content
        else:path.write_text(content)
        print(path.name,hashlib.sha256(content.encode()).hexdigest())
if __name__=='__main__':main()
