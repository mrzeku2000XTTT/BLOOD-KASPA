#!/usr/bin/env python3
"""Pinned public/synthetic contextual script program fixtures.
No signing/private material/network, no positive signed v1 claims."""
from pathlib import Path
import copy,hashlib,importlib.util,sys
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod);return mod
cov=load('cov',HERE/'../covenant-context/generate_vectors.py')
public=load('public',HERE/'../script-signature-context/generate_vectors.py')
def arr(b):return '['+','.join(map(str,b))+']'
def hx(b):return f'hex_bytes("{b.hex()}")'
def word(i):return bytes(24)+i.to_bytes(8,'little')
def num(n):
    if n==0:return b'\x00'
    if n==-1:return b'\x4f'
    if 1<=n<=16:return bytes([0x50+n])
    return push(cov.intbytes(n))
def push(b):
    if len(b)<=75:return bytes([len(b)])+b
    if len(b)<=255:return b'\x4c'+bytes([len(b)])+b
    return b'\x4d'+len(b).to_bytes(2,'little')+b
def spk_hash(s):return hashlib.blake2b(s,digest_size=32).digest()
def p2sh(s):return b'\xaa\x20'+spk_hash(s)+b'\x87'
def make_base():
    # Same direct/continuation covenant groups as pinned create_transaction_with_covenant.
    ins=[]
    for i,c in enumerate([1,2,1,1,2]):
        n=[1,1,0,2,1][i]
        script=b'\x75'+num(i)+b'\xcb'+num(n)+b'\x87'
        ins.append(dict(id=bytes(32),index=i,value=1000,script=script,cid=word(c),sequence=0,witness=b'\x51',budget=0))
    outs=[dict(value=v,script=b'\x51',binding=None if a is None else (a,word(c)))for v,a,c in [(11,0,1),(22,3,1),(33,1,2),(44,None,None),(55,3,1),(66,4,2)]]
    return dict(ins=ins,out=outs)
def fixture(name,t):
    inputs=','.join(f'kaspa.validation.Input{{transaction_id:{arr(i["id"])},index:{i["index"]},signature_script:{hx(i["witness"])},sequence:{i["sequence"]},commit:.Budget({i["budget"]})}}'for i in t['ins'])
    outs=','.join(f'kaspa.validation.Output{{value:{o["value"]},script_version:0,script:{hx(o["script"])},covenant:{cov.binding(o["binding"])}}}'for o in t['out'])
    entries=','.join(f'kaspa.context_validation.UtxoEntry{{transaction_id:{arr(i["id"])},index:{i["index"]},unspent:true,amount:{i["value"]},script_version:0,script:{hx(i["script"])},block_daa_score:0,is_coinbase:false,covenant_id:{".None" if i["cid"] is None else ".Some("+arr(i["cid"])+")"}}}'for i in t['ins'])
    return f'''fn {name}_tx()->kaspa.validation.Tx{{
    kaspa.validation.Tx{{version:1,inputs:[{inputs}],outputs:[{outs}],lock_time:0,subnet:[0u8;20],gas:0,payload:[],storage_mass:{cov.mass(t)}u64}}
}}
fn {name}_view()->Vec<kaspa.context_validation.UtxoEntry>{{[{entries}]}}'''
def main():
    source=HERE/'../../crypto/txscript/src/opcodes/mod.rs'
    assert hashlib.sha256(source.read_bytes()).hexdigest()=='d69e5a00dbc0a27f07c244bc986eeb22069492b6f8151aa2847447ad4ed00ad4'
    base=make_base();auth,shared,genesis=cov.context(base)
    assert [len(a)for a in auth]==[1,1,0,2,1] and not genesis
    text=['namespace kaspa.covenant_script','// Public pinned continuation group shape and synthetic actual program scripts.',fixture('base',base)]
    text.append(f'''test "all five actual covenant count script pairs succeed" {{
    let .Ok(p)=validate_programs(base_tx(),base_view(),ctx()) else{{assert false;return}}
    assert p.inputs.len()==5 && p.fee==4769 && p.storage_mass=={cov.mass(base)}u64
    assert p.inputs[0].used_script_units==2 && p.inputs[1].used_script_units==2
    assert p.inputs[2].used_script_units==1 && p.inputs[3].used_script_units==2 && p.inputs[4].used_script_units==2
    for r in p.inputs{{assert r.used_sigops==0 && r.stack.len()==1 && same(r.stack[0],[1])}}
}}''')
    # Each program is the actual previous-output script supplied to the
    # interpreter, not an external approved result.
    variants=[
      ('input_id',b'\x75'+num(0)+b'\xcf'+push(word(1))+b'\x87',33,False),
      ('group_count',b'\x75'+push(word(1))+b'\xd0'+num(3)+b'\x87',2,False),
      ('authorizer_none',b'\x75'+num(3)+b'\xd6'+num(-1)+b'\x87',2,False),
      ('authorized_index',b'\x75'+num(3)+num(1)+b'\xcc'+num(4)+b'\x87',2,False),
      ('group_output_index',b'\x75'+push(word(2))+num(1)+b'\xd3'+num(5)+b'\x87',2,False),
      ('output_id',b'\x75'+num(2)+b'\xd5'+push(word(2))+b'\x87',33,False),
      ('absent_output_id',b'\x75'+num(3)+b'\xd5'+push(bytes(32))+b'\x87',33,False),
      ('pure_control',b'\x75\x51\x63\x51\x67\x00\x68',0,False),
      ('pure_arithmetic',b'\x75\x52\x53\x93\x55\x87',2,False),
      ('hash_program',b'\x75'+push(b'abc')+b'\xaa'+push(spk_hash(b'abc'))+b'\x87',39,False),
      ('p2sh_redeem_count',base['ins'][0]['script'],2,True),
      ('p2sh_redeem_id',b'\x75'+num(0)+b'\xcf'+push(word(1))+b'\x87',33,True)
    ]
    for name,script,inner_cost,isp2sh in variants:
        t=copy.deepcopy(base)
        if isp2sh:
            t['ins'][0]['script']=p2sh(script)
            t['ins'][0]['witness']=b'\x51'+push(script)
            cost=2*len(script)+33+inner_cost
        else:
            t['ins'][0]['script']=script
            cost=max(0,len(script)-35)*100+inner_cost
        cov.context(t)
        text.append(fixture(name,t))
        text.append(f'''test "actual contextual script success {name}" {{
    let .Ok(r)=execute_input({name}_tx(),{name}_view(),ctx(),0) else{{assert false;return}}
    assert r.used_script_units=={cost} && r.allowed_script_units==9999 && r.used_sigops==0
    assert r.stack.len()==1 && same(r.stack[0],[1])
}}''')
    for name,script in [('unsupported_inactive',b'\x75\x00\x63\xd4\x68\x51'),
      ('dirty_stack',b'\x75\x51\x51'),('long_surcharge',b'\x75'+b'\x51\x75'*100+b'\x51'),
      ('bad_branch',b'\x75\x51\x63\x51')]:
        t=copy.deepcopy(base);t['ins'][0]['script']=script;text.append(fixture(name,t))
    # Existing upstream PUBLIC raw signature KAT witnesses, intentionally mismatched
    # to a synthetic covenant-bearing v1 P2PK context. No manufactured signing.
    for label in ('schnorr','ecdsa'):
        prev,witness,key,msg=public.upstream_fixture(label)
        assert public.oracle.verify(label,key,msg,witness[1:-1])=='Valid'
        t=dict(ins=[dict(id=word(9),index=0,value=10000,script=prev['script'],cid=word(1),sequence=0,witness=witness,budget=10)],
          out=[dict(value=9000,script=prev['script'],binding=(0,word(1)))])
        dg=cov.digest(t,0,1,label=='ecdsa')
        assert public.oracle.verify(label,key,dg,witness[1:-1])=='Invalid'
        text.append(fixture(label,t))
        text.append(f'''test "actual {label} invalid signature in covenant v1 script" {{
    let t={label}_tx();let v={label}_view();let c=ctx()
    let .Ok(d)=kaspa.covenant.covenant_digest(t,v,c,0,1,{str(label=='ecdsa').lower()}) else{{assert false;return}}
    assert same(d,{hx(dg)})
    assert execute_input(t,v,c,0) is .Err(.EvalFalse)
}}''')
    content='\n\n'.join(text)+'\n';p=HERE/'public_program_tests.blood'
    if '--check' in sys.argv:assert p.read_text()==content
    else:p.write_text(content)
    print('Independent public program metadata/mass/byte-unit expectations: 5-input context success, 12 single script successes incl P2SH/hash/control, 2 existing raw signatures fail under new v1 digest. SHA256',hashlib.sha256(content.encode()).hexdigest())
if __name__=='__main__':main()
