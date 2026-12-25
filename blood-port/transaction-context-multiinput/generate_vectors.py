#!/usr/bin/env python3
"""Independent public-only oracle for shared v0 digest and aggregate context.
Existing published signatures only; all multi-input proof fixtures are intentionally
invalid, no signing, private ledger fixture, or network operation.
"""
from pathlib import Path
import copy, hashlib, importlib.util, struct, sys
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('public_context',HERE/'../script-signature-context/generate_vectors.py')
public=importlib.util.module_from_spec(spec);spec.loader.exec_module(public)
C=10**12
def mass(t):
    plural=lambda s:(63+len(s)+99)//100
    ins=[(plural(i['script']),i['value']) for i in t['ins']]
    outs=[(plural(s),v) for v,s in t['out']]
    ip,op=sum(p for p,v in ins),sum(p for p,v in outs)
    ho=sum(C*p*p//v for p,v in outs)
    if ip==1 or op==1 or ip==op==2:
        hi=sum(C*p*p//v for p,v in ins)
    else:hi=ip*(C//max(1,sum(v for p,v in ins)//ip))
    return max(0,ho-hi)
q=lambda x:struct.pack('<Q',x)
w=lambda x:struct.pack('<H',x)
d=lambda x:struct.pack('<I',x)
zero=bytes(32)
def h(x):return hashlib.blake2b(x,digest_size=32,key=b'TransactionSigningHash').digest()
def spk(s):return w(0)+q(len(s))+s
def outpoint(i):return i['id']+d(i['index'])
def digest(tx,idx,mode):
    acp=mode&128;base=mode&7;ins=tx['ins'];outs=tx['out'];i=ins[idx]
    ph=zero if acp else h(b''.join(outpoint(v) for v in ins))
    seq=zero if acp or base!=1 else h(b''.join(q(v['sequence']) for v in ins))
    commits=zero if acp else h(b'\x01'*len(ins))
    if base==2 or (base==4 and idx>=len(outs)):oh=zero
    else: oh=h(b''.join(q(v)+spk(s) for v,s in (outs[idx:idx+1] if base==4 else outs)))
    pre=w(0)+ph+seq+commits+outpoint(i)+spk(i['script'])+q(i['value'])+q(i['sequence'])+b'\x01'+oh+q(tx['lock'])+bytes(20)+q(0)+zero+bytes([mode])
    schnorr=h(pre)
    return hashlib.sha256(hashlib.sha256(b'TransactionSigningHashECDSA').digest()+schnorr).digest() if i['mode']=='ecdsa' else schnorr
def arr(b):return '['+','.join(map(str,b))+']'
def hx(b):return f'hex_bytes("{b.hex()}")'
def fixture(name,t):
    inputs=','.join(f'kaspa.validation.Input{{transaction_id:{arr(i["id"])},index:{i["index"]},signature_script:{hx(i["witness"])},sequence:{i["sequence"]}u64,commit:.Sigops(1)}}' for i in t['ins'])
    output=','.join(f'kaspa.validation.Output{{value:{v}u64,script_version:0,script:{hx(s)},covenant:.None}}' for v,s in t['out'])
    entries=','.join(f'kaspa.context_validation.UtxoEntry{{transaction_id:{arr(i["id"])},index:{i["index"]},unspent:true,amount:{i["value"]}u64,script_version:0,script:{hx(i["script"])},block_daa_score:{i["daa"]}u64,is_coinbase:false,covenant_id:.None}}' for i in t['ins'])
    return f'''fn {name}_tx()->kaspa.validation.Tx {{
    kaspa.validation.Tx{{version:0,inputs:[{inputs}],outputs:[{output}],lock_time:{t['lock']}u64,subnet:[0u8;20],gas:0,payload:[],storage_mass:{mass(t)}u64}}
}}
fn {name}_view()->Vec<kaspa.context_validation.UtxoEntry> {{[{entries}]}}
fn {name}_header()->kaspa.context_validation.HeaderContext {{
    kaspa.context_validation.HeaderContext{{header_daa_score:{t['pov']}u64,past_median_time_ms:500000000001,pov_daa_score:{t['pov']}u64}}
}}'''
def expected(t,idx,m,want='Invalid'):
    a=t['ins'][idx]
    assert public.oracle.verify(a['mode'],a['script'][1:-1],digest(t,idx,m),a['witness'][1:-1])==want
    return digest(t,idx,m)
def main():
    # Upstream public raw signatures: valid only against their original stack messages.
    ins=[]
    for idx,mode in enumerate(['schnorr','ecdsa','schnorr']):
        tx,wi,_,_=public.upstream_fixture(mode)
        ins.append(dict(id=bytes([0x41+idx])*32,index=idx,sequence=idx*3,value=(idx+1)*10000,
            script=tx['script'],witness=wi,mode=mode,daa=1000+idx*10))
    mixed=dict(ins=ins,out=[(12000,ins[0]['script']),(43000,bytes([0x51])*38)],lock=0,pov=2000)
    two=dict(ins=ins[:2],out=[(13000,ins[0]['script']),(16000,ins[1]['script'])],lock=0,pov=2000)
    one_out=dict(ins=ins[:2],out=[(29000,ins[1]['script'])],lock=0,pov=2000)
    src,wi,bad=public.upstream_tx_fixture()
    # Same public single-input reference, adapted with caller-supplied context and derived mass.
    ref=dict(ins=[dict(id=src['id'],index=src['index'],sequence=src['sequence'],value=src['value'],script=src['script'],witness=wi,mode='schnorr',daa=32022768)],out=src['out'],lock=0,pov=32023768)
    appended=dict(ins=[ref['ins'][0],ins[1]],out=ref['out'],lock=0,pov=32023768)
    assert expected(ref,0,1,'Valid')==public.digest(src,1)
    expected(appended,0,1)
    text=['namespace kaspa.multi_context','// Existing public upstream signatures; every actual multi-input fixture is synthetic and intentionally invalid.']
    for name,t in [('mixed',mixed),('two',two),('one_out',one_out),('public_ref',ref),('appended',appended)]:
        text.append(fixture(name,t))
        total_in=sum(i['value'] for i in t['ins']);total_out=sum(v for v,s in t['out'])
        text.append(f'''test "aggregate context {name}" {{
    let t={name}_tx();let v={name}_view();let h={name}_header()
    let .Ok(c)=check_context_rules(t,v,h) else {{assert false;return}}
    assert c.total_in=={total_in}u64 && c.total_out=={total_out}u64 && c.fee=={total_in-total_out}u64 && c.storage_mass=={mass(t)}u64
    assert c.entry_indices.len()=={len(t['ins'])}
}}''')
    text.append(f'''test "known upstream single input remains valid through multi adapter" {{
    let .Ok(r)=validate_standard(public_ref_tx(),public_ref_view(),public_ref_header()) else {{assert false;return}}
    assert r.inputs.len()==1 && r.fee==10000 && r.storage_mass==144
    assert r.used_sigops==1 && r.used_script_units==100001 && r.allowed_script_units==109999
    assert same(r.inputs[0].digest,{hx(digest(ref,0,1))})
}}''')
    text.append(f'''test "adding synthetic second input invalidates actual upstream ALL signature" {{
    let t=appended_tx();let v=appended_view();let h=appended_header()
    let .Ok(p)=prepare_input(t,v,h,0) else {{assert false;return}}
    assert same(p.digest,{hx(digest(appended,0,1))})
    assert validate_standard(t,v,h) is .Err(.InvalidSignature(0))
}}''')
    for idx,a in enumerate(mixed['ins']):
        for mode in [1,2,4,129,130,132]:
            dg=expected(mixed,idx,mode)
            alg='Schnorr' if a['mode']=='schnorr' else 'Ecdsa'
            text.append(f'''test "shared digest index {idx} mode {mode} ({alg})" {{
    let t=mixed_tx();let v=mixed_view();let h=mixed_header()
    t.inputs[{idx}].signature_script[65]={mode}
    let .Ok(p)=prepare_input(t,v,h,{idx}) else {{assert false;return}}
    assert p.index=={idx} && p.hash_type=={mode} && p.algorithm==kaspa.script_signature_context.Algorithm.{alg}
    assert same(p.digest,{hx(dg)})
    assert same(p.key,v[{idx}].script[1..v[{idx}].script.len()-1])
    assert same(p.signature,t.inputs[{idx}].signature_script[1..65])
    assert verify_one_input(t,v,h,{idx}) is .Err(.InvalidSignature({idx}))
}}''')
    # Context binds outpoint order/selected input's amount and sequence; ACP/NONE/SINGLE
    # omit only the fields specified by the reference. Use independent exact hashes.
    mutations=[
      ('other outpoint',0,1,'t.inputs[2].index+=1;v[2].index+=1',lambda t:t['ins'][2].update(index=t['ins'][2]['index']+1),False),
      ('other outpoint ACP',0,129,'t.inputs[2].index+=1;v[2].index+=1',lambda t:t['ins'][2].update(index=t['ins'][2]['index']+1),True),
      ('other sequence ALL',0,1,'t.inputs[2].sequence+=1',lambda t:t['ins'][2].update(sequence=t['ins'][2]['sequence']+1),False),
      ('other sequence NONE',0,2,'t.inputs[2].sequence+=1',lambda t:t['ins'][2].update(sequence=t['ins'][2]['sequence']+1),True),
      ('own UTXO amount',1,1,'v[1].amount+=1',lambda t:t['ins'][1].update(value=t['ins'][1]['value']+1),False),
      ('other UTXO amount',0,1,'v[1].amount+=1',lambda t:t['ins'][1].update(value=t['ins'][1]['value']+1),True),
      ('other output ALL',0,1,'t.outputs[1].value-=1',lambda t:t['out'].__setitem__(1,(t['out'][1][0]-1,t['out'][1][1])),False),
      ('other output SINGLE',0,4,'t.outputs[1].value-=1',lambda t:t['out'].__setitem__(1,(t['out'][1][0]-1,t['out'][1][1])),True),
      ('output NONE',1,2,'t.outputs[1].value-=1',lambda t:t['out'].__setitem__(1,(t['out'][1][0]-1,t['out'][1][1])),True),
    ]
    for name,idx,mode,code,mutate,equal in mutations:
        changed=copy.deepcopy(mixed);mutate(changed)
        base=digest(mixed,idx,mode);nd=digest(changed,idx,mode)
        assert (nd==base)==equal
        expected(changed,idx,mode)
        text.append(f'''test "digest dependency {name}" {{
    let t=mixed_tx();let v=mixed_view();let h=mixed_header()
    t.inputs[{idx}].signature_script[65]={mode}
    let .Ok(a)=prepare_input(t,v,h,{idx}) else {{assert false;return}}
    assert same(a.digest,{hx(base)})
    {code}
    t.storage_mass={mass(changed)}u64
    let .Ok(b)=prepare_input(t,v,h,{idx}) else {{assert false;return}}
    assert same(b.digest,{hx(nd)})
    assert same(a.digest,b.digest)=={str(equal).lower()}
}}''')
    result='\n\n'.join(text)+'\n';p=HERE/'public_multi_vectors_tests.blood'
    if '--check' in sys.argv:assert p.read_text()==result
    else:p.write_text(result)
    print(f'Independent oracle: 5 aggregate contexts, upstream single-input positive, appended-input negative, 18 per-input mode digests/invalid proofs, 9 hash dependency checks. SHA256 {hashlib.sha256(result.encode()).hexdigest()}')
if __name__=='__main__':main()
