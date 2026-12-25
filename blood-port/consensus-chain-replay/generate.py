"""Pinned Go corpus linked public signed witnesses, independent synthetic roots.
No private inputs, signing, live queries or nonce search. Existing signatures
are reused unchanged. Storage mass is independently supplemented for current
context tests; resulting full hashes are NOT original historical body roots.
"""
import argparse,copy,gzip,hashlib,json,runpy,struct,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent.parent
SRC=ROOT/'testing/integration/testdata/dags_for_json_tests/goref-1060-tx-265-blocks/blocks.json.gz'
sys.dont_write_bytecode=True
def arr(v):return '['+','.join(map(str,v))+']'
def q(n):return struct.pack('<Q',int(n))
def generate():
    base=runpy.run_path(str(HERE.parent/'block-body-validation'/'generate.py'),run_name='body_ref')
    txctx=runpy.run_path(str(HERE.parent/'transaction-context-validation'/'generate_vectors.py'),run_name='context_ref')
    wiretools=runpy.run_path(str(HERE.parent/'consensus-replay-orchestrator'/'generate.py'),run_name='wire_ref')
    oracle=HERE.parent/'utxo-commitment'/'generate_fixtures.py'
    # Only load read-only arithmetic definitions, never the older generator's
    # fixture writes.
    pure=oracle.read_text().split('rust=RUST.read_text()',1)[0]
    namespace={'__file__':str(oracle),'__name__':'muhash_read_only'}
    exec(compile(pure,str(oracle),'exec'),namespace)
    root=namespace['finalize']
    assert root()==bytes.fromhex('544eb3142c000f0ad2c76ac41f4222abbababed830eeafee4b6dc56b52d5cac0')
    index={};chosen={}
    # Fixed exact public row/transaction positions, not seeking a valid
    # signature by altering data. Both are original pinned test corpus spends.
    with gzip.open(SRC,'rt') as f:
        next(f) # network metadata
        for bi,line in enumerate(f):
            block=json.loads(line)
            for ti,t in enumerate(block['transactions']):
                tid=base['txid'](t)
                index[tid]=(bi,ti,t,block['header'])
                if (bi,ti) in [(207,1),(210,3)]:chosen[(bi,ti)]=(tid,t,block['header'])
    rec=[]
    def witness(position):
        tid,t,h=chosen[position]
        t=copy.deepcopy(t)
        i=t['inputs'][0];p=i['previousOutpoint'];prev_id=bytes.fromhex(p['transactionId'])
        pi,pt,prior,ph=index[prev_id]
        o=prior['outputs'][p['index']]
        pk=bytes.fromhex(o['scriptPublicKey'])
        witness=bytes.fromhex(i['signatureScript'])
        assert t['version']==0 and len(t['inputs'])==1 and i['sigOpCount']==1 and i['sequence']==0
        assert pk[:3]==b'\x00\x00\x20' and len(pk)==36 and pk[-1]==0xac
        assert len(witness)==66 and witness[0]==65 and witness[-1]==1
        sigctx=dict(id=prev_id,index=p['index'],sequence=i['sequence'],value=o['value'],script=pk[2:],
            out=[(out['value'],bytes.fromhex(out['scriptPublicKey'])[2:]) for out in t['outputs']],lock=t['lockTime'])
        assert txctx['public'].oracle.verify('schnorr',pk[3:-1],txctx['public'].digest(sigctx,1),witness[1:-1])=='Valid'
        original_full=base['blake'](base['full'](t),b'TransactionHash')
        original_mass=t['storageMass']
        t['storageMass']=txctx['mass'](sigctx)
        assert original_mass==0 and t['storageMass']>0
        assert base['txid'](t)==tid
        return dict(t=t,tid=tid,full=base['blake'](base['full'](t),b'TransactionHash'),wire=wiretools['wire'](t),
            fee=o['value']-sum(x['value'] for x in t['outputs']),mass=base['mass'](t),prev=o,
            previous_id=prev_id,previous_index=p['index'],previous_coinbase=pt==0,previous_daa=ph['daaScore'],
            position=position,prev_position=(pi,pt),source_hash=h['hash'],original_full=original_full,original_mass=original_mass)
    a=witness((207,1));b=witness((210,3))
    assert a['previous_coinbase'] and b['previous_id']==a['tid'] and b['previous_index']==0 and not b['previous_coinbase']
    def row(id,index,amount,score,coinbase,script):
        return dict(id=id,index=index,amount=amount,score=int(score),coinbase=coinbase,script=script)
    old=row(a['previous_id'],a['previous_index'],a['prev']['value'],a['previous_daa'],True,bytes.fromhex(a['prev']['scriptPublicKey'])[2:])
    untouched=row(bytes([99])*32,0,900000,10,False,b'\x51')
    pov1,pov2=88658000,88658002
    def outputs(t,pov):
        return [row(t['tid'],i,o['value'],pov,False,bytes.fromhex(o['scriptPublicKey'])[2:]) for i,o in enumerate(t['t']['outputs'])]
    ao,bo=outputs(a,pov1),outputs(b,pov2)
    rows0=[old,untouched];rows1=ao+[untouched];rows2=[ao[1],*bo,untouched]
    assert b['prev']['value']==ao[0]['amount'] and bytes.fromhex(b['prev']['scriptPublicKey'])[2:]==ao[0]['script']
    def rb(r):return r['id']+struct.pack('<IQQBHQ',r['index'],r['score'],r['amount'],r['coinbase'],0,len(r['script']))+r['script']
    roots=[root([rb(r) for r in rows]) for rows in (rows0,rows1,rows2)]
    assert len(set(roots))==3
    def section(rows):
        return q(len(rows))+b''.join(q(len(rb(r)))+rb(r) for r in sorted(rows,key=lambda r:(r['id'],r['index'])))
    cp=[bytes([i])*32 for i in (1,2,3)]
    src=[bytes([i])*32 for i in (9,8)]
    pov=[pov1,pov2]
    med=[500000000000,500000000100]
    txs=[a,b]
    orig_rows=[rows0,rows1,rows2]
    receipts=[];driver_digests=[]
    for i,t in enumerate(txs):
        c,tr,st=t['mass'];f=t['fee']; totals=q(f)+q(st)+q(c)+q(tr)
        raw=(b'BRDRIVER01'+roots[i]+roots[i+1]+q(pov[i])+q(1)+src[i]+q(pov[i])+q(med[i])+q(1)
            +q(0)+q(t['position'][1])+t['tid']+t['full']+totals+totals+section(orig_rows[i])+section(orig_rows[i+1]))
        receipts.append(raw);driver_digests.append(hashlib.blake2b(raw,key=b'BloodReplayReceiptV1',digest_size=32).digest())
    def chain_receipt(start,end):
        ids=range(start,end)
        raw=b'BRCCHAIN01'+cp[start]+roots[start]+cp[end]+roots[end]+q(end-start)
        raw+=b''.join(cp[i+1]+src[i] for i in ids)+q(end-start)
        fees=storage=compute=transient=0
        for i in ids:
            t=txs[i];c,tr,st=t['mass'];f=t['fee']
            raw+=cp[i]+cp[i+1]+roots[i]+roots[i+1]+q(pov[i])+q(1)+src[i]+driver_digests[i]+q(1)+q(f)+q(st)+q(c)+q(tr)
            fees+=f;storage+=st;compute+=c;transient+=tr
        raw+=q(end-start)+q(fees)+q(storage)+q(compute)+q(transient)
        return raw,hashlib.blake2b(raw,key=b'BloodChainReplayV1',digest_size=32).digest()
    def row_code(r):return f'kaspa.utxostate.Record {{tx_id:{arr(r["id"])},index:{r["index"]},amount:{r["amount"]},script_version:0,script:{arr(r["script"])},daa_score:{r["score"]},coinbase:{str(r["coinbase"]).lower()},covenant_id:.None}}'
    lines=['// Two unchanged published Go-reference signatures, current synthetic contexts and independent roots.',
           'namespace kaspa.chain_replay']
    for i in range(3):
        lines.append(f'fn root_{i}()->Vec<u8> {{{arr(roots[i])}}}')
        lines.append(f'fn rows_{i}()->Vec<kaspa.utxostate.Record> {{[{",".join(row_code(r) for r in orig_rows[i])}]}}')
    for i,t in enumerate(txs):
        lines.append(f'''fn step_{i}()->Step {{
    Step {{predecessor:{arr(cp[i])},checkpoint:{arr(cp[i+1])},
      expected_before:{arr(roots[i])},expected_after:{arr(roots[i+1])},pov:{pov[i]},
      sources:[kaspa.replay_driver.Source {{hash:{arr(src[i])},header_daa:{pov[i]},median_ms:{med[i]}}}],
      refs:[kaspa.replay_driver.AcceptedRef {{source:0,ordinal:{t['position'][1]},id:{arr(t['tid'])},full_hash:{arr(t['full'])}}}],
      items:[kaspa.replay_driver.Item {{source:0,ordinal:{t['position'][1]},wire:{arr(t['wire'])}}}],authority:driver_authority()}}
}}
fn digest_{i}()->Vec<u8>{{{arr(driver_digests[i])}}}''')
    # One fixed wrong storage commitment for second source, preserving signed
    # witness and transaction ID, independently derive changed full hash.
    bad_tx=copy.deepcopy(b['t']);bad_tx['storageMass']+=1
    assert base['txid'](bad_tx)==b['tid']
    bad_wire=wiretools['wire'](bad_tx)
    bad_full=base['blake'](base['full'](bad_tx),b'TransactionHash')
    assert bad_full!=b['full']
    lines.append(f'fn bad_second_wire()->Vec<u8>{{{arr(bad_wire)}}}\nfn bad_second_full()->[u8;32]{{{arr(bad_full)}}}')
    for label,start,end in [('first',0,1),('second',1,2),('both',0,2)]:
        raw,dig=chain_receipt(start,end)
        lines.append(f'fn {label}_bytes()->Vec<u8>{{{arr(raw)}}}\nfn {label}_digest()->Vec<u8>{{{arr(dig)}}}')
    report=dict(source=str(SRC.relative_to(ROOT)),source_sha256=hashlib.sha256(SRC.read_bytes()).hexdigest(),
        proof='unchanged original public Schnorr witnesses independently verified with actual previous-output scripts/amounts; synthetic later contexts, supplemented positive storage commitment; no actual current source or checkpoint proof',
        records=[dict(position=t['position'],previous_position=t['prev_position'],original_source_hash=t['source_hash'],
            original_id=t['tid'].hex(),original_full=t['original_full'].hex(),supplemented_full=t['full'].hex(),
            original_mass=t['original_mass'],storage=t['mass'][2],compute=t['mass'][0],transient=t['mass'][1],fee=t['fee'],
            previous_id=t['previous_id'].hex(),previous_index=t['previous_index']) for t in txs],
        bad_second_storage_full_hash=bad_full.hex(),roots=[r.hex() for r in roots],driver_receipt_digests=[r.hex() for r in driver_digests],
        chain_receipts={label:dict(length=len(chain_receipt(a,b)[0]),digest=chain_receipt(a,b)[1].hex()) for label,a,b in [('first',0,1),('second',1,2),('both',0,2)]})
    return '\n\n'.join(lines)+'\n',json.dumps(report,indent=2)+'\n'
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--check',action='store_true');args=p.parse_args()
    for name,data in zip(['fixture_tests.blood','fixture-manifest.json'],generate()):
        path=HERE/name
        if args.check:
            if path.read_text()!=data:raise SystemExit('fixture drift: '+name)
        else:path.write_text(data)
    print('ok: two linked original public Schnorr witnesses; independent three MuHash roots, two driver and three chain receipts')
