#!/usr/bin/env python3
"""Independent public/synthetic Rust covenant context + BLAKE2b digest oracle.
No private fixture, signing, live state, network or signature operations."""
from pathlib import Path
import hashlib,struct,copy,sys
HERE=Path(__file__).resolve().parent
C=10**12
q=lambda x:struct.pack('<Q',x)
w=lambda x:struct.pack('<H',x)
d=lambda x:struct.pack('<I',x)
zero=bytes(32)
def word(i):return bytes(24)+q(i)
def h(x,key=b'CovenantID'):return hashlib.blake2b(x,digest_size=32,key=key).digest()
def spk(s,ver=0):return w(ver)+q(len(s))+s
def op(i):return i['id']+d(i['index'])
def pre(t,a,indices):
    return op(t['ins'][a])+q(len(indices))+b''.join(d(j)+q(t['out'][j]['value'])+spk(t['out'][j]['script'],t['out'][j].get('version',0)) for j in indices)
def gid(t,a,idx):return h(pre(t,a,idx))
def mass(t):
    p=lambda s,c:(63+len(s)+(32 if c is not None else 0)+99)//100
    ic=[(p(i['script'],i['cid']),i['value'])for i in t['ins']]
    oc=[(p(o['script'],o['binding']),o['value'])for o in t['out']]
    ip,op_=sum(a for a,v in ic),sum(a for a,v in oc)
    ho=sum(C*a*a//v for a,v in oc)
    hi=sum(C*a*a//v for a,v in ic)if ip==1 or op_==1 or ip==op_==2 else ip*(C//max(1,sum(v for a,v in ic)//ip))
    return max(0,ho-hi)
def context(t):
    auth=[[]for i in t['ins']];shared={};genesis={}
    for idx,i in enumerate(t['ins']):
        if i['cid'] is not None:shared.setdefault(i['cid'],[[],[]])[0].append(idx)
    for idx,o in enumerate(t['out']):
        if o['binding'] is None:continue
        a,c=o['binding'];assert a<len(t['ins'])
        if t['ins'][a]['cid']==c:
            auth[a].append(idx);shared[c][1].append(idx)
        else:genesis.setdefault((a,c),[]).append(idx)
    for (a,c),indices in genesis.items():assert gid(t,a,indices)==c
    return auth,shared,genesis
def digest(t,idx,mode,ecdsa=False):
    hash_=lambda b:h(b,b'TransactionSigningHash')
    i=t['ins'][idx];base=mode&7;acp=mode&128
    ph=zero if acp else hash_(b''.join(op(a)for a in t['ins']))
    seq=zero if acp or base!=1 else hash_(b''.join(q(a['sequence'])for a in t['ins']))
    def output(o):
        return q(o['value'])+spk(o['script'])+(b'\x00' if o['binding'] is None else b'\x01'+w(o['binding'][0])+o['binding'][1])
    outs=zero if base==2 or (base==4 and idx>=len(t['out'])) else hash_(b''.join(output(o)for o in (t['out'][idx:idx+1]if base==4 else t['out'])))
    b=w(1)+ph+seq+op(i)+spk(i['script'])+q(i['value'])+q(i['sequence'])+outs+q(0)+bytes(20)+q(0)+zero+bytes([mode])
    hd=hash_(b)
    return hashlib.sha256(hashlib.sha256(b'TransactionSigningHashECDSA').digest()+hd).digest()if ecdsa else hd
def inp(j,cid=None,script=b'',same=False):
    return dict(id=zero if same else word(j),index=j if same else 0,value=1000,script=script,cid=cid,sequence=0)
def out(v=100,script=b'',binding=None):return dict(value=v,script=script,binding=binding)
def bind(t,a,idx):
    c=gid(t,a,idx)
    for i in idx:t['out'][i]['binding']=(a,c)
    return c
def arr(b):return '['+','.join(map(str,b))+']'
def hx(b):return f'hex_bytes("{b.hex()}")'
def binding(b):
    return '.None' if b is None else f'.Some(kaspa.validation.Covenant{{authorizing_input:{b[0]},id:{arr(b[1])}}})'
def fixture(name,t):
    ins=','.join(f'kaspa.validation.Input{{transaction_id:{arr(i["id"])},index:{i["index"]},signature_script:[],sequence:{i["sequence"]},commit:.Budget(10)}}'for i in t['ins'])
    outs=','.join(f'kaspa.validation.Output{{value:{o["value"]}u64,script_version:{o.get("version",0)},script:{hx(o["script"])},covenant:{binding(o["binding"])}}}'for o in t['out'])
    entries=','.join(f'kaspa.context_validation.UtxoEntry{{transaction_id:{arr(i["id"])},index:{i["index"]},unspent:true,amount:{i["value"]}u64,script_version:0,script:{hx(i["script"])},block_daa_score:0,is_coinbase:false,covenant_id:{".None" if i["cid"] is None else ".Some("+arr(i["cid"])+")"}}}'for i in t['ins'])
    return f'''fn {name}_tx()->kaspa.validation.Tx{{
    kaspa.validation.Tx{{version:1,inputs:[{ins}],outputs:[{outs}],lock_time:0,subnet:[0u8;20],gas:0,payload:[],storage_mass:{mass(t)}u64}}
}}
fn {name}_view()->Vec<kaspa.context_validation.UtxoEntry>{{[{entries}]}}'''
def intbytes(n):
    if n==0:return b''
    val=abs(n);b=val.to_bytes((val.bit_length()+7)//8,'little')
    if b[-1]&128:b+=bytes([128 if n<0 else 0])
    elif n<0:b=b[:-1]+bytes([b[-1]|128])
    return b
def main():
    root=HERE/'../..'
    for path,expected in [
      ('crypto/txscript/src/covenants.rs','152ff055a603aa50cc24fdf8a8ae281b944892e1c0a55631425652cd54c08ec0'),
      ('consensus/core/src/hashing/covenant_id.rs','fd175de39395670f97e9d58bf35e4066cbfd086c0b03f7a09eef7c8111dcce95'),
      ('consensus/core/src/tx.rs','23a2a831a1670505927bf660ac12d8bd76d240903bce5605fb0dc8454237c695'),
      ('crypto/txscript/src/opcodes/mod.rs','d69e5a00dbc0a27f07c244bc986eeb22069492b6f8151aa2847447ad4ed00ad4')]:
        assert hashlib.sha256((root/path).read_bytes()).hexdigest()==expected
    # Pinned Transaction.populate_genesis_covenants exactly: one anchor, eight outputs.
    plan=dict(ins=[inp(0)],out=[out()for _ in range(8)])
    # Pinned create_genesis_tx continuation_with_genesis scenario (adapted to valid native v1 tags).
    mix=dict(ins=[inp(0,word(42))],out=[out(binding=(0,word(42))),out(),out(),out()])
    g1=bind(mix,0,[1,3]);g2=bind(mix,0,[2])
    # Pinned opcodes.rs introspection group ordering, adapted from artificial version 5 to native v1.
    intros=dict(ins=[inp(i,word(c),b'\x51',True)for i,c in enumerate([1,2,1,1,2])],
      out=[out(v,b'\x51',None if a is None else(a,word(c)))for v,a,c in [(11,0,1),(22,3,1),(33,1,2),(44,None,None),(55,3,1),(66,4,2)]])
    absent=dict(ins=[inp(0,word(42))],out=[out(100),out(200)])
    zero_case=dict(ins=[inp(0,zero,b'\x51'*34),inp(1,None,b'\x51'*34)],
      out=[out(500,b'\x51'*34,(0,zero)),out(500,b'\x51'*34)])
    genesis_only=dict(ins=[inp(0),inp(1)],out=[out(),out(),out()])
    bind(genesis_only,0,[0,2]);bind(genesis_only,1,[1])
    t=['namespace kaspa.covenant','// Pinned public unit shapes adapted to native v1, plus synthetic cases.']
    for name,case in [('plan',plan),('mixed',mix),('intros',intros),('absent',absent),('zero_case',zero_case),('genesis_only',genesis_only)]:
        auth,shared,genesis=context(case)
        t.append(fixture(name,case))
        fee=sum(i['value']for i in case['ins'])-sum(o['value']for o in case['out'])
        lines=[f'test "independent contextual groups {name}" {{',f'    let .Ok(c)=check_context({name}_tx(),{name}_view(),ctx()) else {{assert false;return}}',
              f'    assert c.fee=={fee}u64 && c.storage_mass=={mass(case)}u64',
              f'    assert c.shared.len()=={len(shared)} && c.genesis.len()=={len(genesis)}']
        for i,a in enumerate(auth):
            lines.append(f'    assert same_numbers(c.auth_outputs[{i}],[{",".join(map(str,a))}])')
        for i,(k,(ii,oo))in enumerate(shared.items()):
            lines.append(f'    assert same_bytes(c.shared[{i}].id,{hx(k)}) && same_numbers(c.shared[{i}].input_indices,[{",".join(map(str,ii))}]) && same_numbers(c.shared[{i}].output_indices,[{",".join(map(str,oo))}])')
        for j,((a,cid),inds)in enumerate(genesis.items()):
            lines.append(f'    assert c.genesis[{j}].authorizing_input=={a} && same_bytes(c.genesis[{j}].id,{hx(cid)}) && c.genesis[{j}].output_indices.len()=={len(inds)}')
            for k,idx in enumerate(inds):lines.append(f'    assert c.genesis[{j}].output_indices[{k}]=={idx}')
        lines.append('}');t.append('\n'.join(lines))
    for label,case,a,idx in [('A',plan,0,[1,3,7]),('B',plan,0,[2,4,5]),('noncontiguous mixed',mix,0,[1,3]),('single mixed',mix,0,[2]),('multiple inputs',genesis_only,1,[1])]:
        name='plan' if case is plan else 'mixed' if case is mix else 'genesis_only'
        vec='['+','.join(map(str,idx))+']'
        t.append(f'''test "independent covenant ID {label}" {{
    let tx={name}_tx()
    let .Ok(p)=genesis_preimage(tx,{a},{vec}) else {{assert false;return}}
    let .Ok(id)=genesis_id(tx,{a},{vec}) else {{assert false;return}}
    assert same_bytes(p,{hx(pre(case,a,idx))}) && same_bytes(id,{hx(gid(case,a,idx))})
}}''')
    def step(name,fixture,code,args,value):
        t.append(f'''test "covenant opcode {name}" {{
    let .Ok(s)=covenant_step({fixture}_tx(),{fixture}_view(),ctx(),.Some(0),{code},[[0x42],{','.join(hx(a)for a in args)}],100) else {{assert false;return}}
    assert s.stack.len()==2 && same_bytes(s.stack[0],[0x42]) && same_bytes(s.stack[1],{hx(value)})
    assert s.used_script_units=={len(value)}
}}''')
    # Exact pinned auth_output_count / auth_output_idx / group opcodes.
    for i,n in enumerate([1,1,0,2,1]):step(f'auth count {i}','intros',0xcb,[intbytes(i)],intbytes(n))
    for i,k,idx in [(0,0,0),(1,0,2),(3,0,1),(3,1,4),(4,0,5)]:step(f'auth index {i} {k}','intros',0xcc,[intbytes(i),intbytes(k)],intbytes(idx))
    for code,nums in [(0xd0,[3,2,0]),(0xd2,[3,2,0])]:
        for i,n in enumerate(nums,1):step(f'{code:02x} count {i}','intros',code,[word(i)],intbytes(n))
    for code,c,k,idx in [(0xd1,1,0,0),(0xd1,1,2,3),(0xd2,1,0,3),(0xd3,1,0,0),(0xd3,1,2,4),(0xd3,2,1,5)]:
        if code==0xd2:continue
        step(f'{code:02x} index {c} {k}','intros',code,[word(c),intbytes(k)],intbytes(idx))
    for i,c in [(0,1),(1,2),(3,1)]:step(f'input cov id {i}','intros',0xcf,[intbytes(i)],word(c))
    for i,c in [(0,1),(2,2),(3,0)]:step(f'output cov id {i}','intros',0xd5,[intbytes(i)],word(c))
    for i,a in [(0,0),(1,3),(3,-1)]:step(f'authorizer {i}','intros',0xd6,[intbytes(i)],intbytes(a))
    step('genesis id directly visible','mixed',0xd5,[intbytes(1)],g1)
    step('genesis authorizer directly visible','mixed',0xd6,[intbytes(1)],intbytes(0))
    step('genesis excluded from shared count','mixed',0xd2,[g1],b'')
    step('none direct id zero','zero_case',0xcf,[intbytes(1)],zero)
    step('present zero direct id zero','zero_case',0xcf,[intbytes(0)],zero)
    step('present zero group count not none','zero_case',0xd0,[zero],intbytes(1))
    step('present zero authorized output count','zero_case',0xd2,[zero],intbytes(1))
    for mode in [1,2,4,129,130,132]:
        for alg in [False,True]:
            t.append(f'''test "exact v1 covenant digest mode {mode} ECDSA {str(alg).lower()}" {{
    let .Ok(h)=covenant_digest(intros_tx(),intros_view(),ctx(),0,{mode},{str(alg).lower()}) else {{assert false;return}}
    assert same_bytes(h,{hx(digest(intros,0,mode,alg))})
}}''')
    changed=copy.deepcopy(intros);changed['out'][0]['binding']=(3,word(1))
    assert digest(changed,0,1)!=digest(intros,0,1)
    assert digest(changed,0,2)==digest(intros,0,2)
    for mode in [1,2,4]:
        t.append(f'''test "v1 digest authorizer field change mode {mode}" {{
    let tx=intros_tx();let v=intros_view()
    tx.outputs[0].covenant=.Some(kaspa.validation.Covenant{{authorizing_input:3,id:{arr(word(1))}}})
    let .Ok(h)=covenant_digest(tx,v,ctx(),0,{mode},false) else {{assert false;return}}
    assert same_bytes(h,{hx(digest(changed,0,mode))})
}}''')
    text='\n\n'.join(t)+'\n';p=HERE/'public_vectors_tests.blood'
    if '--check' in sys.argv:assert p.read_text()==text
    else:p.write_text(text)
    print('Public pinned context/group shapes + independent exact ID, mass, v1 digest and opcode vectors; SHA256',hashlib.sha256(text.encode()).hexdigest())
if __name__=='__main__':main()
