#!/usr/bin/env python3
"""Independent integer oracle + actual upstream public positive fixture.
Only pinned upstream public test data and synthetic contexts; no private fixtures,
signing, network or runtime UTXO lookup.
"""
from pathlib import Path
import hashlib,importlib.util,sys,re
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('public_context',HERE/'../script-signature-context/generate_vectors.py')
public=importlib.util.module_from_spec(spec);spec.loader.exec_module(public)
C=10**12
def mass(t):
    plur=lambda s:(63+len(s)+99)//100
    i=plur(t['script'])
    harmonics=sum(C*plur(s)**2//v for v,s in t['out'])
    po=sum(plur(s) for v,s in t['out'])
    if po==1 or i==1 or po==i==2:ins=C*i*i//t['value']
    else:ins=i*(C//max(1,t['value']//i))
    return max(0,harmonics-ins)
def arr(b):return '['+','.join(str(i) for i in b)+']'
def hx(b):return f'hex_bytes("{b.hex()}")'
def fixture(name,t,witness,daa):
    m=mass(t);out=', '.join(f'kaspa.validation.Output{{value:{v}u64,script_version:0,script:{hx(s)},covenant:.None}}' for v,s in t['out'])
    return f'''fn {name}_tx()->kaspa.validation.Tx {{
    kaspa.validation.Tx{{version:0,inputs:[kaspa.validation.Input{{transaction_id:{arr(t['id'])},index:{t['index']},signature_script:{hx(witness)},sequence:{t['sequence']}u64,commit:.Sigops(1)}}],outputs:[{out}],lock_time:{t['lock']}u64,subnet:[0u8;20],gas:0,payload:[],storage_mass:{m}u64}}
}}
fn {name}_entry()->UtxoEntry {{
    UtxoEntry{{transaction_id:{arr(t['id'])},index:{t['index']},unspent:true,amount:{t['value']}u64,script_version:0,script:{hx(t['script'])},block_daa_score:{daa}u64,is_coinbase:false,covenant_id:.None}}
}}
fn {name}_header()->HeaderContext {{
    HeaderContext{{header_daa_score:{daa+1000}u64,past_median_time_ms:500000000000,pov_daa_score:{daa+1000}u64}}
}}'''
def main():
    tx,witness,bad=public.upstream_tx_fixture()
    source=HERE/'../../consensus/src/processes/transaction_validator/tx_validation_in_utxo_context.rs'
    assert hashlib.sha256(source.read_bytes()).hexdigest()=='8e6f22b0f0280df9c3baad39654e3ce15c0b25cc5a97b720add1bbdc721e6786'
    section=source.read_text().split('fn check_signature_test() {',1)[1].split('fn check_incorrect_signature_test()',1)[0]
    daa=int(re.search(r'block_daa_score: (\d+)',section)[1])
    m=mass(tx);fee=tx['value']-sum(v for v,_ in tx['out'])
    assert fee==10000 and m>0
    t=['namespace kaspa.context_validation','// Only independently sourced upstream public and fictional synthetic fixtures.',fixture('public_ref',tx,witness,daa)]
    t.append(f'''test "pinned public Schnorr proof plus derived contextual rules" {{
    let t=public_ref_tx()
    let e=public_ref_entry()
    let h=public_ref_header()
    let .Ok(v)=validate_standard(t,[e.clone()],h) else {{assert false;return}}
    assert v.total_in=={tx['value']}u64 && v.total_out=={sum(v for v,_ in tx['out'])}u64
    assert v.fee=={fee}u64 && v.storage_mass=={m}u64
    assert v.used_sigops==1 && v.used_script_units==100001 && v.allowed_script_units==109999
    assert v.algorithm==kaspa.script_signature_context.Algorithm.Schnorr && v.hash_type==1
    assert same(v.digest,{hx(public.digest(tx,1))})
}}''')
    t.append(f'''test "pinned incorrect signature context survives earlier rules but fails signature" {{
    let tx=public_ref_tx()
    let e=public_ref_entry()
    e.script={hx(bad['script'])}
    let h=public_ref_header()
    assert check_context_rules(tx,[e.clone()],h) is .Ok(_)
    assert validate_standard(tx,[e.clone()],h) is .Err(.Signature(.InvalidSignature))
}}''')
    # Context-only tests use fictional inputs/outputs; they are NOT signatures.
    s,_,_,_=public.upstream_fixture('schnorr')
    s['sequence']=0;s['lock']=0
    s['out']=[(5000,s['script']),(4000,bytes([0x51])*38)]
    cases=[('synthetic',s,1000),('one_output',dict(s,out=[(9000,s['script'])]),0),
      ('wide_output',dict(s,out=[(5000,bytes([0x51])*38),(4000,bytes([0x51])*138)]),0),
      ('zero_mass',dict(s,out=[(s['value'],s['script'])]),0),
      ('one_sompi_output',dict(s,out=[(1,s['script'])]),0)]
    for name,synthetic,daa in cases:
        mp=mass(synthetic);val=synthetic['value'];out=sum(v for v,_ in synthetic['out'])
        t.append(fixture(name,synthetic,b'',daa))
        t.append(f'''test "independent context-only storage and fee {name}" {{
    let tx={name}_tx()
    let e={name}_entry()
    let h={name}_header()
    let .Ok(v)=check_context_rules(tx,[e.clone()],h) else {{assert false;return}}
    assert v.total_in=={val}u64 && v.total_out=={out}u64 && v.fee=={val-out}u64 && v.storage_mass=={mp}u64
    assert validate_standard(tx,[e.clone()],h) is .Err(.Signature(.NoncanonicalWitness))
}}''')
    out='\n\n'.join(t)+'\n';dest=HERE/'public_context_tests.blood'
    if '--check' in sys.argv:assert dest.read_text()==out
    else:dest.write_text(out)
    print(f'Upstream public Schnorr proof verified by independent affine oracle, supplemented with derived storage mass {m}, fee {fee}; one wrong key negative, five independent synthetic fee/mass cases. SHA256 {hashlib.sha256(out.encode()).hexdigest()}')
if __name__=='__main__':main()
