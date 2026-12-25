#!/usr/bin/env python3
"""Pinned source transaction identity, independent exact root and mass vectors.
No private data, signing, network, or previous package writes."""
from pathlib import Path
import copy,hashlib,importlib.util,struct,sys,json,re
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod);return mod
cov=load('cov',HERE/'../covenant-context/generate_vectors.py')
pub=load('public',HERE/'../script-signature-context/generate_vectors.py')
multi=load('multi',HERE/'../p2sh-multisig-context/generate_vectors.py')
sys.path.insert(0,str(HERE/'../transaction-codec/fixtures'))
from blake3_fixture import keyed
# Execute pure independent MuHash oracle definitions only; the former generator
# has top-level fixture writes, which we must not execute.
p=HERE/'../utxo-commitment/generate_fixtures.py'
scope={'__file__':str(p),'__name__':'read_only'}
exec(compile(p.read_text().split('rust=RUST.read_text()',1)[0],str(p),'exec'),scope)
root=scope['finalize']
assert root()==bytes.fromhex('544eb3142c000f0ad2c76ac41f4222abbababed830eeafee4b6dc56b52d5cac0')
def q(n,w=8):return int(n).to_bytes(w,'little')
def var(b):return q(len(b))+b
def blake(data,key):return hashlib.blake2b(data,key=key,digest_size=32).digest()
def cp(t,full):
    v=t['version'];p=q(v,2)+q(len(t['ins']))
    for i in t['ins']:
        p+=i['id']+q(i['index'],4)+var(i['witness'] if full else b'')
        if v==0 and full:p+=q(i['budget'],1)
        p+=q(i['sequence'])
        if v==1 and full:p+=q(i['budget'],2)
    p+=q(len(t['out']))
    for o in t['out']:
        p+=q(o['value'])+q(o.get('version',0),2)+var(o['script'])
        if v==1:
            c=o['binding'];p+=b'\x00' if c is None else b'\x01'+q(c[0],2)+c[1]
        else:assert o['binding'] is None
    p+=q(t['lock'])+t['subnet']+q(t['gas'])+var(b'' if v==1 and not full else t['payload'])
    if full and (v==1 or t['mass']!=0):p+=q(t['mass'])
    return p
def identity(t):
    v=t['version'];rest=cp(t,False)
    tid=blake(rest,b'TransactionID') if v==0 else keyed(keyed(t['payload'],b'PayloadDigest')+keyed(rest,b'TransactionRest'),b'TransactionV1Id')
    return tid,blake(cp(t,True),b'TransactionHash')
def noncontext(t):
    v=t['version']
    size=94+len(t['payload'])+sum(52+2*v+len(i['witness']) for i in t['ins'])+sum(18+len(o['script'])+34*(o['binding'] is not None) for o in t['out'])
    compute=size+10*sum(2+len(o['script'])for o in t['out'])+sum(i['budget']*(1000 if v==0 else 100)for i in t['ins'])
    return (t['mass'],compute,size*4)
def rb(r):
    return r['id']+struct.pack('<IQQBHQ',r['index'],r['daa'],r['value'],r['coinbase'],r.get('version',0),len(r['script']))+r['script']+(r['cid'] or b'')
def rroot(rows):return root([rb(r)for r in rows])
def point(r):return r['id'],r['index']
def row(seed,index,value,script,daa=10,coinbase=False,cid=None,version=0):
    return dict(id=bytes([seed])*32,index=index,value=value,script=script,daa=daa,coinbase=coinbase,cid=cid,version=version)
def inp(r,w=b'',k=0,seq=0):
    return dict(r,witness=w,budget=k,sequence=seq)
def out(value,script=b'\x51',binding=None,version=0):
    return dict(value=value,script=script,binding=binding,version=version)
def tx(v,ins,outs,payload=b'',lock=0,subnet=bytes(20),gas=0,mass=None):
    t=dict(version=v,ins=ins,out=outs,payload=payload,lock=lock,subnet=subnet,gas=gas)
    t['mass']=cov.mass(t) if mass is None else mass
    return t
def push(b):
    if len(b)<=75:return bytes([len(b)])+b
    if len(b)<=255:return b'\x4c'+bytes([len(b)])+b
    return b'\x4d'+q(len(b),2)+b
def p2sh(b):return b'\xaa\x20'+hashlib.blake2b(b,digest_size=32).digest()+b'\x87'
def newrows(t,pov):
    tid,h=identity(t)
    return [dict(id=tid,index=i,value=o['value'],script=o['script'],version=o.get('version',0),daa=pov,coinbase=False,cid=None if o['binding'] is None else o['binding'][1])for i,o in enumerate(t['out'])]
def apply(rows,t,pov):
    want={point(i)for i in t['ins']}
    assert len(want)==len(t['ins']) and want <= {point(r)for r in rows}
    return [r for r in rows if point(r)not in want]+newrows(t,pov)
def fee(t):return sum(i['value']for i in t['ins'])-sum(o['value']for o in t['out'])
def arr(b):return '['+','.join(map(str,b))+']'
def hx(b):return f'hex_bytes("{b.hex()}")'
def tcode(t):
    ins=','.join(f'kaspa.validation.Input{{transaction_id:{arr(i["id"])},index:{i["index"]},signature_script:{hx(i["witness"])},sequence:{i["sequence"]}u64,commit:{" .Sigops" if t["version"]==0 else " .Budget"}({i["budget"]})}}'for i in t['ins'])
    outs=','.join(f'kaspa.validation.Output{{value:{o["value"]}u64,script_version:{o["version"]},script:{hx(o["script"])},covenant:{cov.binding(o["binding"])}}}'for o in t['out'])
    return f'''kaspa.validation.Tx{{version:{t["version"]},inputs:[{ins}],outputs:[{outs}],lock_time:{t["lock"]}u64,subnet:{arr(t["subnet"])},gas:{t["gas"]}u64,payload:{hx(t["payload"])},storage_mass:{t["mass"]}u64}}'''
def rcode(r):
    cid='.None' if r['cid'] is None else f'.Some({hx(r["cid"])})'
    return f'kaspa.utxostate.Record{{tx_id:{hx(r["id"])},index:{r["index"]},amount:{r["value"]}u64,script_version:{r["version"]},script:{hx(r["script"])},daa_score:{r["daa"]}u64,coinbase:{str(r["coinbase"]).lower()},covenant_id:{cid}}}'
def txs_code(txs):return '['+','.join(map(tcode,txs))+']'
def rows_code(rows):return '['+','.join(map(rcode,rows))+']'
def refs_code(txs,source=None):
    if source is None:source=list(range(len(txs)))
    return '['+','.join(f'AcceptedRef{{source:{s},ordinal:{i+1},id:{arr(identity(t)[0])},full_hash:{arr(identity(t)[1])}}}'for i,(t,s)in enumerate(zip(txs,source)))+']'
def fixture(name,rows,txs,pov,after=None):
    if after is None:
        after=rows
        for t in txs:after=apply(after,t,pov)
    return f'''fn {name}_base()->Vec<kaspa.utxostate.Record>{{{rows_code(rows)}}}
fn {name}_txs()->Vec<kaspa.validation.Tx>{{{txs_code(txs)}}}
fn {name}_refs()->Vec<AcceptedRef>{{{refs_code(txs)}}}
fn {name}_after()->Vec<kaspa.utxostate.Record>{{{rows_code(after)}}}
fn {name}_before_root()->[u8;32]{{{arr(rroot(rows))}}}
fn {name}_after_root()->[u8;32]{{{arr(rroot(after))}}}'''
def receipt_test(name,txs,rows,after,pov):
    totalfee=sum(fee(t)for t in txs)
    st,cm,tr=(sum(x)for x in zip(*(noncontext(t)for t in txs)))
    return f'''test "{name} actual script proof state and exact accounting" {{
    let .Ok(p)=apply_order({name}_base(),sources({pov}u64),{name}_refs(),{name}_txs(),anchors({name}_before_root(),{name}_after_root(),{pov}u64)) else{{assert false;return}}
    assert receipt_count(p)=={len(txs)} && fee_total(p)=={totalfee}u64 && mass_totals(p)==[{st}u64,{cm}u64,{tr}u64]
    assert prior_root(p)=={name}_before_root()&&successor_root(p)=={name}_after_root()
    let .Ok(expected)=kaspa.utxostate.from_rows({name}_after()) else{{assert false;return}}
    assert kaspa.utxostate.equal(final_state(p),expected)
    '''+'\n    '.join(f'''let .Some(r{i})=receipt(p,{i}) else{{assert false;return}}
    assert r{i}.fee=={fee(t)}u64 && r{i}.storage=={noncontext(t)[0]}u64 && r{i}.compute=={noncontext(t)[1]}u64 && r{i}.transient=={noncontext(t)[2]}u64
    assert r{i}.inputs.len()=={len(t['ins'])} && r{i}.id=={arr(identity(t)[0])} && r{i}.full_hash=={arr(identity(t)[1])}'''for i,t in enumerate(txs))+'\n}'
def main():
    source=ROOT/'consensus/core/src/hashing/tx.rs'
    sr=source.read_bytes();print('Pinned transaction hashing Rust source SHA256',hashlib.sha256(sr).hexdigest())
    assert hashlib.sha256(sr).hexdigest()=="b89996b5393a526dd4e1b8b7aeaee4f4dbad515252d9e12b6e2d288a7d8f6d4d"
    assert b'fn write_output' in sr and b'fn write_rest_preimage' in sr and b'test_transaction_hashing' in sr
    text=['namespace kaspa.tx_acceptance','// Independent pinned public/reference vectors.']
    # Exact upstream hashing cases #3, #11 and #12; diagnostic only.
    row0=row(0,2,1,b'')
    hash_cases=[('v0_upstream_case3',tx(0,[inp(row0,b'\x01\x02',5,7)],[out(1564,b'\x01\x02\x03\x04\x05',version=7)],mass=0)),
      ('v1_upstream_case11',tx(1,[inp(row(0,0,1,b''),k=111)],[],mass=0)),
      ('v1_upstream_case12',tx(1,[inp(row(0,0,1,b''),k=222)],[],mass=0))]
    expected=[
      ('67289b12146d1b5ef384332137399791a5cfe89506ff31688b0d95ae821d0a0c','492279c0ed5018aa00b0b2d42c1c42350285f2e689236a81829edaf818e30fdb'),
      ('5978e7aa1a9ba8fdf12dae6aa39aa198a91985e91192b291e207d4d6246349e6','c41c18964aab2abe309a79de3dcf0353eee216e29ab83448cbec0c4c5792056c'),
      ('5978e7aa1a9ba8fdf12dae6aa39aa198a91985e91192b291e207d4d6246349e6','415dfbc5b38e5805e20831d43a49bc770f4f591b00964ac922d108f6a224c590')]
    for (name,t),(a,b)in zip(hash_cases,expected):
        assert a.encode() in sr and b.encode() in sr
        assert identity(t)==(bytes.fromhex(a),bytes.fromhex(b))
        text.append(f'''test "{name} pinned canonical hash" {{
    let t={tcode(t)}
    let .Some(h)=identity(t) else{{assert false;return}}
    assert h.id=={arr(bytes.fromhex(a))} && h.full_hash=={arr(bytes.fromhex(b))}
    let .Some(x)=canonical_preimage(t,true) else{{assert false;return}}
    let .Some(y)=canonical_preimage(t,false) else{{assert false;return}}
    assert x=={hx(cp(t,True))}&&y=={hx(cp(t,False))}
}}''')
    # Two genuine independently built synthetic native v1 transactions, four
    # actual input programs. One P2SH redeem, one introspection, one covenant
    # continuity ID and one second-input index; no private keys or signatures.
    pov=5000;cid=bytes([0x77])*32
    redeem=b'\x52\x53\x93\x55\x87'
    a=row(1,0,10_000_000_000,p2sh(redeem),cid=cid)
    b=row(2,1,11_000_000_000,b'\xb3\x52\x87',daa=20)
    c=row(3,2,12_000_000_000,b'\xb9\x51\x87',daa=30)
    untouched=row(4,0,7_000_000_000,b'\x51')
    continuation=b'\x00\xcf'+push(cid)+b'\x87'
    t1=tx(1,[inp(a,push(redeem)),inp(b)],[out(8_000_000_000,continuation,(0,cid)),out(12_999_000_000)],payload=b'actual contextual fixture')
    inter=newrows(t1,pov)
    t2=tx(1,[inp(inter[0]),inp(c)],[out(10_000_000_000,b'\x51',(0,cid)),out(9_998_000_000)])
    # Authorizing second input has no covenant: independently compute actual
    # new genesis ID using existing pinned CovenantID oracle, then account mass.
    gid=cov.gid(t2,1,[1]);t2['out'][1]['binding']=(1,gid);t2['mass']=cov.mass(t2)
    cov.context(t1);cov.context(t2);base=[a,b,c,untouched]
    after=apply(apply(base,t1,pov),t2,pov)
    assert inter[0] not in after and len(after)==4
    text.append(fixture('chain',base,[t1,t2],pov,after))
    text.append(receipt_test('chain',[t1,t2],base,after,pov))
    text.append(f'''test "exact net diff cancels internal output and both covenant IDs persist" {{
    let .Ok(p)=apply_order(chain_base(),sources(5000),chain_refs(),chain_txs(),anchors(chain_before_root(),chain_after_root(),5000)) else{{assert false;return}}
    let d=net_diff(p)
    assert d.remove.len()==3 && d.add.len()==3
    let s=final_state(p)
    assert kaspa.utxostate.get(s,{arr(identity(t1)[0])},0).is_none()
    let .Some(continuation)=kaspa.utxostate.get(s,{arr(identity(t2)[0])},0) else{{assert false;return}}
    let .Some(genesis)=kaspa.utxostate.get(s,{arr(identity(t2)[0])},1) else{{assert false;return}}
    assert continuation.covenant_id==.Some({hx(cid)}) && genesis.covenant_id==.Some({hx(gid)})
    let .Some(r0)=receipt(p,0) else{{assert false;return}}
    let .Some(r1)=receipt(p,1) else{{assert false;return}}
    assert r0.inputs[0].used_script_units==45 && r0.inputs[1].used_script_units==2
    assert r1.inputs[0].used_script_units==333 && r1.inputs[1].used_script_units==2
}}''') # surcharge continuation len=36? calculate below and update if so
    # Independent program costs for continuation and P2SH wrapper.
    assert len(redeem)==5
    # P2SH base 2*5+33=43, ADD result byte + Equal true byte =45.
    # continuation len=36 (OP0+CF+33byte push+Eq): 100 surcharge + 33 execution.
    text[-1]=text[-1].replace('used_script_units==333','used_script_units=='+str(max(0,len(continuation)-35)*100+33))
    # Original upstream public v0 signed proof, source fixture's actual
    # tx/witness; synthetic later DAA and root anchor, not an actual chain.
    old,wit,bad=pub.upstream_tx_fixture()
    r=dict(row(99,old['index'],old['value'],old['script'],daa=32022768),id=old['id'])
    signed=tx(0,[inp(r,wit,1,old['sequence'])],[out(v,s)for v,s in old['out']],lock=old['lock'])
    spov=32023768;sa=apply([r],signed,spov)
    assert (fee(signed),*noncontext(signed))==(10000,144,2036,1264)
    text.append(fixture('signed',[r],[signed],spov,sa))
    text.append(receipt_test('signed',[signed],[r],sa,spov))
    mr=multi.fixture_from_source('check_multi_signature_test','check_last_sig_incorrect_multi_signature_test')
    assert multi.ordered(mr)[0]=='Valid'
    r2=dict(row(88,mr['index'],mr['value'],mr['script'],daa=mr['daa']),id=mr['id'])
    mt=tx(0,[inp(r2,mr['witness'],mr['sigops'],mr['sequence'])],[out(v,s)for v,s in mr['out']],lock=mr['lock'])
    mpov=mr['daa']+1000;ma=apply([r2],mt,mpov)
    text.append(fixture('multisig',[r2],[mt],mpov,ma))
    native=['namespace kaspa.tx_acceptance',receipt_test('multisig',[mt],[r2],ma,mpov),
      f'''test "native commitment and four real multisig attempts" {{
    let .Ok(p)=apply_order(multisig_base(),sources({mpov}u64),multisig_refs(),multisig_txs(),anchors(multisig_before_root(),multisig_after_root(),{mpov}u64)) else{{assert false;return}}
    let .Some(r)=receipt(p,0) else{{assert false;return}}
    assert r.inputs[0].used_sigops==4 && r.inputs[0].used_script_units==400304
}}''']
    # Negative contexts/roots are independently computed. Do not claim new signatures.
    for name,new_base in [('wrong_script',[a,dict(b,script=b'\x00'),c,untouched]),
                          ('dirty_script',[a,dict(b,script=b'\x51\x51'),c,untouched]),
                          ('wrong_key',[dict(r,script=bad['script'])])]:
        text.append(f'fn {name}_base()->Vec<kaspa.utxostate.Record>{{{rows_code(new_base)}}}')
        text.append(f'fn {name}_root()->[u8;32]{{{arr(rroot(new_base))}}}')
    # Mutated full hash but same TxID: independent authenticated ref for
    # deliberate negative (bad witness still fails actual program).
    changed=copy.deepcopy(t1);changed['ins'][0]['witness']=push(redeem[:-1]+b'\x6a')
    assert identity(changed)[0]==identity(t1)[0] and identity(changed)[1]!=identity(t1)[1]
    text.append(f'fn wrong_witness_txs()->Vec<kaspa.validation.Tx>{{{txs_code([changed,t2])}}}')
    text.append(f'fn wrong_witness_refs()->Vec<AcceptedRef>{{{refs_code([changed,t2])}}}')
    badmass=copy.deepcopy(t1);badmass['mass']+=1
    assert identity(badmass)[0]==identity(t1)[0]
    text.append(f'fn wrong_mass_txs()->Vec<kaspa.validation.Tx>{{{txs_code([badmass,t2])}}}')
    text.append(f'fn wrong_mass_refs()->Vec<AcceptedRef>{{{refs_code([badmass,t2])}}}')
    # Wrong covenant binding changes both ID and full hash. Single tx scope
    # so the later reference can't mask the intended consensus failure.
    badcov=copy.deepcopy(t1);badcov['out'][0]['binding']=(0,bytes([0x55])*32)
    text.append(f'fn wrong_covenant_txs()->Vec<kaspa.validation.Tx>{{{txs_code([badcov])}}}')
    text.append(f'fn wrong_covenant_refs()->Vec<AcceptedRef>{{{refs_code([badcov])}}}')
    # A second distinct tx attempts to spend already consumed ancestor; identity
    # recomputed but cannot find that actual UTXO in the evolving state.
    double=tx(1,[inp(a,push(redeem))],[out(9_000_000_000)],payload=b'double spend negative')
    text.append(f'fn double_spend_txs()->Vec<kaspa.validation.Tx>{{{txs_code([t1,double])}}}')
    text.append(f'fn double_spend_refs()->Vec<AcceptedRef>{{{refs_code([t1,double])}}}')
    # Exact covenant-bearing hash preimage parity independent of Blood.
    text.append(f'''test "typed covenant-bearing identity uses presence authorizer and id" {{
    let t=chain_txs()[1]
    let .Some(h)=identity(t) else{{assert false;return}}
    assert h.id=={arr(identity(t2)[0])} && h.full_hash=={arr(identity(t2)[1])}
    let .Some(x)=canonical_preimage(t,true) else{{assert false;return}}
    let .Some(y)=canonical_preimage(t,false) else{{assert false;return}}
    assert x=={hx(cp(t2,True))} && y=={hx(cp(t2,False))}
}}''')
    manifest={'source_sha256':hashlib.sha256(sr).hexdigest(),'chain':{'before_root':rroot(base).hex(),'after_root':rroot(after).hex(),'txs':[{'id':identity(t)[0].hex(),'full_hash':identity(t)[1].hex(),'fee':fee(t),'mass':noncontext(t)}for t in [t1,t2]],'covenant_id':cid.hex(),'genesis_id':gid.hex()},'signed':{'id':identity(signed)[0].hex(),'full_hash':identity(signed)[1].hex(),'fee':fee(signed),'mass':noncontext(signed)},'multisig':{'id':identity(mt)[0].hex(),'full_hash':identity(mt)[1].hex(),'fee':fee(mt),'mass':noncontext(mt)}}
    for path,val in [('public_vectors_tests.blood','\n\n'.join(text)+'\n'),('native-full-tests.blood.native','\n\n'.join(native)+'\n'),('fixture-manifest.json',json.dumps(manifest,indent=2)+'\n')]:
        p=HERE/path
        if '--check' in sys.argv:assert p.read_text()==val,path
        else:p.write_text(val)
        print(path,hashlib.sha256(val.encode()).hexdigest())
if __name__=='__main__':main()
