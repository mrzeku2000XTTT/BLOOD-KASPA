"""Offline canonical source witnesses for replay wiring, no keys/signing/network."""
import argparse,copy,hashlib,json,runpy,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.dont_write_bytecode=True
SRC=HERE.parent/'cli-replay'/'public-tn10-same-block'
def arr(x):return '['+','.join(map(str,x))+']'
def var(n):
    n=int(n);out=bytearray()
    while n>=128:out.append(n&127|128);n>>=7
    out.append(n);return bytes(out)
def f(i,n):return var(i<<3)+var(n)
def b(i,v):return var(i<<3|2)+var(len(v))+v
def wire(t):
    v=t['version'];out=f(1,v) if v else b''
    for i in t['inputs']:
        p=i['previousOutpoint'];pt=b(1,b(1,bytes.fromhex(p['transactionId'])))
        if p['index']:pt+=f(2,p['index'])
        raw=b(1,pt)
        if i['signatureScript']:raw+=b(2,bytes.fromhex(i['signatureScript']))
        if i['sequence']:raw+=f(3,i['sequence'])
        commit=i['sigOpCount'] if v==0 else i['computeBudget']
        if commit:raw+=f(4,commit)
        out+=b(2,raw)
    for o in t['outputs']:
        assert o['covenant'] is None
        s=bytes.fromhex(o['scriptPublicKey']);script=b(1,s[2:])
        if int.from_bytes(s[:2],'little'):script+=f(2,int.from_bytes(s[:2],'little'))
        out+=b(3,f(1,o['value'])+b(2,script))
    if t['lockTime']:out+=f(4,t['lockTime'])
    out+=b(5,b(1,bytes.fromhex(t['subnetworkId'])))
    if t['gas']:out+=f(6,t['gas'])
    if t['payload']:out+=b(8,bytes.fromhex(t['payload']))
    if t['storageMass']:out+=f(9,t['storageMass'])
    return out
def generate():
    same=runpy.run_path(str(HERE.parent/'cli-replay'/'smoke_same_block.py'),run_name='same_block_reference')
    vectors=same['check']()
    source=json.loads((SRC/'source.json').read_text())['blocks']
    body=runpy.run_path(str(HERE.parent/'block-body-validation'/'generate.py'),run_name='body_reference')
    txctx=runpy.run_path(str(HERE.parent/'transaction-context-validation'/'generate_vectors.py'),run_name='tx_context_reference')
    original,witness,bad=txctx['public'].upstream_tx_fixture()
    mass=txctx['mass'](original); assert mass==144
    fee=original['value']-sum(v for v,_ in original['out']);assert fee==10000
    t=body['tx'](inputs=[dict(previousOutpoint=dict(transactionId=original['id'].hex(),index=original['index']),
        signatureScript=witness.hex(),sigOpCount=1,sequence=original['sequence'],computeBudget=0)],
        outputs=[dict(value=v,scriptPublicKey=(bytes(2)+s).hex(),covenant=None) for v,s in original['out']],
        payload='',storage=mass,lock=original['lock'])
    canonical=body['full'](t);signed_wire=wire(t)
    compute,transient,committed=body['mass'](t);assert committed==mass
    tid=body['txid'](t);full=body['blake'](canonical,b'TransactionHash')
    assert original['id']!=tid
    lines=['// Generated from pinned public upstream signature fixture and complete public archive.',
           'namespace kaspa.replay_orchestrator']
    lines.append(f'''fn signed_wire()->Vec<u8> {{{arr(signed_wire)}}}
fn signed_canonical()->Vec<u8> {{{arr(canonical)}}}
fn signed_id()->Vec<u8> {{{arr(tid)}}}
fn signed_full_hash()->Vec<u8> {{{arr(full)}}}
fn expected_mass_totals()->[u64;3] {{[{compute},{transient},{committed}]}}
fn public_input()->kaspa.utxostate.Record {{
    kaspa.utxostate.Record {{tx_id:{arr(original['id'])},index:{original['index']},amount:{original['value']},
        script_version:0,script:{arr(original['script'])},daa_score:32022768,coinbase:false,covenant_id:.None}}
}}
fn wrong_key()->Vec<u8> {{{arr(bad['script'])}}}
fn expected_outputs()->Vec<kaspa.utxostate.Record> {{
    [{','.join(f"kaspa.utxostate.Record {{tx_id:{arr(tid)},index:{i},amount:{v},script_version:0,script:{arr(s)},daa_score:32023768,coinbase:false,covenant_id:.None}}" for i,(v,s) in enumerate(original['out']))}]
}}''')
    # Broad context modes unavailable in current orchestrator: no generated
    # signatures. Fixed changed structural witness only.
    other=copy.deepcopy(t);other['version']=1;other['inputs'][0]['sigOpCount']=0;other['inputs'][0]['computeBudget']=1
    multi=copy.deepcopy(t);extra=copy.deepcopy(t['inputs'][0]);extra['previousOutpoint']['transactionId']='77'*32;extra['signatureScript']='';multi['inputs'].append(extra)
    lines.append(f'fn unsupported_v1()->Vec<u8> {{{arr(wire(other))}}}\nfn unsupported_multi()->Vec<u8> {{{arr(wire(multi))}}}')
    records=[]
    for i in (2,3):
        v=vectors[i];txs=[same['transaction'](x) for x in source[i]['transactions']]
        raw=[wire(x) for x in txs]
        assert [body['full'](x).hex() for x in txs]==v['tx_preimages']
        assert body['root'](txs).hex()==v['root']
        lines.append(f'''fn block_{i}()->Fixture {{
    Fixture {{pre:{arr(bytes.fromhex(v['header_hex']))},id:{arr(bytes.fromhex(v['hash']))},
        root:{arr(bytes.fromhex(v['root']))},wires:[{','.join(arr(x) for x in raw)}],now_ms:{v['now_ms']}}}
}}''')
        records.append(dict(block_id=v['hash'],body_root=v['root'],tx_count=len(raw),wire_lengths=[len(x) for x in raw]))
    report=dict(upstream_signed_reference=dict(canonical_hash=full.hex(),id=tid.hex(),mass=mass,fee=fee,compute=compute,transient=transient,
        input_amount=original['value'],output_amounts=[v for v,_ in original['out']],source='pinned check_signature_test; original witness, derived committed mass and synthetic later context'),
        public_queue=records,source_sha256=hashlib.sha256((SRC/'source.json').read_bytes()).hexdigest())
    return '\n\n'.join(lines)+'\n',json.dumps(report,indent=2)+'\n'
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--check',action='store_true');args=p.parse_args()
    for name,data in zip(['fixture_tests.blood','fixture-manifest.json'],generate()):
        path=HERE/name
        if args.check:
            if path.read_text()!=data:raise SystemExit('fixture drift '+name)
        else:path.write_text(data)
    print('ok: original upstream signed transaction with independently derived mass/IDs/state outputs, two canonical public same-block wire fixtures')
