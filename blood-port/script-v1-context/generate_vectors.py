#!/usr/bin/env python3
"""Pinned v1 public digest KAT + independent synthetic v1 oracle.
No private data/signatures generated, no signed v1 positive manufactured.
"""
from pathlib import Path
import copy,hashlib,importlib.util,re,struct,sys
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('public_context',HERE/'../script-signature-context/generate_vectors.py')
public=importlib.util.module_from_spec(spec);spec.loader.exec_module(public)
q=lambda x:struct.pack('<Q',x)
w=lambda x:struct.pack('<H',x)
d=lambda x:struct.pack('<I',x)
zero=bytes(32)
C=10**12
def h(x):return hashlib.blake2b(x,digest_size=32,key=b'TransactionSigningHash').digest()
def spk(s):return w(0)+q(len(s))+s
def outpoint(i):return i['id']+d(i['index'])
def digest(t,idx,mode):
    acp=mode&128;base=mode&7;ins=t['ins'];i=ins[idx]
    ph=zero if acp else h(b''.join(outpoint(v) for v in ins))
    seq=zero if acp or base!=1 else h(b''.join(q(v['sequence']) for v in ins))
    # v1: no sigop/budget aggregate or current-input commit field; output
    # covenant presence byte is encoded even when absent.
    if base==2 or (base==4 and idx>=len(t['out'])):oh=zero
    else:oh=h(b''.join(q(v)+spk(s)+b'\x00' for v,s in (t['out'][idx:idx+1] if base==4 else t['out'])))
    payload=t['payload'];p=zero if not payload else h(q(len(payload))+payload)
    pre=w(1)+ph+seq+outpoint(i)+spk(i['script'])+q(i['value'])+q(i['sequence'])+oh+q(t['lock'])+bytes(20)+q(0)+p+bytes([mode])
    sh=h(pre)
    return hashlib.sha256(hashlib.sha256(b'TransactionSigningHashECDSA').digest()+sh).digest() if i['mode']=='ecdsa' else sh
def mass(t):
    pl=lambda s:(63+len(s)+99)//100
    ic=[(pl(i['script']),i['value']) for i in t['ins']]
    oc=[(pl(s),v) for v,s in t['out']]
    ip,op=sum(p for p,v in ic),sum(p for p,v in oc)
    ho=sum(C*p*p//v for p,v in oc)
    hi=sum(C*p*p//v for p,v in ic) if ip==1 or op==1 or ip==op==2 else ip*(C//max(1,sum(v for p,v in ic)//ip))
    return max(0,ho-hi)
def non(t):
    size=94+sum(54+len(i['wit']) for i in t['ins'])+sum(18+len(s) for v,s in t['out'])+len(t['payload'])
    b=sum(i['budget'] for i in t['ins'])
    return size+10*sum(2+len(s) for v,s in t['out'])+100*b,size*4,b
def arr(b):return '['+','.join(map(str,b))+']'
def hx(b):return f'hex_bytes("{b.hex()}")'
def fixture(name,t):
    inputs=','.join(f'kaspa.validation.Input{{transaction_id:{arr(i["id"])},index:{i["index"]},signature_script:{hx(i["wit"])},sequence:{i["sequence"]}u64,commit:.Budget({i["budget"]})}}'for i in t['ins'])
    out=','.join(f'kaspa.validation.Output{{value:{v}u64,script_version:0,script:{hx(s)},covenant:.None}}'for v,s in t['out'])
    entries=','.join(f'kaspa.context_validation.UtxoEntry{{transaction_id:{arr(i["id"])},index:{i["index"]},unspent:true,amount:{i["value"]}u64,script_version:0,script:{hx(i["script"])},block_daa_score:{i["daa"]}u64,is_coinbase:false,covenant_id:.None}}'for i in t['ins'])
    return f'''fn {name}_tx()->kaspa.validation.Tx {{
    kaspa.validation.Tx{{version:1,inputs:[{inputs}],outputs:[{out}],lock_time:{t['lock']}u64,subnet:[0u8;20],gas:0,payload:{hx(t['payload'])},storage_mass:{mass(t)}u64}}
}}
fn {name}_view()->Vec<kaspa.context_validation.UtxoEntry>{{[{entries}]}}
fn {name}_ctx()->V1Context{{V1Context{{post_toccata:true,header:kaspa.context_validation.HeaderContext{{header_daa_score:{t['pov']}u64,past_median_time_ms:{t['median']}u64,pov_daa_score:{t['pov']}u64}}}}}}'''
def pinned_v1(witness):
    source=HERE/'../../consensus/core/src/hashing/sighash.rs'
    raw=source.read_bytes()
    assert hashlib.sha256(raw).hexdigest()=='b510118f3eedd2c9cd18ae872e6c1db9c26e9bd614eefc6bbd183f8ede5275ba'
    s=raw.decode()
    tid=bytes.fromhex(re.search(r'let prev_tx_id = TransactionId::from_str\("([0-9a-f]+)"\)',s)[1])
    s1,s2=(bytes.fromhex(x) for x in re.findall(r'faster_hex::hex_decode\("([0-9a-f]+)"',s)[:2])
    # Exact native_populated_tx_v1 fields in the pinned test. Existing public
    # raw signature is only a diagnostic witness carrier, not a match.
    t=dict(ins=[dict(id=tid,index=i,sequence=i,value=(i+1)*100,script=s1 if i==0 else s2,
      mode='schnorr',budget=(i+1)*11,wit=witness,daa=0)for i in range(3)],out=[(300,s2),(300,s1)],
      payload=b'',lock=1615462089000,pov=10,median=1615462089001)
    expected='5b2657524be672e019897646b56da3d192b453d78ae5e6e5c07f029a69f5f075'
    matches=re.findall(r'populated_tx: &native_populated_tx_v1,\s*hash_type: SIG_HASH_ALL,\s*input_index: 0,\s*action: ModifyAction::(\w+)\((\d+)\),\s*expected_hash: "([0-9a-f]+)"',s)
    assert len(matches)==4 and all(v==expected for _,_,v in matches)
    assert digest(t,0,1).hex()==expected
    return t,expected
def main():
    mixed_inputs=[]
    for idx,mode in enumerate(['schnorr','ecdsa','schnorr']):
        a,wi,k,msg=public.upstream_fixture(mode)
        assert public.oracle.verify(mode,k,msg,wi[1:-1])=='Valid'
        mixed_inputs.append(dict(id=bytes([0x51+idx])*32,index=idx,sequence=idx*3,value=(idx+1)*10000,
            script=a['script'],mode=mode,budget=10+idx,wit=wi,daa=1000+idx*10))
    mixed=dict(ins=mixed_inputs,out=[(12000,mixed_inputs[0]['script']),(43000,bytes([0x51])*38)],
      payload=b'public fictional v1 payload',lock=0,pov=2000,median=500000000001)
    ref,witness,bad=public.upstream_tx_fixture()
    v0neg=dict(ins=[dict(id=ref['id'],index=ref['index'],sequence=ref['sequence'],value=ref['value'],script=ref['script'],
      mode='schnorr',budget=10,wit=witness,daa=32022768)],out=ref['out'],payload=b'',lock=0,pov=32023768,median=500000000001)
    assert public.oracle.verify('schnorr',ref['script'][1:-1],public.digest(ref,1),witness[1:-1])=='Valid'
    assert public.oracle.verify('schnorr',ref['script'][1:-1],digest(v0neg,0,1),witness[1:-1])=='Invalid'
    pinned,expect=pinned_v1(mixed_inputs[0]['wit'])
    text=['namespace kaspa.v1_context','// Public upstream v1 sighash fixture and fictional contexts. No signed v1 positive.']
    for name,t in [('mixed',mixed),('pinned',pinned),('v0_witness',v0neg)]:
        text.append(fixture(name,t))
        total_in=sum(i['value'] for i in t['ins']);total_out=sum(v for v,s in t['out']);co,tr,b=non(t)
        text.append(f'''test "v1 independent fees and mass {name}" {{
    let .Ok(c)=check_context_rules({name}_tx(),{name}_view(),{name}_ctx()) else {{assert false;return}}
    assert c.total_in=={total_in}u64 && c.total_out=={total_out}u64 && c.fee=={total_in-total_out}u64
    assert c.storage_mass=={mass(t)}u64 && c.compute_mass=={co}u64 && c.transient_mass=={tr}u64 && c.budget_total=={b}u64
}}''')
    text.append(f'''test "pinned Rust v1 digest KAT exact unchanged under ComputeBudget modification" {{
    let t=pinned_tx();let v=pinned_view();let c=pinned_ctx()
    let .Ok(a)=prepare_input(t,v,c,0) else {{assert false;return}}
    assert same(a.digest,{hx(bytes.fromhex(expect))})
    t.inputs[0].commit=.Budget(1234)
    let .Ok(b)=prepare_input(t,v,c,0) else {{assert false;return}}
    assert same(a.digest,b.digest) && b.budget==1234
    t.inputs[1].commit=.Budget(1234)
    let .Ok(d)=prepare_input(t,v,c,0) else {{assert false;return}}
    assert same(a.digest,d.digest)
}}''')
    text.append(f'''test "actual upstream v0 positive witness rejects v1 transformed context" {{
    let t=v0_witness_tx();let v=v0_witness_view();let c=v0_witness_ctx()
    let .Ok(p)=prepare_input(t,v,c,0) else {{assert false;return}}
    assert same(p.digest,{hx(digest(v0neg,0,1))})
    assert validate_standard(t,v,c) is .Err(.InvalidSignature(0))
}}''')
    for idx,i in enumerate(mixed['ins']):
        for mode in [1,2,4,129,130,132]:
            dg=digest(mixed,idx,mode);want=public.oracle.verify(i['mode'],i['script'][1:-1],dg,i['wit'][1:-1]);assert want=='Invalid'
            alg='Schnorr' if i['mode']=='schnorr' else 'Ecdsa'
            text.append(f'''test "v1 index {idx} hash mode {mode} {alg}" {{
    let t=mixed_tx();let v=mixed_view();let c=mixed_ctx()
    t.inputs[{idx}].signature_script[65]={mode}
    let .Ok(p)=prepare_input(t,v,c,{idx}) else {{assert false;return}}
    assert same(p.digest,{hx(dg)}) && p.hash_type=={mode} && p.budget=={i['budget']}
    assert p.allowed_script_units=={i['budget']*10000+9999} && p.algorithm==kaspa.script_signature_context.Algorithm.{alg}
    assert verify_one_input(t,v,c,{idx}) is .Err(.InvalidSignature({idx}))
}}''')
    mutations=[
      ('native payload removal',0,1,'t.payload=[]',lambda t:t.update(payload=b''),False),
      ('native payload NONE still committed',1,2,'t.payload=[]',lambda t:t.update(payload=b''),False),
      ('own budget omitted',0,1,'t.inputs[0].commit=.Budget(99)',lambda t:t['ins'][0].update(budget=99),True),
      ('other budget omitted',1,1,'t.inputs[2].commit=.Budget(99)',lambda t:t['ins'][2].update(budget=99),True),
      ('SINGLE ignores other output',0,4,'t.outputs[1].value-=1',lambda t:t['out'].__setitem__(1,(t['out'][1][0]-1,t['out'][1][1])),True),
      ('ALL commits output absence marker and amount',0,1,'t.outputs[1].value-=1',lambda t:t['out'].__setitem__(1,(t['out'][1][0]-1,t['out'][1][1])),False),
      ('ACP ignores other outpoint',0,129,'t.inputs[2].index+=1;v[2].index+=1',lambda t:t['ins'][2].update(index=t['ins'][2]['index']+1),True)
    ]
    for name,idx,mode,code,change,equal in mutations:
        altered=copy.deepcopy(mixed);change(altered);before=digest(mixed,idx,mode);after=digest(altered,idx,mode)
        assert (before==after)==equal
        co,tr,b=non(altered)
        text.append(f'''test "v1 digest dependency {name}" {{
    let t=mixed_tx();let v=mixed_view();let c=mixed_ctx()
    t.inputs[{idx}].signature_script[65]={mode}
    let .Ok(a)=prepare_input(t,v,c,{idx}) else {{assert false;return}}
    assert same(a.digest,{hx(before)})
    {code}
    t.storage_mass={mass(altered)}u64
    let .Ok(b)=prepare_input(t,v,c,{idx}) else {{assert false;return}}
    assert same(b.digest,{hx(after)}) && same(a.digest,b.digest)=={str(equal).lower()}
    let .Ok(r)=check_context_rules(t,v,c) else {{assert false;return}}
    assert r.compute_mass=={co}u64 && r.transient_mass=={tr}u64 && r.budget_total=={b}u64
}}''')
    content='\n\n'.join(text)+'\n';p=HERE/'public_v1_tests.blood'
    if '--check' in sys.argv:assert p.read_text()==content
    else:p.write_text(content)
    print('Independent oracle: 3 fee/mass contexts, pinned v1 exact public digest with budget invariance, existing v0 signature negative in v1, 18 mode digests/invalid signatures, 7 dependency tests. SHA256',hashlib.sha256(content.encode()).hexdigest())
if __name__=='__main__':main()
