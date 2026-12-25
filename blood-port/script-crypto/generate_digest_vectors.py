"""Translate actual pinned Rusty Kaspa sighash.rs known-answer fixtures.
An independent Python stdlib oracle computes every preimage and checks
BLAKE2b against the published expected signature hash before emission.
No private key, signature operation, wallet, live UTXO lookup or network.
Also generate synthetic v1 covenant cases and independent ECDSA domain
wrapper results. Uses only public fixture material in the supplied archive.
"""
import hashlib,re,json,struct,copy
from pathlib import Path
root=Path(__file__).resolve().parents[2]
source=root/'consensus/core/src/hashing/sighash.rs'
text=source.read_text()
tid=bytes.fromhex(re.search(r'let prev_tx_id = TransactionId::from_str\("([0-9a-f]+)"\)',text).group(1))
s1,s2=(bytes.fromhex(s) for s in re.findall(r'faster_hex::hex_decode\("([0-9a-f]+)"',text)[:2])
q=lambda x:struct.pack('<Q',x)
d=lambda x:struct.pack('<I',x)
w=lambda x:struct.pack('<H',x)
def h(x):return hashlib.blake2b(x,digest_size=32,key=b'TransactionSigningHash').digest()
def ecdsa(x):return hashlib.sha256(hashlib.sha256(b'TransactionSigningHashECDSA').digest()+x).digest()
ZERO=bytes(32)
def fixture(mode):
    return dict(version=int(mode==1),inputs=[dict(txid=tid,index=i,seq=i,commit=(int(mode==1),(i+1)*11 if mode==1 else 0),value=(i+1)*100,spkv=0,spk=s1 if not i else s2) for i in range(3)],
        outputs=[dict(value=300,spkv=0,spk=s,cov=None) for s in [s2,s1]],lock=1615462089000,
        subnet=bytes(range(1,11))+bytes(10) if mode==2 else bytes(20),
        gas=250 if mode==2 else 0,payload=bytes(range(10,21)) if mode==2 else b'')
def spk(o):return w(o['spkv'])+q(len(o['spk']))+o['spk']
def outpoint(i):return i['txid']+d(i['index'])
def out(o,v):
    b=q(o['value'])+spk(o)
    if v>=1:
        b+=bytes([int(o['cov'] is not None)])
        if o['cov'] is not None:
            n,tid=o['cov'];b+=w(n)+tid
    return b
def preimage(tx,idx,ty):
    acp=bool(ty&128);base=ty&7;v=tx['version']
    inputs,outputs=tx['inputs'],tx['outputs'];i=inputs[idx]
    sigop=lambda v:bytes([v['commit'][1] if not v['commit'][0] else 0])
    ph=ZERO if acp else h(b''.join(map(outpoint,inputs)))
    seq=ZERO if acp or base!=1 else h(b''.join(q(x['seq'])for x in inputs))
    b=w(v)+ph+seq
    if v==0:b+=ZERO if acp else h(b''.join(sigop(x) for x in inputs))
    b+=outpoint(i)+spk(i)+q(i['value'])+q(i['seq'])
    if v==0:b+=sigop(i)
    if base==2 or (base==4 and idx>=len(outputs)):oh=ZERO
    elif base==4:oh=h(out(outputs[idx],v))
    else:oh=h(b''.join(out(o,v)for o in outputs))
    phash=ZERO if tx['subnet']==bytes(20) and not tx['payload'] else h(q(len(tx['payload']))+tx['payload'])
    b+=oh+q(tx['lock'])+tx['subnet']+q(tx['gas'])+phash+bytes([ty])
    return b
modes={'SIG_HASH_ALL':1,'SIG_HASH_NONE':2,'SIG_HASH_SINGLE':4}
modes.update({k+'_ANYONE_CAN_PAY':v+128 for k,v in list(modes.items())})
fixtures={'native_populated_tx':0,'native_populated_tx_v1':1,'subnetwork_populated_tx':2}
pat=r'TestVector\s*\{\s*name:\s*"([^"]+)",\s*populated_tx:\s*&([A-Za-z0-9_]+),\s*hash_type:\s*([A-Z_]+),\s*input_index:\s*(\d+),\s*action:\s*ModifyAction::([A-Za-z]+)(?:\((\d+)\))?,\s*expected_hash:\s*"([0-9a-f]+)"'
cases=re.findall(pat,text)
count=text.count('TestVector {')
assert len(cases)==count, (len(cases),count)
lines=['// Generated from pinned Rust fixture with Python stdlib preimage oracle.',
       'namespace kaspa.script_crypto','']
for k,(name,fix,mode,idx,action,j,expected) in enumerate(cases):
    v=fixtures[fix];ty=modes[mode];idx=int(idx);j=int(j or 0);tx=fixture(v)
    code=[]
    if action=='Output':tx['outputs'][j]['value']=100;code=[f't.outputs[{j}].value=100']
    elif action=='Input':tx['inputs'][j]['index']=2;code=[f't.inputs[{j}].index=2']
    elif action=='ComputeBudget':tx['inputs'][j]['commit']=(1,1234);code=[f't.inputs[{j}].commit=.Budget(1234)']
    elif action=='SigOpCount':tx['inputs'][j]['commit']=(0,123);code=[f't.inputs[{j}].commit=.Sigops(123)']
    elif action=='AmountSpent':tx['inputs'][j]['value']=666;code=[f't.inputs[{j}].utxo_value=666']
    elif action=='PrevScriptPublicKey':
        tx['inputs'][j]['spk']+=bytes([1,2,3]);code=[f't.inputs[{j}].utxo_script.push_bytes([1u8,2,3])']
    elif action=='Sequence':tx['inputs'][j]['seq']=12345;code=[f't.inputs[{j}].sequence=12345']
    elif action=='Payload':tx['payload']=bytes([6,6,6,4,2,0,1,3,3,7]);code=['t.payload=[6,6,6,4,2,0,1,3,3,7]']
    elif action=='Gas':tx['gas']=1234;code=['t.gas=1234']
    elif action=='SubnetworkId':tx['subnet']=bytes([6,6,6,4,2,0,1,3,3,7])+bytes(10);code=['t.subnet=[6,6,6,4,2,0,1,3,3,7,0,0,0,0,0,0,0,0,0,0]']
    elif action!='NoAction':raise ValueError(action)
    p=preimage(tx,idx,ty);actual=h(p)
    assert actual.hex()==expected,(name,actual.hex(),expected)
    lines += ['test '+json.dumps(f'pinned signature digest {k:02} {name}')+' {',f'    let t=fixture({v})']+['    '+s for s in code]
    lines += [f'    let .Ok(p)=signature_preimage(t,{idx},{ty}) else {{assert false;return}}',
              f'    assert same(p,hex("{p.hex()}"))',
              f'    let .Ok(s)=schnorr_digest(t,{idx},{ty}) else {{assert false;return}}',
              f'    assert same(s,hex("{expected}"))',
              f'    let .Ok(e)=ecdsa_digest(t,{idx},{ty}) else {{assert false;return}}',
              f'    assert same(e,hex("{ecdsa(actual).hex()}"))','}','']
print('All',len(cases),'independent Python hashes matched the pinned Rust expected signatures hashes before emitting')
# New extension vector family: v1 covenant output and unusual public amounts,
# non-native subnetwork with empty payload, versioned script.
for ty in modes.values():
    tx=fixture(1)
    tx['inputs'][1]['value']=10000000000000001
    tx['inputs'][1]['spkv']=7
    tx['outputs'][1]['cov']=(0x1234,bytes(range(32)))
    tx['subnet']=bytes([0,9])+bytes(18)
    p=preimage(tx,1,ty);s=h(p)
    lines += [f'test "independent v1 covenant digest mode {ty}" {{',
              '    let t=fixture(1)',
              '    t.inputs[1].utxo_value=10000000000000001;t.inputs[1].utxo_script_version=7',
              '    t.outputs[1].covenant=.Some(Covenant {authorizing_input:0x1234,id:['+','.join(map(str,range(32)))+']})',
              '    t.subnet=[0,9,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0]',
              f'    let .Ok(p)=signature_preimage(t,1,{ty}) else {{assert false;return}}',
              f'    assert same(p,hex("{p.hex()}"))',
              f'    let .Ok(s)=schnorr_digest(t,1,{ty}) else {{assert false;return}}',
              f'    assert same(s,hex("{s.hex()}"))',
              f'    let .Ok(e)=ecdsa_digest(t,1,{ty}) else {{assert false;return}}',
              f'    assert same(e,hex("{ecdsa(s).hex()}"))','}','']
Path(__file__).with_name('digest_vectors_tests.blood').write_text('\n'.join(lines))
print('Source SHA256',hashlib.sha256(source.read_bytes()).hexdigest())
print('Generated',len(cases)+6,'test cases')
