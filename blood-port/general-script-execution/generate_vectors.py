#!/usr/bin/env python3
"""Public pinned opcode fixture selection and independently encoded contextual tests.
No running reference signing, private keys, network or user transaction data."""
from pathlib import Path
import copy,hashlib,importlib.util,json,re,sys
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod);return mod
cov=load('cov',HERE/'../covenant-context/generate_vectors.py')
pub=load('public',HERE/'../script-signature-context/generate_vectors.py')
multi=load('multi',HERE/'../p2sh-multisig-context/generate_vectors.py')
# Reuse the earlier deterministic translator definitions only, not the generator
# body that writes files. We duplicate the parser to keep the previous package intact.
names={}
for line in (ROOT/'crypto/txscript/src/opcodes/mod.rs').read_text().splitlines():
    m=re.search(r'opcode (?:\|([A-Za-z0-9]+)\| )?(Op[A-Za-z0-9]+)<0x([0-9a-fA-F]+),',line)
    if m:
        alias,name,num=m.groups()
        for n in (alias,name):
            if n:names[n.upper()]=int(num,16);names[n[2:].upper()]=int(num,16)
def push(b):
    if not b:return b'\x00'
    if len(b)<=75:return bytes([len(b)])+b
    if len(b)<=255:return b'\x4c'+bytes([len(b)])+b
    if len(b)<=65535:return b'\x4d'+len(b).to_bytes(2,'little')+b
    return b'\x4e'+len(b).to_bytes(4,'little')+b
def canon(b):
    if len(b)==1 and 1<=b[0]<=16:return bytes([0x50+b[0]])
    if b==b'\x81':return b'\x4f'
    return push(b)
def num(n):return canon(cov.intbytes(n))
def translate(s):
    out=b''
    for ln in s.splitlines():
        for t in ln.split('#')[0].split():
            try:out+=num(int(t));continue
            except ValueError:pass
            if t.startswith('0x'):out+=bytes.fromhex(t[2:]);continue
            if t.startswith("'") and t.endswith("'"):out+=canon(t[1:-1].encode());continue
            out+=bytes([names[t.replace('_','').upper()]])
    return out
def op(n):return bytes([n])
def hx(b):return f'hex_bytes("{b.hex()}")'
def arr(b):return '['+','.join(map(str,b))+']'
def make(sig,spk,seq=0,lock=0,budget=300):
    return dict(version=1,lock=lock,payload=b'',ins=[dict(id=bytes(32),index=0,value=10_000_000_000,script=spk,cid=None,sequence=seq,witness=sig,budget=budget,daa=0,coinbase=False)],out=[dict(value=9_000_000_000,script=b'\x51',binding=None)])
def fixture(name,t):
    v=t['version']
    ins=','.join(f'kaspa.validation.Input{{transaction_id:{arr(i["id"])},index:{i["index"]},signature_script:{hx(i["witness"])},sequence:{i["sequence"]}u64,commit:{" .Sigops" if v==0 else " .Budget"}({i["budget"]})}}' for i in t['ins'])
    outs=','.join(f'kaspa.validation.Output{{value:{o["value"]}u64,script_version:{o.get("version",0)},script:{hx(o["script"])},covenant:{cov.binding(o["binding"])}}}' for o in t['out'])
    entries=','.join(f'kaspa.context_validation.UtxoEntry{{transaction_id:{arr(i["id"])},index:{i["index"]},unspent:true,amount:{i["value"]}u64,script_version:{i.get("version",0)},script:{hx(i["script"])},block_daa_score:{i["daa"]}u64,is_coinbase:{str(i["coinbase"]).lower()},covenant_id:{".None" if i["cid"] is None else ".Some("+arr(i["cid"])+")"}}}' for i in t['ins'])
    return f'''fn {name}_tx()->kaspa.validation.Tx{{
    kaspa.validation.Tx{{version:{v},inputs:[{ins}],outputs:[{outs}],lock_time:{t["lock"]}u64,subnet:[0u8;20],gas:0,payload:{hx(t["payload"])},storage_mass:{cov.mass(t)}u64}}
}}
fn {name}_view()->Vec<kaspa.context_validation.UtxoEntry>{{[{entries}]}}'''
def synth_case(name,t,cost=None,expected=None,index=0):
    test=f'assert execute_input({name}_tx(),{name}_view(),ctx(),{index}) is .Err({expected})' if expected else f'''let .Ok(r)=execute_input({name}_tx(),{name}_view(),ctx(),{index}) else{{assert false;return}}
    assert equal(r.stack[0],[1]) && r.stack.len()==1 && r.used_script_units=={cost}'''
    return fixture(name,t)+f'''\ntest "{name}" {{
    {test}
}}'''
def legacy(t,wit,budget=1,daa=0):
    return dict(version=0,lock=t.get('lock',0),payload=b'',ins=[dict(id=t['id'],index=t['index'],value=t['value'],script=t['script'],cid=None,sequence=t['sequence'],witness=wit,budget=budget,daa=daa,coinbase=False)],out=[dict(value=v,script=s,binding=None)for v,s in t['out']])
def main():
    for path,expected in [
      ('crypto/txscript/src/opcodes/mod.rs','d69e5a00dbc0a27f07c244bc986eeb22069492b6f8151aa2847447ad4ed00ad4'),
      ('crypto/txscript/src/lib.rs','365a6f05b7cfe747f6003774591f02c6dfeec9f91456931d2226edf04012ae41'),
      ('crypto/txscript/src/data_stack.rs','1ca3024dc0eb1d7eb431d9e643cf1191d55f88daa0b7846bcf0077a502f5ea58'),
      ('crypto/txscript/test-data/script_tests.json','be49304b40f56e83240f73be088626aa8e441a0b319372239bb5fe4911dc99aa')]:
        assert hashlib.sha256((ROOT/path).read_bytes()).hexdigest()==expected
    rows=json.loads((ROOT/'crypto/txscript/test-data/script_tests.json').read_bytes())
    selected=list(range(370,420))+[485,486,585,586,587]+list(range(659,673))+list(range(674,708))+list(range(829,836))+list(range(949,957))+list(range(969,972))+[973,974,975,976]
    texts=['namespace kaspa.general_script','// Exact fixture script bytes and labels from pinned script_tests.json.']
    for i in selected:
        row=rows[i];sig,spk=map(translate,row[:2]);label=row[3]
        if len(spk)>131072:raise ValueError(i)
        # JSON harness's input sequence is finalized (max). Use an actual
        # funded synthetic view instead of the Rust mock's zero value.
        seq=(1<<64)-1 if i in (486,970,971) else 0
        t=make(sig,spk,seq=seq)
        texts.append(f'''test "pinned opcode corpus row {i} {label}" {{
    assert reference({hx(sig)},{hx(spk)},{cov.mass(t)}u64,{seq}u64,"{label}")
}}''')
    # Upstream introspection test structure (version=5, subnet=9, gas=777
    # was a deliberately artificial Rust engine test). Use native real v1,
    # preserve two input/two output shape and scripts, actual payload 100 bytes.
    base=dict(version=1,lock=123,payload=bytes(range(100)),ins=[
      dict(id=bytes(32),index=0,value=10_000_000_000,script=b'\x51\x51',cid=None,sequence=0x1122334455667788,witness=push(b'\xaa\xbb\xcc'),budget=300,daa=100,coinbase=True),
      dict(id=bytes([9])*32,index=1,value=20_000_000_000,script=b'\x52\x53',version=0x1234,cid=None,sequence=0x0fedcba987654321,witness=push(b'\x11'),budget=300,daa=200,coinbase=False)],out=[
      dict(value=11_000_000_000,script=b'\x51\x52\x53',version=0x1234,binding=None),
      dict(value=18_000_000_000,script=b'\x54\x55',binding=None)])
    # Exact pushed data sizes plus true result byte, and SPK surcharge.
    cases=[]
    def ncase(name,prefix,code,expected):
        cases.append((name,prefix+op(code)+num(expected)+op(0x87),len(cov.intbytes(expected))+1))
    def bcase(name,prefix,code,expected):
        cases.append((name,prefix+op(code)+push(expected)+op(0x87),len(expected)+1))
    ncase('version',b'',0xb2,1);ncase('input_count',b'',0xb3,2);ncase('output_count',b'',0xb4,2);ncase('lock_time',b'',0xb5,123)
    bcase('subnet',b'',0xb6,bytes(20));ncase('gas',b'',0xb7,0)
    bcase('payload_slice',num(1)+num(4),0xb8,bytes([1,2,3]))
    ncase('input_index',b'',0xb9,0);bcase('outpoint_id',num(1),0xba,bytes([9])*32);ncase('outpoint_index',num(1),0xbb,1)
    bcase('witness_slice',num(0)+num(1)+num(3),0xbc,b'\xaa\xbb')
    bcase('sequence_le',num(0),0xbd,base['ins'][0]['sequence'].to_bytes(8,'little'))
    ncase('input_amount',num(1),0xbe,20_000_000_000)
    bcase('input_spk_be_version',num(1),0xbf,b'\x12\x34\x52\x53')
    ncase('input_daa',num(1),0xc0,200);ncase('coinbase_true',num(0),0xc1,1);ncase('coinbase_false',num(1),0xc1,0)
    ncase('output_amount',num(0),0xc2,11_000_000_000);bcase('output_spk_be_version',num(0),0xc3,b'\x12\x34\x51\x52\x53')
    ncase('payload_len',b'',0xc4,100);ncase('input_spk_len',num(1),0xc5,4)
    bcase('input_spk_substr_cross_version',num(1)+num(1)+num(4),0xc6,b'\x34\x52\x53')
    ncase('output_spk_len',num(0),0xc7,5);bcase('output_spk_substr_cross_version',num(0)+num(1)+num(3),0xc8,b'\x34\x51')
    ncase('witness_len',num(0),0xc9,4)
    bcase('nonminimal_index',push(b'\x01\x00\x00\x00\x00'),0xba,bytes([9])*32)
    bcase('empty_payload_slice',num(100)+num(100),0xb8,b'')
    for name,script,cost in cases:
        t=copy.deepcopy(base);t['ins'][0]['script']=b'\x75'+script
        texts.append(synth_case('introspect_'+name,t,cost+max(0,len(t['ins'][0]['script'])-35)*100))
    # Real context and script bounds, including exact pinned CLTV/CSV unsigned
    # byte semantics with nonminimal padding and flags.
    for name,sig,spk,seq,lock,e in [
      ('cltv_zero',b'\x00',b'\xb0\x51',0,1,None),
      ('cltv_padded',push(b'\x7f\x00\x00'),b'\xb0\x51',0,0x800000,None),
      ('cltv_9bytes',push(b'\x7f'+bytes(8)),b'\xb0\x51',0,0x800000,'.NumberTooBig'),
      ('cltv_mixed_types',push(b'\x7f\x00\x00\x00'),b'\xb0\x51',0,1_000_000_000_000,'.UnsatisfiedLockTime'),
      ('cltv_finalized_input',num(0),b'\xb0\x51',(1<<64)-1,1,'.UnsatisfiedLockTime'),
      ('cltv_operand_unsigned',push(b'\x81'),b'\xb0\x51',0,128,'.UnsatisfiedLockTime'),
      ('csv_zero',b'\x00',b'\xb1\x51',1,0,None),
      ('csv_padded',push(b'\x7f\x00\x00'),b'\xb1\x51',0x800000,0,None),
      ('csv_9bytes',push(b'\x7f'+bytes(8)),b'\xb1\x51',0x800000,0,'.NumberTooBig'),
      ('csv_disabled_tx',push(b'\x7f\x00\x00'),b'\xb1\x51',1<<63,0,'.UnsatisfiedLockTime'),
      ('csv_disabled_operand',push((1<<63).to_bytes(8,'little')),b'\xb1\x51',1<<63,0,None),
      ('csv_masked_high_bits',push(((1<<40)|7).to_bytes(8,'little')),b'\xb1\x51',9,0,None)]:
        texts.append(synth_case(name,make(sig,spk,seq,lock),0,expected=e))
    for name,s,expected in [
      ('negative_index',num(-1)+op(0xba),'.NegativeIndex'),('input_oob',num(2)+op(0xbe),'.InvalidInputIndex(2)'),
      ('output_oob',num(2)+op(0xc2),'.InvalidOutputIndex(2)'),('payload_oob',num(99)+num(101)+op(0xb8),'.OutOfBoundsSubstring(99,101,100)'),
      ('payload_reverse',num(4)+num(1)+op(0xb8),'.InvalidRange(4,1)'),('index_i32_over',num(2147483648)+op(0xba),'.NumberTooBig'),
      ('chain_accessor',push(bytes(32))+op(0xd4),'.ChainAccessorUnavailable'),('zk_unavailable',op(0xa6),'.ZkUnsupported'),
      ('disabled_skipped',num(0)+op(0x63)+op(0x80)+op(0x68)+num(1),'.DisabledOpcode(128)'),
      ('reserved_skipped',num(0)+op(0x63)+op(0x65)+op(0x68)+num(1),'.ReservedOpcode(101)'),
      ('unknown_active',op(0xdb),'.UnknownOpcode(219)'),('chain_skipped',num(0)+op(0x63)+op(0xd4)+op(0x68)+num(1),'.ChainAccessorUnavailable')]:
        t=copy.deepcopy(base);t['ins'][0]['script']=b'\x75'+s;texts.append(synth_case(name,t,expected=expected))
    # Unlike an unsupported capability, a known but invalid opcode in an
    # unexecuted conditional is skipped by pinned execute_opcode.
    t=make(b'',b'\x00\x63\xdb\x68\x51');texts.append(synth_case('invalid_opcode_unexecuted_reference',t,0))
    # Verified original upstream v0 signed P2PK with real exact original hash.
    old,wit,bad=pub.upstream_tx_fixture()
    texts.append(synth_case('upstream_legacy_schnorr',legacy(old,wit),100001))
    texts.append(synth_case('upstream_legacy_wrong_key',legacy(bad,wit),expected='.EvalFalse'))
    m=multi.fixture_from_source('check_multi_signature_test','check_last_sig_incorrect_multi_signature_test')
    assert multi.ordered(m)[0]=='Valid'
    t=legacy(m,m['witness'],m['sigops'],m['daa'])
    texts.append(fixture('legacy_multisig',t))
    native=['namespace kaspa.general_script','// Native exact pinned original signed v0 full ordered multisig positive.',
      f'''test "native actual general interpreter 2-of-4 upstream P2SH" {{
    let .Ok(r)=validate_programs(legacy_multisig_tx(),legacy_multisig_view(),ctx()) else{{assert false;return}}
    assert r.fee==10000 && r.storage_mass=={cov.mass(t)}u64 && r.inputs.len()==1
    assert r.inputs[0].used_sigops==4 && r.inputs[0].used_script_units=={multi.ordered(m)[3]} && r.inputs[0].allowed_script_units=={m["sigops"]*100000+9999}
    assert equal(r.inputs[0].stack[0],[1])
}}''']
    # Budget refusal before crypto. Altering budget on v1 does not alter digest;
    # known public raw checksig and ECDSA KAT positive have no signed tx claim.
    for i in (678,679):
        sig,spk=map(translate,rows[i][:2]);t=make(sig,spk,budget=9)
        ok=make(sig,spk,budget=30)
        texts.append(synth_case('stack_digest_success_'+str(i),ok,100001+max(0,len(spk)-35)*100))
        surcharge=max(0,len(spk)-35)*100
        # For these rows literal pushes only before crypto. No earlier metered bytes.
        texts.append(synth_case('stack_digest_budget_'+str(i),t,expected=f'.ExceededCommittedScriptUnits({100000+surcharge},99999)'))
    for filename,content in [('public_program_tests.blood','\n\n'.join(texts)+'\n'),('native-full-tests.blood.native','\n\n'.join(native)+'\n')]:
        p=HERE/filename
        if '--check' in sys.argv:assert p.read_text()==content
        else:p.write_text(content)
        print(filename,hashlib.sha256(content.encode()).hexdigest())
    print('Pinned JSON rows:',len(selected),'; contextual introspection variants:',len(cases),'; legacy genuine public P2PK/P2SH fixtures and exact locktime/sequence vectors.')
if __name__=='__main__':main()
